"""Số liệu: một nguồn duy nhất, nhãn mô phỏng đầy đủ, bản VI và EN dùng cùng một bộ số."""
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = json.loads((ROOT / "outputs" / "experiment_results.json").read_text(encoding="utf-8"))
USE = re.compile(r"\\N([A-Z]\w*)")


def macros(lang):
    text = (ROOT / "shared" / f"numbers_{lang}.tex").read_text(encoding="utf-8")
    return dict(re.findall(r"\\newcommand\{\\N(\w+)\}\{(.*)\}", text))


def used(lang):
    return {m for f in (ROOT / f"report_{lang}").rglob("*.tex") for m in USE.findall(f.read_text(encoding="utf-8"))}


def metas(node, path=""):
    if isinstance(node, dict):
        if "_meta" in node:
            yield path, node["_meta"]
        for k, v in node.items():
            if k != "_meta":
                yield from metas(v, f"{path}.{k}".strip("."))


def test_ket_qua_van_hanh_deu_gan_nhan_mo_phong():
    found = dict(metas(RESULTS))
    assert found
    for path, meta in found.items():
        assert "simulated" in meta, path
        if path.split(".")[0] in {"simulation", "forecast", "inventory"}:
            assert meta["simulated"] is True, path


def test_macro_khop_voi_json():
    spec = importlib.util.spec_from_file_location("mk", ROOT / "scripts" / "make_numbers_tex.py")
    mk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mk)
    for lang in ("vi", "en"):
        cur = macros(lang)
        for name, path, kind, d in mk.SPEC:
            assert cur[name] == mk.fmt(float(mk.get(path)), kind, d, lang), f"{lang}: {name} cũ, chạy make_numbers_tex.py"


def test_hai_ban_bao_cao_dung_cung_bo_so():
    assert used("vi") == used("en")
    assert used("vi") <= set(macros("vi"))


def test_file_can_cho_nguoi_clone_repo():
    """Thiếu các file này thì macro thành [thiếu] và tab dự báo của app trống."""
    for f in ("data_audit.json", "forecast_next7.csv", "forecast_sku_daily.csv", "forecast_visits_test.csv"):
        assert (ROOT / "data" / "interim" / f).exists(), f
