"""Danh sách kiểm tra trước khi nộp. Chạy: pytest -m nop_bai   (mã việc ghi trong từng hàm)"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MEMBERS = ["Đào Mai Sơn", "Nguyễn Thị Nhã Linh", "Nguyễn Minh Dương", "Nguyễn Đức Anh", "Ngô Minh Tiến"]
pytestmark = pytest.mark.nop_bai


def tex(lang, name="*"):
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / f"report_{lang}" / "chuong").glob(f"{name}.tex")))


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_bia_du_5_nguoi(lang):
    """T04"""
    assert [m for m in MEMBERS if m not in tex(lang, "0_bia")] == []


def test_khong_con_ghi_bon_thanh_vien():
    """T04"""
    assert re.findall(r"(?:cả )?bốn thành viên[^.;]{0,40}", tex("vi")) == []
    assert re.findall(r"(?:all )?four (?:founding |founder )?members[^.;]{0,40}", tex("en"), re.I) == []


def test_khong_viet_ai_du_doan_benh():
    """T04"""
    assert re.findall(r"[^.;&]{0,40}dự đoán bệnh[^.;&]{0,40}", tex("vi")) == []


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_khong_con_o_cho_ket_qua_cv(lang):
    """T30–T34"""
    t = (ROOT / "shared" / f"numbers_{lang}.tex").read_text(encoding="utf-8")
    pending = set(re.findall(r"\\N(\w+)\}\{\\textbf\{\[chờ P3\]", t))
    used = set(re.findall(r"\\N([A-Z]\w*)", tex(lang)))
    assert sorted(pending & used) == []


def test_tai_lieu_tham_khao_khong_con_ghi_chu_noi_bo():
    """T11"""
    bib = (ROOT / "shared" / "references.bib").read_text(encoding="utf-8")
    assert re.findall(r"đã xác minh|cần đối chiếu[^}]*|cần xác minh[^}]*|cần đọc[^}]*", bib) == []


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_5c_theo_bai_giang(lang):
    """T20: Consent, Collection, Control, Confidentiality, Compliance"""
    t = tex(lang, "8_*")
    assert [c for c in ("Consent", "Collection", "Control", "Confidentiality", "Compliance") if c not in t] == []


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_co_aarrr(lang):
    """T20"""
    assert "AARRR" in tex(lang)


def test_deck_du_5_nguoi_va_co_phan():
    """T22: ghi chú diễn giả đủ 5 người, slide gọi vốn có % cổ phần"""
    from pptx import Presentation
    prs = Presentation(str(ROOT / "slides" / "ScopericFlo_PitchDeck.pptx"))
    notes = " ".join(s.notes_slide.notes_text_frame.text for s in prs.slides if s.has_notes_slide)
    text = " ".join(sh.text_frame.text for s in prs.slides for sh in s.shapes if sh.has_text_frame)
    assert [n for n in ("[Sơn", "[Linh", "[Dương", "[Đức Anh", "[Tiến") if n not in notes] == []
    assert "cổ phần" in text


@pytest.mark.parametrize("lang,name", [("vi", "ScopericFlo_BaoCao_VI.pdf"), ("en", "ScopericFlo_Report_EN.pdf")])
def test_pdf_nop_la_ban_build_moi_nhat(lang, name):
    """T06: file nộp phải giống hệt main.pdf vừa build (chỉ kiểm tra được trên máy đã build)"""
    built = ROOT / f"report_{lang}" / "main.pdf"
    if not built.exists():
        pytest.skip("máy này chưa build báo cáo")
    assert (ROOT / f"report_{lang}" / name).read_bytes() == built.read_bytes(), "chép main.pdf đè lên file nộp"
