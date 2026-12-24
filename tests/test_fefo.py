"""Logic tủ thuốc: xuất lô gần hạn trước, cảnh báo trùng hoạt chất, cận hạn, đọc hóa đơn."""
from datetime import date, timedelta

import pandas as pd

from ent_copilot.inventory.fefo import (apply_issue, duplicate_ingredients, fefo_issue, load_sku, near_expiry,
                                        parse_invoice_text)

TODAY = date(2026, 12, 21)


def lots():
    d = lambda n: TODAY + timedelta(days=n)
    return pd.DataFrame([
        {"drug_id": "D02", "lot_no": "xa", "expiry": d(300), "qty": 10},
        {"drug_id": "D02", "lot_no": "gan", "expiry": d(30), "qty": 5},
        {"drug_id": "D02", "lot_no": "het_han", "expiry": d(-1), "qty": 99},
        {"drug_id": "D03", "lot_no": "khac", "expiry": d(80), "qty": 7},
    ])


def test_xuat_lo_gan_han_truoc_va_bo_lo_het_han():
    plan, short = fefo_issue(lots(), "D02", 8, TODAY)
    assert [(p.lot_no, p.qty) for p in plan] == [("gan", 5), ("xa", 3)]
    assert short == 0


def test_bao_so_luong_con_thieu():
    plan, short = fefo_issue(lots(), "D02", 20, TODAY)
    assert sum(p.qty for p in plan) == 15 and short == 5


def test_tru_kho_dung_lo():
    plan, _ = fefo_issue(lots(), "D02", 8, TODAY)
    after = apply_issue(lots(), plan).set_index("lot_no")["qty"]
    assert after["gan"] == 0 and after["xa"] == 7 and after["khac"] == 7


def test_canh_bao_trung_hoat_chat():
    dup = duplicate_ingredients(["D02", "D03", "D25"], load_sku())
    assert len(dup) == 1 and sorted(dup[0][1]) == ["D02", "D03"]


def test_muc_canh_bao_can_han():
    level = near_expiry(lots(), TODAY).set_index("lot_no")["level"].to_dict()
    assert level == {"het_han": "expired", "gan": "red", "khac": "amber"}


def test_doc_dong_hoa_don():
    r = parse_invoice_text("Klamentin 625 | KL2312 | 15/08/2027 | 20", load_sku()).iloc[0]
    assert (r["drug_id"], r["lot_no"], r["expiry"], r["qty"]) == ("D02", "KL2312", date(2027, 8, 15), 20)
