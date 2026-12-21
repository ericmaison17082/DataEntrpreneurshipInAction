"""ScopericFlo – Web demo 4 tab (Phase 5).

Chạy (từ thư mục gốc ENT_Copilot):  streamlit run app/streamlit_app.py
Đầu vào: outputs/experiment_results.json (NGUỒN SỐ DUY NHẤT), data/sim/*, data/interim/*, ảnh ENTRep.
Nguyên tắc: dữ liệu vận hành gắn nhãn MÔ PHỎNG; đầu ra AI là "bản nháp / gợi ý tham khảo", bác sĩ duyệt.
"""
from __future__ import annotations

import io
from datetime import date, datetime

import cv2
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ent_copilot.common.config import load_config, project_path
from ent_copilot.common.results import load_results
from ent_copilot.cv.quick_tools import (REGION_VI, blur_threshold, entrep_index, motion_blur, phrase_library,
                                        sharpness)
from ent_copilot.inventory.fefo import (apply_issue, duplicate_ingredients, fefo_issue, initial_lots, load_sku,
                                        near_expiry, parse_invoice_text)

BLUE, BLUE_D, DARK, CREAM, RED, LIGHT, GREY = "#84A9C9", "#4F7CA3", "#3D3832", "#F8F6EE", "#C0504D", "#C9DAE8", "#9A948C"
TODAY = date(2026, 12, 21)  # ngày demo = ngày sau dữ liệu cuối (20/12/2026)
SIM = "MÔ PHỎNG"
COND_VI = {"viem_mui_di_ung": "Viêm mũi dị ứng", "viem_mui_xoang_cap": "Viêm mũi xoang cấp",
           "viem_hong_cap": "Viêm họng cấp", "viem_tai_giua_cap": "Viêm tai giữa cấp", "nut_ray_tai": "Nút ráy tai",
           "viem_tai_ngoai": "Viêm tai ngoài", "trao_nguoc_hong_TQ": "Trào ngược họng – thanh quản"}

