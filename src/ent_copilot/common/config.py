"""Đọc config.yaml và xác định thư mục gốc dự án (dùng chung cho mọi module)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import sys

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[3]


@lru_cache(maxsize=1)
def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Trả về dict cấu hình từ config.yaml ở thư mục gốc dự án."""
    cfg_path = Path(path) if path else PROJECT_ROOT / "config.yaml"
    with open(cfg_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def project_path(*parts: str) -> Path:
    """Đường dẫn tuyệt đối tính từ thư mục gốc dự án; tự tạo thư mục cha."""
    p = PROJECT_ROOT.joinpath(*parts)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def setup_console() -> None:
    """Ép console Windows dùng UTF-8 để in được tiếng Việt và ký hiệu µg/m³ (tránh UnicodeEncodeError)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
