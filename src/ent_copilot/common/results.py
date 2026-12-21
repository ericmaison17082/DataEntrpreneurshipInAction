"""Nguồn số liệu duy nhất: outputs/experiment_results.json.

Mọi script thực nghiệm ghi chỉ số qua hàm `save_result`; báo cáo LaTeX và slide chỉ ĐỌC file này
(qua shared/numbers.tex sinh tự động). Không module nào khác được ghi file JSON này.

Ví dụ:
    from ent_copilot.common.results import save_result
    save_result("cv.blur", {"f1_test": 0.93, "threshold": 112.5}, simulated=False, n=1132, split="group")
"""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from ent_copilot.common.config import load_config, project_path


def _path():
    return project_path(load_config()["paths"]["results_json"])


def load_results() -> dict[str, Any]:
    p = _path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_result(key: str, metrics: dict[str, Any], *, simulated: bool, n: int | None = None,
                split: str | None = None, note: str = "") -> None:
    """Ghi/ghi đè một mục theo khóa dạng 'nhóm.mục' (vd 'forecast.lgbm'), kèm metadata bắt buộc."""
    data = load_results()
    node = data
    *parents, leaf = key.split(".")
    for k in parents:
        node = node.setdefault(k, {})
    node[leaf] = {
        **metrics,
        "_meta": {"simulated": simulated, "n": n, "split": split, "note": note,
                  "updated_at": datetime.now().isoformat(timespec="seconds")},
    }
    _path().write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[results] đã ghi {key}")