st.set_page_config(page_title="ScopericFlo – demo", page_icon="🩺", layout="wide")
st.markdown(f"""<style>
.block-container {{padding-top: 1.6rem;}}
.sf-badge {{display:inline-block;padding:2px 8px;border-radius:6px;background:{LIGHT};color:{DARK};font-size:0.78rem;font-weight:600;}}
.sf-sim {{display:inline-block;padding:2px 8px;border-radius:6px;background:#F3D9D8;color:#7A2C2A;font-size:0.78rem;font-weight:600;}}
div[data-testid="stMetricValue"] {{color:{DARK};}}
</style>""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------- dữ liệu (cache)
@st.cache_data
def results() -> dict:
    return load_results()


@st.cache_data
def ent_index() -> pd.DataFrame:
    return entrep_index()


@st.cache_data
def phrases() -> dict:
    return phrase_library()


@st.cache_data(show_spinner="Đang tính ngưỡng độ nét…")
def blur_thr() -> tuple[float, str]:
    return blur_threshold()


@st.cache_data
def sim_daily() -> pd.DataFrame:
    return pd.read_csv(project_path("data", "sim", "daily_visits.csv"), parse_dates=["date"])


@st.cache_data
def env_daily() -> pd.DataFrame:
    return pd.read_csv(project_path("data", "public", "hanoi_env_daily.csv"), parse_dates=["date"])


@st.cache_data
def read_csv(*parts: str, dates=("date",)) -> pd.DataFrame | None:
    p = project_path(*parts)
    return pd.read_csv(p, parse_dates=list(dates)) if p.exists() else None


def read_img(path: str) -> np.ndarray | None:
    p = project_path(path)
    return cv2.imread(str(p)) if p.exists() else None


def rgb(img: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def fmt_vnd(x: float) -> str:
    return f"{x:,.0f}".replace(",", ".") + " ₫"


def fig_style(fig: go.Figure, h: int = 320) -> go.Figure:
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="white", plot_bgcolor="white",
                      font=dict(color=DARK), legend=dict(orientation="h", y=1.12, x=0), hovermode="x unified")
    fig.update_xaxes(showgrid=False, linecolor=DARK)
    fig.update_yaxes(gridcolor="#ECEAE4", zeroline=False)
    return fig


def try_draft_model():
    """Dùng mô hình Phase 3 (P3.4: ent_copilot.cv.draft_report.draft) nếu đã có; nếu chưa trả về None."""
    try:
        from ent_copilot.cv.draft_report import draft  # type: ignore
        return draft
    except Exception:
        return None


# ----------------------------------------------------------------------------- trạng thái phiên
cfg = load_config()
R = results()
sku = load_sku()
sku["display_name"] = sku["brand_example"].where(sku["brand_example"].notna(), sku["active_ingredient"])
if "lots" not in st.session_state:
    st.session_state.lots = initial_lots(TODAY)
    st.session_state.records = []     # phiếu nội soi đã duyệt
    st.session_state.rx_log = []      # đơn đã xuất

# ----------------------------------------------------------------------------- đầu trang
c1, c2 = st.columns([3, 2])
with c1:
    st.markdown(f"<h2 style='margin-bottom:0;color:{DARK}'>ScopericFlo</h2>"
                f"<div style='color:{DARK}'>Trợ lý vận hành nội soi &amp; tủ thuốc cho phòng khám Tai Mũi Họng nhỏ</div>",
                unsafe_allow_html=True)
with c2:
    st.markdown(f"<div style='text-align:right;margin-top:10px'><span class='sf-badge'>Ngày demo {TODAY:%d/%m/%Y}</span> "
                f"<span class='sf-sim'>Dữ liệu vận hành {SIM}</span></div>", unsafe_allow_html=True)
st.caption("Mọi đầu ra AI là **bản nháp / gợi ý tham khảo** – bác sĩ xem xét, sửa và chịu trách nhiệm cuối cùng. "
           "Không lưu tên, số điện thoại bệnh nhân cùng ảnh; hồ sơ dùng mã giả danh (Luật 91/2025/QH15, NĐ 356/2025/NĐ-CP).")

tab1, tab2, tab3, tab4 = st.tabs(["① Nội soi & phiếu 1 chạm", "② Kê đơn & tủ thuốc FEFO",
                                  "③ Dự báo cao điểm (PM2.5)", "④ Dashboard phòng khám"])

# ============================================================================= TAB 1
with tab1:
    idx = ent_index()
    thr, thr_src = blur_thr()
    draft_fn = try_draft_model()
    src = st.radio("Nguồn ảnh", ["Thư mục máy nội soi (Watch Folder – ảnh mẫu ENTRep)", "Tải ảnh lên thủ công"],
                   horizontal=True)
    images: list[tuple[str, np.ndarray, str | None, str]] = []   # (tên, ảnh, vùng nếu biết, mô tả gốc)
    pid = None
    if src.startswith("Thư mục"):
        avail = idx[idx["exists"]]
        if avail.empty:
            st.warning("Chưa thấy ảnh ENTRep trong data/ear_images/images.")
        else:
            revisit = avail.groupby("patient_pseudo_id")["visit_date"].nunique()
            pids = sorted(avail["patient_pseudo_id"].unique(), key=lambda p: (-revisit.get(p, 0), p))
            cc = st.columns([1, 1, 2])
            pid = cc[0].selectbox("Mã bệnh nhân (giả danh)", pids,
                                  format_func=lambda p: f"{p}  ({revisit.get(p, 1)} lần khám)")
            visits = sorted(avail.loc[avail["patient_pseudo_id"] == pid, "visit_date"].dropna().unique(), reverse=True)
            vdate = cc[1].selectbox("Lần khám", visits, format_func=lambda d: pd.Timestamp(d).strftime("%d/%m/%Y"))
            demo_blur = cc[2].toggle("Giả lập trẻ cựa quậy: làm mờ ngẫu nhiên 1 ảnh (kiểm tra bộ lọc mờ)", value=True)
            sub = avail[(avail["patient_pseudo_id"] == pid) & (avail["visit_date"] == vdate)]
            for k, r in enumerate(sub.itertuples()):
                im = read_img(r.path)
                if im is None:
                    continue
                if demo_blur and k == 0:
                    im = motion_blur(im, 25)
                # tên hiển thị dùng mã giả danh, không lộ mã gốc trong tên tệp
                images.append((f"{pid}_{pd.Timestamp(vdate):%Y%m%d}_anh{k + 1}", im, r.region, r.desc_vi))
    else:
        ups = st.file_uploader("Ảnh nội soi (PNG/JPG)", type=["png", "jpg", "jpeg"], accept_multiple_files=True)
        for u in ups or []:
            im = cv2.imdecode(np.frombuffer(u.read(), np.uint8), cv2.IMREAD_COLOR)
            if im is not None:
                images.append((u.name, im, None, ""))

    if images:
        st.markdown(f"**Bước 1 – Lọc khung hình mờ** · ngưỡng điểm nét = {thr:.0f} "
                    f"<span class='sf-badge'>{thr_src}</span>", unsafe_allow_html=True)
        cols = st.columns(5)
        scored = []
        for i, (name, im, region, desc) in enumerate(images):
            s = sharpness(im)
            ok = s >= thr
            scored.append((name, im, region, desc, s, ok))
            with cols[i % len(cols)]:
                st.image(rgb(im), width="stretch")
                st.markdown(("✅ Rõ nét" if ok else "⚠️ Mờ – đề nghị bỏ") +
                            f" · điểm {s:.0f}" + (f"<br><span class='sf-badge'>{REGION_VI.get(region, region)}</span>"
                                                    if region else ""), unsafe_allow_html=True)
        good = [x for x in scored if x[5]]
        st.caption(f"Giữ {len(good)}/{len(scored)} ảnh. Điểm nét = phương sai Laplacian (ảnh xám 512 px).")

        st.markdown("**Bước 2 – Phiếu nháp mô tả** (bác sĩ tick/sửa rồi duyệt 1 chạm)")
        if not good:
            st.info("Không còn ảnh rõ nét để lập phiếu.")
        else:
            pick = st.selectbox("Ảnh dùng cho phiếu", range(len(good)),
                                format_func=lambda i: f"{good[i][0]} · điểm nét {good[i][4]:.0f}")
            name, im, region, desc, s, _ = good[pick]
            lib = phrases()
            pc1, pc2 = st.columns([0.8, 1.6])
            with pc1:
                st.image(rgb(im), width="stretch")
            with pc2:
                suggestion = None
                if draft_fn is not None:
                    try:
                        suggestion = draft_fn(im)
                        region = suggestion.get("region", region)
                        st.success("Vùng & cụm từ gợi ý từ mô hình Phase 3 (tham khảo).")
                    except Exception as e:  # mô hình lỗi -> quay về chọn tay
                        st.warning(f"Mô hình Phase 3 chưa chạy được ({e}); chuyển sang chọn tay.")
                else:
                    st.info("Mô hình nhận dạng vùng (Phase 3) chưa được cài: vùng lấy từ nhãn ảnh mẫu / bác sĩ chọn. "
                            "Danh sách cụm từ xếp theo tần suất trong 566 phiếu ENTRep.")
                regions = list(REGION_VI)
                region = st.selectbox("Vùng khám", regions, index=regions.index(region) if region in regions else 0,
                                      format_func=REGION_VI.get)
                opts = [p[0] for p in lib.get(region, [])][:14]
                if suggestion and suggestion.get("candidates"):
                    opts = [c["desc_vi"] for c in suggestion["candidates"]] + [o for o in opts if o not in
                                                                                [c["desc_vi"] for c in suggestion["candidates"]]]
                chosen = st.multiselect("Cụm từ mô tả (tick chọn)", opts, key=f"ph_{name}")
                text = st.text_area("Mô tả lâm sàng (bác sĩ sửa tự do)",
                                    value="; ".join(chosen), height=90, key=f"tx_{name}_{len(chosen)}")
                if desc:
                    with st.expander("Đối chiếu: mô tả gốc của bác sĩ trong bộ dữ liệu"):
                        st.write(desc)
                if st.button("✔ Bác sĩ duyệt & lưu phiếu", type="primary", disabled=not text.strip()):
                    rec = {"thoi_gian": datetime.now().strftime("%d/%m/%Y %H:%M"), "ma_bn": pid or "BN-moi",
                           "anh": name, "vung": REGION_VI[region], "mo_ta": text.strip(), "trang_thai": "Bác sĩ đã duyệt"}
                    st.session_state.records.append(rec)
                    st.success("Đã lưu vào hồ sơ (mã giả danh).")
            if st.session_state.records:
                rec_df = pd.DataFrame(st.session_state.records)
                st.dataframe(rec_df, hide_index=True, width="stretch")
                buf = io.StringIO()
                for r in st.session_state.records:
                    buf.write(f"PHIẾU NỘI SOI TMH – {r['thoi_gian']}\nMã BN: {r['ma_bn']}\nVùng: {r['vung']}\n"
                              f"Mô tả: {r['mo_ta']}\nTrạng thái: {r['trang_thai']}\n\n")
                st.download_button("Tải phiếu (.txt)", buf.getvalue().encode("utf-8"), "phieu_noi_soi.txt")

        if pid:
            st.markdown("**Bước 3 – So sánh tái khám** (cùng bệnh nhân, cùng vùng, các lần khám khác nhau)")
            hist = idx[(idx["patient_pseudo_id"] == pid) & idx["exists"]]
            multi = hist.groupby("region")["visit_date"].nunique()
            regs = multi[multi > 1].index.tolist()
            if not regs:
                st.caption("Bệnh nhân này chỉ có 1 lần khám cho mỗi vùng.")
            else:
                rg = st.selectbox("Vùng so sánh", regs, format_func=REGION_VI.get)
                h = hist[hist["region"] == rg].sort_values("visit_date").drop_duplicates("visit_date")
                cols = st.columns(max(len(h), 3))
                for col, r in zip(cols, h.itertuples()):
                    im = read_img(r.path)
                    with col:
                        st.markdown(f"**{pd.Timestamp(r.visit_date):%d/%m/%Y}**")
                        if im is not None:
                            st.image(rgb(im), width="stretch")
                        st.caption(r.desc_vi)

    gc = sorted(project_path("outputs", "figures", "vi").glob("gradcam*.png"))
    with st.expander("Vùng chú ý Grad-CAM (giai đoạn 2 – gợi ý tham khảo, chưa kiểm định lâm sàng)"):
        if gc:
            st.image(str(gc[0]), width="stretch")
        else:
            st.caption("Chờ kết quả Phase 3 (P3.3). Giai đoạn 1 của sản phẩm không dùng tính năng này.")

# ============================================================================= TAB 2
with tab2:
    lots = st.session_state.lots
    sc = cfg["simulation"]
    left, right = st.columns([1.15, 1])
    with left:
        st.markdown("**Kê đơn theo phác đồ mẫu của phòng khám**")
        cond_by_prot = {v["protocol"]: k for k, v in sc["conditions"].items() if v["protocol"] != "NONE"}
        prot = st.selectbox("Phác đồ", list(sc["protocols"]), format_func=lambda p: f"{p} – {COND_VI[cond_by_prot[p]]}")
        child = st.radio("Đối tượng", ["Người lớn", "Trẻ em"], horizontal=True) == "Trẻ em"
        base = sc["protocols"][prot]["child" if child else "adult"]
        extra = st.multiselect("Thêm thuốc ngoài phác đồ", [d for d in sku["drug_id"] if d not in base],
                               format_func=lambda d: f"{d} · {sku.set_index('drug_id').at[d, 'display_name']}")
        rx = pd.DataFrame([{"drug_id": d, "so_luong": q} for d, q in base.items()] +
                          [{"drug_id": d, "so_luong": 1} for d in extra])
        if rx.empty:
            st.info("Phác đồ này không kê thuốc.")
        else:
            info = sku.set_index("drug_id")
            rx["ten_thuoc"] = rx["drug_id"].map(info["brand_example"]).fillna(rx["drug_id"].map(info["active_ingredient"]))
            rx["hoat_chat"] = rx["drug_id"].map(info["active_ingredient"])
            rx = st.data_editor(rx[["drug_id", "ten_thuoc", "hoat_chat", "so_luong"]], hide_index=True,
                                disabled=["drug_id", "ten_thuoc", "hoat_chat"], width="stretch",
                                column_config={"drug_id": "Mã", "ten_thuoc": "Tên thuốc", "hoat_chat": "Hoạt chất",
                                               "so_luong": st.column_config.NumberColumn("Số lượng", min_value=0, step=1)})
            for ing, ids in duplicate_ingredients(rx["drug_id"].tolist(), sku):
                st.error(f"⚠️ Trùng hoạt chất **{ing}**: {', '.join(ids)} – bác sĩ kiểm tra lại.")
            plan_rows, short_any, plans = [], False, []
            for r in rx.itertuples():
                plan, short = fefo_issue(lots, r.drug_id, int(r.so_luong), TODAY)
                plans += plan
                for p in plan:
                    dl = (p.expiry - TODAY).days
                    plan_rows.append({"Mã": p.drug_id, "Lô": p.lot_no, "HSD": p.expiry.strftime("%d/%m/%Y"),
                                      "Còn (ngày)": dl, "Xuất": p.qty})
                if short:
                    short_any = True
                    st.warning(f"Thiếu {short} đơn vị {r.drug_id} trong tủ – gợi ý kê đơn mua ngoài hoặc thuốc thay thế.")
            st.markdown("**Kế hoạch xuất theo FEFO** (lô hết hạn trước xuất trước)")
            st.dataframe(pd.DataFrame(plan_rows), hide_index=True, width="stretch")
            if st.button("✔ Bác sĩ xác nhận đơn & trừ kho", type="primary", disabled=not plans):
                st.session_state.lots = apply_issue(lots, plans)
                st.session_state.rx_log.append({"thoi_gian": datetime.now().strftime("%H:%M"), "phac_do": prot,
                                                "so_dong": len(rx), "don_vi": int(rx["so_luong"].sum())})
                st.success("Đã trừ kho theo lô.")
                st.rerun()
    with right:
        lots = st.session_state.lots
        val = (lots.merge(sku[["drug_id", "unit_price_vnd"]], on="drug_id")
               .eval("qty * unit_price_vnd * @cfg['inventory']['purchase_cost_share']").sum())
        ne = near_expiry(lots, TODAY, cfg["inventory"]["near_expiry_days"])
        m1, m2, m3 = st.columns(3)
        m1.metric("Giá trị tồn (giá nhập)", f"{val / 1e6:.1f} tr")
        m2.metric("Lô cận date ≤ 90 ngày", int((ne["level"] == "amber").sum() + (ne["level"] == "red").sum()))
        m3.metric("Lô ≤ 60 ngày", int((ne["level"] == "red").sum()))
        st.markdown(f"**Cảnh báo cận date** <span class='sf-sim'>{SIM}</span>", unsafe_allow_html=True)
        if ne.empty:
            st.caption("Không có lô cận date.")
        else:
            show = ne.assign(**{"Mức": ne["level"].map({"red": "🔴 ≤60 ngày", "amber": "🟠 61–90 ngày", "expired": "⛔ hết hạn"}),
                                "HSD": pd.to_datetime(ne["expiry"]).dt.strftime("%d/%m/%Y")})
            st.dataframe(show[["drug_id", "lot_no", "HSD", "days_left", "qty", "Mức"]]
                         .rename(columns={"drug_id": "Mã", "lot_no": "Lô", "days_left": "Còn (ngày)", "qty": "SL"}),
                         hide_index=True, width="stretch")
        st.markdown("**Tồn kho theo mã**")
        stock = lots.groupby("drug_id")["qty"].sum().rename("Tồn").to_frame().join(
            sku.set_index("drug_id")[["brand_example", "pack"]].fillna("—")).reset_index()
        st.dataframe(stock.rename(columns={"drug_id": "Mã", "brand_example": "Tên", "pack": "Quy cách"}),
                     hide_index=True, width="stretch", height=260)
        with st.expander("Nhập kho nhanh từ hóa đơn (OCR – bản demo nhận văn bản đã nhận dạng)"):
            sample = "Klamentin 625 | KL2312 | 15/08/2027 | 20\nAvamys | AV0925 | 30/03/2027 | 6\nXisat | XS01 | 2028-01-31 | 24"
            txt = st.text_area("Văn bản hóa đơn (Tên | Lô | HSD | SL)", sample, height=100)
            parsed = parse_invoice_text(txt, sku)
            st.dataframe(parsed, hide_index=True, width="stretch")
            okp = parsed.dropna(subset=["drug_id", "expiry"])
            if st.button("Nhập các dòng hợp lệ vào tủ", disabled=okp.empty):
                st.session_state.lots = pd.concat([st.session_state.lots, okp[["drug_id", "lot_no", "expiry", "qty"]]],
                                                  ignore_index=True)
                st.success(f"Đã nhập {len(okp)} lô.")
                st.rerun()
            st.caption("Bản thương mại dùng OCR ảnh hóa đơn; bản demo nhận văn bản để minh họa bước khớp danh mục.")

# ============================================================================= TAB 3
with tab3:
    fv = R.get("forecast", {}).get("visits")
    nxt = read_csv("data", "interim", "forecast_next7.csv")
    if not fv or nxt is None:
        st.warning("Chưa có kết quả Phase 4: chạy python -m ent_copilot.forecast.train_forecast.")
    else:
        st.markdown(f"**Dự báo 7 ngày tới** <span class='sf-sim'>{SIM}</span> · mô hình `{fv['best_realistic_model']}`, "
                    f"MAE kiểm tra {fv['by_model'][fv['best_realistic_model']]['mae']:.1f} lượt/ngày "
                    f"(Seasonal Naive {fv['by_model']['seasonal_naive']['mae']:.1f})", unsafe_allow_html=True)
        a, b = st.columns([1.2, 1])
        with a:
            wd = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
            xl = [f"{wd[d.dayofweek]} {d:%d/%m}" for d in nxt["date"]]
            fig = go.Figure(go.Bar(x=xl, y=nxt["visits_fcst"], marker_color=BLUE_D,
                                   hovertemplate="%{x}: %{y:.0f} lượt<extra></extra>"))
            mae = fv["by_model"][fv["best_realistic_model"]]["mae"]
            fig.add_trace(go.Scatter(x=xl, y=nxt["visits_fcst"] + mae, mode="markers",
                                     marker=dict(symbol="line-ew-open", size=18, color=GREY), name=f"+MAE",
                                     hoverinfo="skip"))
            fig.update_layout(showlegend=False, title=dict(text="Lượt khám dự báo/ngày", x=0, font=dict(size=13)))
            st.plotly_chart(fig_style(fig, 300), width="stretch")
            st.caption("Vạch xám = dự báo + sai số trung bình (MAE) để hình dung độ bất định.")
        with b:
            env = env_daily().tail(28)
            fig = go.Figure(go.Scatter(x=env["date"], y=env["pm25_mean"], mode="lines+markers", line=dict(color=DARK, width=2),
                                       marker=dict(size=5), hovertemplate="%{x|%d/%m}: %{y:.0f} µg/m³<extra></extra>"))
            fig.add_hline(y=15, line_dash="dot", line_color=RED, annotation_text="Khuyến nghị WHO 24h = 15 µg/m³", annotation_position="top right")
            fig.update_layout(title=dict(text="PM2.5 Hà Nội 28 ngày qua (Open-Meteo, thật)", x=0, font=dict(size=13)))
            st.plotly_chart(fig_style(fig, 300), width="stretch")

        st.markdown("**Gợi ý định mức nhập thuốc tuần tới** (dự báo 10 ngày + tồn an toàn − tồn khả dụng)")
        z = st.select_slider("Mức an toàn z (cao hơn = ít thiếu thuốc hơn, tồn nhiều hơn)", [0.84, 1.28, 1.65, 2.05], 1.65)
        fsd = read_csv("data", "interim", "forecast_sku_daily.csv", dates=("origin", "date"))
        cover = cfg["inventory"]["coverage_days"]
        rows = []
        lots_now = st.session_state.lots
        for s in sku["drug_id"]:
            f7 = nxt[s].to_numpy()
            f = f7.sum() + (cover - 7) * f7.mean()
            sig = 0.25 * f7.sum()
            if fsd is not None:
                wk = fsd[fsd["drug_id"] == s].groupby("origin")[["fcst", "actual"]].sum().tail(12)
                if len(wk) >= 4:
                    sig = float((wk["actual"] - wk["fcst"]).std(ddof=1))
            usable = lots_now[(lots_now["drug_id"] == s) &
                              (pd.to_datetime(lots_now["expiry"]) > pd.Timestamp(TODAY) + pd.Timedelta(days=cover))]["qty"].sum()
            target = f + z * sig * np.sqrt(cover / 7)
            info_s = sku.set_index("drug_id").loc[s]
            name_s = info_s["brand_example"] if isinstance(info_s["brand_example"], str) else info_s["active_ingredient"]
            rows.append({"Mã": s, "Tên": name_s, "Dự báo 7 ngày": round(f7.sum()),
                         "Mức cần (10 ngày + an toàn)": round(target), "Tồn khả dụng": int(usable),
                         "Đề nghị nhập": max(0, int(np.ceil(target - usable)))})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("Tồn khả dụng không tính các lô hết hạn trong 10 ngày tới. σ = độ lệch chuẩn sai số dự báo 12 tuần gần nhất.")

        with st.expander("Kiểm chứng lùi 52 tuần (walk-forward) – dữ liệu vận hành MÔ PHỎNG"):
            test = read_csv("data", "interim", "forecast_visits_test.csv", dates=("origin", "date"))
            best = fv["best_realistic_model"]
            wk = test.groupby("origin")[["y", "seasonal_naive", best]].sum()
            wk = wk[wk["y"] > 0]
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=wk.index, y=wk["seasonal_naive"], name="Seasonal Naive", line=dict(color=RED, dash="dash")))
            fig.add_trace(go.Scatter(x=wk.index, y=wk[best], name=f"{best} (dự báo)", line=dict(color=BLUE_D, width=3)))
            fig.add_trace(go.Scatter(x=wk.index, y=wk["y"], name="Thực tế (mô phỏng)", line=dict(color=DARK), mode="lines+markers"))
            fig.update_yaxes(title="Lượt khám/tuần")
            st.plotly_chart(fig_style(fig, 340), width="stretch")
            pw = R["forecast"]["peak_weeks"]
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Giảm MAE so với Naive", f"{fv['best_vs_naive_mae_reduction_pct']:.1f}%")
            k2.metric("Cách sàn nhiễu", f"{fv['best_gap_to_floor_pct']:.1f}%")
            k3.metric("PM2.5 ngày đích (cận trên)", f"−{fv['oracle_gain_lgbm_mae_pct']:.1f}% MAE")
            k4.metric("F1 tuần cao điểm (tốt nhất)", f"{max(v['f1'] for k, v in pw['by_model'].items() if k != 'true_mu'):.2f}")
            st.caption("Diễn giải đầy đủ: docs/phase4_forecast_inventory.md")

# ============================================================================= TAB 4
with tab4:
    d = sim_daily()
    last30 = d[(d["date"] > d["date"].max() - pd.Timedelta(days=30)) & d["open"]]
    prev30 = d[(d["date"] <= d["date"].max() - pd.Timedelta(days=30)) &
               (d["date"] > d["date"].max() - pd.Timedelta(days=60)) & d["open"]]
    st.markdown(f"**Vận hành 30 ngày gần nhất** <span class='sf-sim'>{SIM}</span>", unsafe_allow_html=True)
    k = st.columns(5)
    v, pv = last30["visits"].sum(), prev30["visits"].sum()
    k[0].metric("Lượt khám", f"{v:,.0f}".replace(",", "."), f"{(v / pv - 1) * 100:+.1f}% so với 30 ngày trước")
    k[1].metric("TB/ngày mở cửa", f"{last30['visits'].mean():.1f}")
    k[2].metric("Tỷ lệ nội soi", f"{last30['endoscopy'].sum() / v * 100:.0f}%")
    k[3].metric("Bệnh nhi", f"{last30['children'].sum() / v * 100:.0f}%")
    k[4].metric("Tái khám", f"{last30['revisits'].sum() / v * 100:.0f}%")
    d90 = d[d["date"] > d["date"].max() - pd.Timedelta(days=90)]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=d90["date"], y=d90["visits"], marker_color=LIGHT, name="Lượt khám/ngày",
                         hovertemplate="%{x|%d/%m}: %{y} lượt<extra></extra>"))
    fig.add_trace(go.Scatter(x=d90["date"], y=d90["visits"].rolling(7).mean(), line=dict(color=BLUE_D, width=3),
                             name="TB 7 ngày", hoverinfo="skip"))
    st.plotly_chart(fig_style(fig, 280), width="stretch")

    st.markdown("**Bằng chứng thực nghiệm đến hôm nay** (đọc từ experiment_results.json)")
    e = st.columns(4)
    inv = R.get("inventory", {})
    if inv:
        bt, eq = inv["backtest"], inv["tradeoff"]["equal_service"]
        e[0].metric("Tồn kho: FEFO + dự báo vs thủ công", f"−{bt['avg_inv_value_reduction_pct']:.1f}%")
        e[0].caption(f"Đáp ứng đơn {bt['policies']['fefo_forecast']['fill_rate_pct']['mean']:.2f}% vs "
                     f"{bt['policies']['manual']['fill_rate_pct']['mean']:.2f}%")
        e[1].metric("Cùng mức phục vụ: giảm tồn kho", f"{min(x['inv_reduction_pct'] for x in eq):.1f}–"
                    f"{max(x['inv_reduction_pct'] for x in eq):.1f}%")
        e[1].caption("Nội suy trên đường đánh đổi thủ công")
        stv = inv["stress"]
        e[2].metric("Thuốc hủy tránh được nhờ FEFO", f"{stv['fefo_only_expired_saving_vnd_year'] / 1e6:.1f} tr/năm")
        e[2].caption("Kịch bản giả định: mua đợt lớn 8 tuần + lô ngắn hạn; cơ sở = 0")
    if fv:
        e[3].metric("Dự báo lượt khám: giảm sai số", f"{fv['best_vs_naive_mae_reduction_pct']:.1f}%")
        e[3].caption("So với cách lấy số tuần trước")
    cv_res = R.get("cv", {})
    if cv_res:
        st.json(cv_res, expanded=False)
    else:
        st.caption("Chỉ số CV (lọc mờ, vùng giải phẫu, Grad-CAM) sẽ hiện ở đây sau khi chạy Phase 3.")
    a, b = st.columns(2)
    with a:
        st.metric("Phiếu nội soi đã duyệt trong phiên", len(st.session_state.records))
    with b:
        st.metric("Đơn đã xuất kho trong phiên", len(st.session_state.rx_log))
        if st.session_state.rx_log:
            st.dataframe(pd.DataFrame(st.session_state.rx_log), hide_index=True, width="stretch")
