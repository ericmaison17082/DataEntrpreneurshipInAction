"""Công cụ CV nhẹ cho web demo khi chưa có mô hình Phase 3: điểm độ nét, ảnh mờ nhân tạo, thư viện cụm từ mô tả.

- Điểm độ nét = phương sai Laplacian trên ảnh xám 512 px (cùng định nghĩa với P3.1).
  Ngưỡng lấy từ experiment_results.json > cv.blur.threshold nếu P3.1 đã chạy; nếu chưa, dùng ngưỡng TẠM chọn trên
  ≤120 ảnh ENTRep và bản làm mờ nhân tạo của chúng (tính một lần, lưu cache) – ghi rõ trên giao diện.
- Thư viện cụm từ: tách mô tả song ngữ của ENTRep theo vùng giải phẫu, đếm tần suất → danh sách gợi ý
  để bác sĩ tick chọn (KHÔNG phải kết luận của mô hình).
Tự kiểm tra: python -m ent_copilot.cv.quick_tools
"""
from __future__ import annotations

import json
from collections import Counter

import cv2
import numpy as np
import pandas as pd

from ent_copilot.common.config import project_path
from ent_copilot.common.results import load_results

REGION_VI = {"nose-left": "Mũi trái", "nose-right": "Mũi phải", "ear-left": "Tai trái", "ear-right": "Tai phải",
             "vc-open": "Thanh quản (mở)", "vc-closed": "Thanh quản (đóng)", "throat": "Họng"}


def to_gray512(img_bgr: np.ndarray) -> np.ndarray:
    g = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY) if img_bgr.ndim == 3 else img_bgr
    h, w = g.shape
    s = 512 / max(h, w)
    return cv2.resize(g, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)


def sharpness(img_bgr: np.ndarray) -> float:
    return float(cv2.Laplacian(to_gray512(img_bgr), cv2.CV_64F).var())


def motion_blur(img_bgr: np.ndarray, k: int = 21) -> np.ndarray:
    ker = np.zeros((k, k), np.float32)
    ker[k // 2, :] = 1.0 / k
    return cv2.filter2D(img_bgr, -1, ker)


def blur_threshold() -> tuple[float, str]:
    """(ngưỡng, nguồn). Ưu tiên kết quả P3.1; nếu chưa có thì ngưỡng tạm từ ENTRep."""
    blur = load_results().get("cv", {}).get("blur", {})
    if "threshold" in blur:
        return float(blur["threshold"]), "P3.1 (experiment_results.json)"
    cache = project_path("data", "interim", "sharpness_entrep.json")
    src = "tạm thời: chọn trên ảnh mờ nhân tạo ENTRep (chờ P3.1)"
    if cache.exists():
        return json.loads(cache.read_text())["threshold"], src
    man = pd.read_csv(project_path("data", "interim", "manifest_entrep.csv"))
    paths = [p for p in man["path"] if project_path(p).exists()]
    rng = np.random.default_rng(42)
    paths = list(rng.choice(paths, min(120, len(paths)), replace=False)) if paths else []
    sharp, blurred = [], []
    for i, p in enumerate(paths):
        im = cv2.imread(str(project_path(p)))
        if im is None:
            continue
        sharp.append(sharpness(im))
        bl = motion_blur(im, 21) if i % 2 == 0 else cv2.GaussianBlur(im, (0, 0), 3)
        blurred.append(sharpness(bl))
    if not sharp:
        return 10.0, "mặc định (không đọc được ảnh)"
    # ngưỡng tối đa hóa balanced accuracy giữa ảnh gốc và ảnh mờ nhân tạo
    cands = np.unique(np.r_[sharp, blurred])
    bacc = [((np.array(sharp) >= c).mean() + (np.array(blurred) < c).mean()) / 2 for c in cands]
    c = float(cands[int(np.argmax(bacc))])
    below = np.array(blurred)[np.array(blurred) < c]
    thr = float(np.sqrt(c * below.max())) if below.size and below.max() > 0 else c  # giữa khoảng trống (thang log)
    cache.write_text(json.dumps({"threshold": thr, "balanced_acc": float(max(bacc)), "n": len(sharp)}))
    return thr, src


def phrase_library(min_count: int = 2) -> dict[str, list[tuple[str, str, int]]]:
    """{vùng: [(cụm VI, cụm EN, số lần), ...]} sắp theo tần suất."""
    man = pd.read_csv(project_path("data", "interim", "manifest_entrep.csv"))
    lib = {}
    for region, g in man.groupby("region"):
        cnt, en_of = Counter(), {}
        for vi, en in zip(g["desc_vi"].fillna(""), g["desc_en"].fillna("")):
            vs = [x.strip(" .").lower() for x in vi.split(";") if x.strip()]
            es = [x.strip(" .") for x in en.split(";") if x.strip()]
            for i, v in enumerate(vs):
                cnt[v] += 1
                if len(vs) == len(es):
                    en_of.setdefault(v, es[i])
        lib[region] = [(v, en_of.get(v, ""), n) for v, n in cnt.most_common() if n >= min_count]
    return lib


def entrep_index() -> pd.DataFrame:
    """Chỉ mục ảnh ENTRep cho demo: mã giả danh (không dùng mã gốc), ngày khám, vùng, mô tả."""
    man = pd.read_csv(project_path("data", "interim", "manifest_entrep.csv"))
    fn = man["path"].str.split("/").str[-1]
    man["visit_date"] = pd.to_datetime("20" + fn.str.split("_").str[1].str[:6], format="%Y%m%d", errors="coerce")
    codes = {pid: f"BN-{i + 1:04d}" for i, pid in enumerate(sorted(man["patient_id"].unique()))}
    man["patient_pseudo_id"] = man["patient_id"].map(codes)
    man["exists"] = man["path"].map(lambda p: project_path(p).exists())
    return man.drop(columns=["patient_id", "md5", "dhash"])


if __name__ == "__main__":
    lib = phrase_library()
    for r, items in lib.items():
        print(r, len(items), items[:3])
    idx = entrep_index()
    print(idx.groupby(["patient_pseudo_id", "region"])["visit_date"].nunique().gt(1).sum(), "cặp tái khám")
    print(blur_threshold())
