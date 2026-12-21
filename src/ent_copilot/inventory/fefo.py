"""Logic tủ thuốc dùng cho web demo: tồn kho theo lô, xuất FEFO, cảnh báo trùng hoạt chất, cận date, nhập kho từ hóa đơn.

Không có lệnh chạy riêng; được import bởi app/streamlit_app.py và kiểm tra bằng
    python -m ent_copilot.inventory.fefo        (tự kiểm tra nhanh)
Dữ liệu lô ban đầu là MÔ PHỎNG (sinh từ data/sim/sku_master.csv + daily_demand.csv).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

from ent_copilot.common.config import load_config, project_path

DAYS_PER_MONTH = 30.44


@dataclass
class IssueLine:
    drug_id: str
    lot_no: str
    expiry: date
    qty: int


def load_sku() -> pd.DataFrame:
    sku = pd.read_csv(project_path("data", "sim", "sku_master.csv"))
    cat = pd.read_csv(project_path("data", "public", "drug_catalog.csv"))
    extra = cat.set_index("drug_id")[["dosage_form", "strength"]]
    return sku.join(extra, on="drug_id")


def initial_lots(today: date, cover_weeks: float = 2.0, seed: int | None = None) -> pd.DataFrame:
    """Sinh tồn kho theo lô tại `today` (MÔ PHỎNG): ~cover_weeks tuần nhu cầu, 2–3 lô/mã, có lô cận date."""
    cfg = load_config()
    rng = np.random.default_rng(cfg["project"]["seed"] if seed is None else seed)
    sku = load_sku()
    dem = pd.read_csv(project_path("data", "sim", "daily_demand.csv"), parse_dates=["date"]).set_index("date")
    weekly = dem.tail(364).sum() / 52
    rows = []
    for _, s in sku.iterrows():
        total = int(round(weekly[s["drug_id"]] * cover_weeks))
        n = 3 if total >= 15 else 2
        parts = np.diff(np.sort(np.r_[0, rng.choice(np.arange(1, max(total, n)), n - 1, replace=False), total]))
        life = int(s["shelf_life_months"] * DAYS_PER_MONTH)
        for j, q in enumerate(parts):
            if j == 0 and rng.random() < 0.35:      # ~1/3 mã có 1 lô cận date (để demo cảnh báo)
                remain = int(rng.uniform(20, 120))
            elif j == 0:
                remain = int(rng.uniform(0.15, 0.5) * life)
            else:
                remain = int(rng.uniform(0.5, 0.95) * life)
            rows.append({"drug_id": s["drug_id"], "lot_no": f"{s['drug_id']}-{rng.integers(1000, 9999)}",
                         "expiry": today + timedelta(days=remain), "qty": int(q)})
    return pd.DataFrame(rows)


def fefo_issue(lots: pd.DataFrame, drug_id: str, qty: int, today: date) -> tuple[list[IssueLine], int]:
    """Kế hoạch xuất `qty` đơn vị theo FEFO (bỏ lô đã hết hạn). Trả về (các dòng xuất, số còn thiếu)."""
    cand = lots[(lots["drug_id"] == drug_id) & (lots["qty"] > 0) & (pd.to_datetime(lots["expiry"]).dt.date > today)]
    cand = cand.sort_values("expiry")
    plan, need = [], int(qty)
    for _, r in cand.iterrows():
        if need == 0:
            break
        take = min(need, int(r["qty"]))
        plan.append(IssueLine(drug_id, r["lot_no"], pd.Timestamp(r["expiry"]).date(), take))
        need -= take
    return plan, need


def apply_issue(lots: pd.DataFrame, plan: list[IssueLine]) -> pd.DataFrame:
    lots = lots.copy()
    for p in plan:
        lots.loc[lots["lot_no"] == p.lot_no, "qty"] -= p.qty
    return lots


def duplicate_ingredients(drug_ids: list[str], sku: pd.DataFrame) -> list[tuple[str, list[str]]]:
    """Các hoạt chất xuất hiện ở ≥2 mã thuốc trong cùng đơn."""
    sub = sku[sku["drug_id"].isin(drug_ids)]
    out = []
    for ing, g in sub.groupby("active_ingredient"):
        if len(g) > 1:
            out.append((ing, g["drug_id"].tolist()))
    return out


def near_expiry(lots: pd.DataFrame, today: date, days: int = 90) -> pd.DataFrame:
    d = lots[lots["qty"] > 0].copy()
    d["days_left"] = (pd.to_datetime(d["expiry"]) - pd.Timestamp(today)).dt.days
    d["level"] = np.select([d["days_left"] <= 0, d["days_left"] <= 60, d["days_left"] <= days],
                           ["expired", "red", "amber"], "ok")
    return d[d["level"] != "ok"].sort_values("days_left")


INVOICE_RE = re.compile(
    r"(?P<name>.+?)\s*[|;,\t]\s*(?:lô|lo|lot)?\s*:?\s*(?P<lot>[A-Za-z0-9\-]+)\s*[|;,\t]\s*"
    r"(?:hsd|hd|exp)?\s*:?\s*(?P<exp>\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4}|\d{4}-\d{2}-\d{2})\s*[|;,\t]\s*"
    r"(?:sl)?\s*:?\s*(?P<qty>\d+)", re.IGNORECASE)


def parse_invoice_text(text: str, sku: pd.DataFrame) -> pd.DataFrame:
    """Đọc văn bản hóa đơn đã nhận dạng (OCR) dạng 'Tên thuốc | Lô | HSD | SL' và khớp với danh mục tủ thuốc."""
    rows = []
    for line in text.splitlines():
        m = INVOICE_RE.search(line.strip())
        if not m:
            continue
        name = m["name"].strip().lower()
        hit = sku[sku.apply(lambda r: any(w and w.lower() in name for w in
                                          [str(r["brand_example"]).split(" (")[0].split(" / ")[0],
                                           str(r["active_ingredient"])]), axis=1)]
        raw = m["exp"]
        exp = pd.to_datetime(raw, format="%Y-%m-%d", errors="coerce") if re.match(r"\d{4}-", raw) \
            else pd.to_datetime(raw.replace(".", "/").replace("-", "/"), dayfirst=True, errors="coerce")
        rows.append({"line": line.strip(), "drug_id": hit["drug_id"].iloc[0] if len(hit) else None,
                     "lot_no": m["lot"], "expiry": exp.date() if pd.notna(exp) else None, "qty": int(m["qty"])})
    return pd.DataFrame(rows, columns=["line", "drug_id", "lot_no", "expiry", "qty"])


if __name__ == "__main__":
    today = date(2026, 12, 21)
    lots = initial_lots(today)
    sku = load_sku()
    print(lots.groupby("drug_id")["qty"].sum().to_string())
    plan, short = fefo_issue(lots, "D02", 30, today)
    print("FEFO D02 x30:", plan, "thiếu", short)
    print("Trùng hoạt chất:", duplicate_ingredients(["D02", "D03", "D25"], sku))
    print(near_expiry(lots, today).head())
    print(parse_invoice_text("Klamentin 625 | KL2312 | 15/08/2027 | 20\nXisat | XS01 | 2028-01-31 | 12", sku))
