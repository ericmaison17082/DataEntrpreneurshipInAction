"""Kiểm kê 2 bộ ảnh nội soi, phát hiện ảnh trùng/gần trùng và tạo manifest CSV.

Chạy:  python -m ent_copilot.data.build_manifest

Đầu ra (data/interim/):
    manifest_entrep.csv     path, patient_id, region, type, desc_vi, desc_en, md5, dhash, group_id
    manifest_otoscopy5.csv  path, label (5 lớp), md5, dhash, group_id
    data_audit.json         số ảnh, phân bố lớp, ảnh trùng, kích thước nhóm lớn nhất

Cách gán group_id (đơn vị chia train/val/test, tránh rò rỉ dữ liệu):
- ENTRep: theo MÃ BỆNH NHÂN (tiền tố tên file trước dấu "_"), vì 1 bệnh nhân có nhiều ảnh.
- Oto-Endoscopic 5 lớp: bộ này có ảnh tăng cường (xoay/lật) -> dùng dHash BẤT BIẾN với 8 phép
  xoay/lật, gom các ảnh có khoảng cách Hamming <= ngưỡng (mặc định 2).
  Lưu ý: ngưỡng 6 (bản cũ) gây hiệu ứng "nối chuỗi" tạo 1 nhóm chứa 2.072/3.014 ảnh -> không chia được.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from ent_copilot.common.config import PROJECT_ROOT, load_config, project_path, setup_console

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def _dhash_img(img: Image.Image, size: int = 8) -> int:
    a = np.asarray(img.resize((size + 1, size), Image.BILINEAR), dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def dhash_invariant(path: Path) -> int:
    """dHash 64-bit nhỏ nhất trên 8 phép xoay 0/90/180/270 x có/không lật -> bắt được ảnh tăng cường."""
    g = Image.open(path).convert("L")
    variants = []
    for base in (g, ImageOps.mirror(g)):
        for k in range(4):
            variants.append(_dhash_img(base.rotate(90 * k, expand=True)))
    return min(variants)


def group_near_duplicates(hashes: list[int], threshold: int) -> list[int]:
    """Union-find theo khoảng cách Hamming giữa các dHash."""
    n = len(hashes)
    parent = list(range(n))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    h = np.array(hashes, dtype=np.uint64)
    for i in range(n):
        x = np.bitwise_xor(h[i + 1:], h[i])
        dist = np.array([bin(int(v)).count("1") for v in x])
        for j in np.nonzero(dist <= threshold)[0]:
            a, b = find(i), find(i + 1 + int(j))
            if a != b:
                parent[b] = a
    roots = [find(i) for i in range(n)]
    remap = {r: k for k, r in enumerate(dict.fromkeys(roots))}
    return [remap[r] for r in roots]


def build_entrep(cfg: dict) -> pd.DataFrame:
    c = cfg["datasets"]["entrep"]
    img_dir = PROJECT_ROOT / c["images_dir"]
    on_disk = {p.name.lower(): p for p in img_dir.iterdir() if p.suffix.lower() in IMG_EXT}
    ann = json.loads((PROJECT_ROOT / c["annotation"]).read_text(encoding="utf-8"))
    rows, missing = [], 0
    for a in ann:
        p = on_disk.get(a["Path"].lower())  # tên file trong JSON khác hoa/thường so với ổ đĩa
        if p is None:
            missing += 1
            continue
        rows.append({
            "path": p.relative_to(PROJECT_ROOT).as_posix(),
            "patient_id": p.name.split("_")[0],
            "region": a["Classification"], "type": a["Type"] or "unknown",
            "desc_vi": a["Description"].replace("\r\n", "; "),
            "desc_en": a["DescriptionEN"].replace("\r\n", "; "),
        })
    df = pd.DataFrame(rows)
    df["md5"] = [md5(PROJECT_ROOT / p) for p in df["path"]]
    df["dhash"] = [f"{dhash_invariant(PROJECT_ROOT / p):016x}" for p in df["path"]]
    df["group_id"] = pd.factorize(df["patient_id"])[0]
    print(f"[entrep] {len(df)} ảnh khớp nhãn, {missing} nhãn không có ảnh, {df['patient_id'].nunique()} bệnh nhân")
    return df


def build_otoscopy5(cfg: dict) -> pd.DataFrame:
    root = PROJECT_ROOT / cfg["datasets"]["otoscopy5"]["root"]
    rows = [{"path": p.relative_to(PROJECT_ROOT).as_posix(), "label": d.name}
            for d in sorted(root.iterdir()) if d.is_dir()
            for p in sorted(d.iterdir()) if p.suffix.lower() in IMG_EXT]
    df = pd.DataFrame(rows)
    df["md5"] = [md5(PROJECT_ROOT / p) for p in df["path"]]
    hashes = [dhash_invariant(PROJECT_ROOT / p) for p in df["path"]]
    df["dhash"] = [f"{h:016x}" for h in hashes]
    df["group_id"] = group_near_duplicates(hashes, cfg["datasets"]["dedup_hamming_threshold"])
    print(f"[otoscopy5] {len(df)} ảnh, {df['group_id'].nunique()} nhóm")
    return df


def audit(df: pd.DataFrame, label_col: str) -> dict:
    sizes = df.groupby("group_id").size()
    return {
        "n_images": int(len(df)),
        "class_counts": df[label_col].value_counts().to_dict(),
        "exact_duplicate_images": int(df.duplicated("md5").sum()),
        "n_groups": int(sizes.size),
        "largest_group_size": int(sizes.max()),
        "largest_group_share": round(float(sizes.max() / len(df)), 4),
        "cross_label_groups": int((df.groupby("group_id")[label_col].nunique() > 1).sum()),
    }


def main() -> None:
    setup_console()
    cfg = load_config()
    ent = build_entrep(cfg)
    oto = build_otoscopy5(cfg)
    ent.to_csv(project_path("data", "interim", "manifest_entrep.csv"), index=False, encoding="utf-8")
    oto.to_csv(project_path("data", "interim", "manifest_otoscopy5.csv"), index=False, encoding="utf-8")
    report = {"entrep": audit(ent, "region"), "otoscopy5": audit(oto, "label")}
    with open(project_path("data", "interim", "data_audit.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["otoscopy5"]["largest_group_share"] > 0.10:
        print("CẢNH BÁO: nhóm lớn nhất > 10% bộ dữ liệu -> giảm dedup_hamming_threshold trong config.yaml")


if __name__ == "__main__":
    main()
