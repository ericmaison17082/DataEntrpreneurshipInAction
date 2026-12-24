"""Phase 8 – Sinh pitch deck ScopericFlo (.pptx) từ template slide.pptx của nhóm.

Chạy (từ thư mục ENT_Copilot):  python slides/build_deck.py [--template ../slide.pptx]
Đầu vào: template slide.pptx (màu #84A9C9 / #3D3832 / nền #F8F6EE; font Public Sans, TAN Nimbus),
         outputs/experiment_results.json (mọi con số), report_vi/hinh/demo_tab*.png (ảnh demo)
Đầu ra:  slides/ScopericFlo_PitchDeck.pptx, slides/speaker_notes.md, slides/QA_10_cau.md

Ghi chú: tiêu đề tiếng Việt dùng Public Sans (có đủ dấu tiếng Việt); TAN Nimbus chỉ dùng cho chữ "ScopericFlo"
vì font trang trí này có thể thiếu dấu tiếng Việt.
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "outputs" / "experiment_results.json").read_text(encoding="utf-8"))

BLUE, BLUE_D, DARK, CREAM, RED = (RGBColor.from_string(c) for c in ("84A9C9", "4F7CA3", "3D3832", "F8F6EE", "C0504D"))
LIGHT = RGBColor.from_string("C9DAE8")
HEAD = "Public Sans Bold"   # tên font như template dùng cho chữ đậm
BODY = "Public Sans"
BRAND = "TAN Nimbus"


# ----------------------------------------------------------------------------- định dạng số kiểu Việt Nam
def g(path: str):
    node = R
    for k in path.split("."):
        node = node[int(k)] if isinstance(node, list) else node[k]
    return node


def vn(x: float, d: int = 0) -> str:
    s = f"{x:,.{d}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def tr(path: str, d: int = 1) -> str:      # triệu đồng
    return vn(g(path) / 1e6, d)


def ty(path: str, d: int = 2) -> str:      # tỷ đồng
    return vn(g(path) / 1e9, d)


def k(path: str) -> str:                    # nghìn đồng
    return vn(g(path) / 1e3)


# ----------------------------------------------------------------------------- tiện ích python-pptx
def duplicate_slide(prs, src):
    """Nhân bản 1 slide (giữ hình vẽ, ảnh) và thêm vào cuối bài."""
    new = prs.slides.add_slide(src.slide_layout)
    for shp in list(new.shapes):
        shp._element.getparent().remove(shp._element)
    rid_map = {}
    for rel in src.part.rels.values():
        if "notesSlide" in rel.reltype or "slideLayout" in rel.reltype:
            continue
        rid_map[rel.rId] = new.part.relate_to(rel._target, rel.reltype) if not rel.is_external else \
            new.part.relate_to(rel.target_ref, rel.reltype, is_external=True)
    for el in src.shapes._spTree.iterchildren():
        if el.tag.endswith("}nvGrpSpPr") or el.tag.endswith("}grpSpPr"):
            continue
        new.shapes._spTree.append(copy.deepcopy(el))
    for el in new.shapes._spTree.iter():
        for attr in (qn("r:embed"), qn("r:link"), qn("r:id")):
            if el.get(attr) in rid_map:
                el.set(attr, rid_map[el.get(attr)])
    bg = src._element.find(qn("p:cSld")).find(qn("p:bg"))
    if bg is not None:
        new._element.find(qn("p:cSld")).insert(0, copy.deepcopy(bg))
    return new


def reorder(prs, order: list[int]):
    """Sắp xếp lại slide theo danh sách chỉ số (0-based); slide không có trong danh sách bị xóa."""
    lst = prs.slides._sldIdLst
    ids = list(lst)
    for el in ids:
        lst.remove(el)
    keep = set(order)
    for i in order:
        lst.append(ids[i])
    for i, el in enumerate(ids):
        if i not in keep:
            prs.part.drop_rel(el.get(qn("r:id")))


def shape(slide, sid: int):
    for s in slide.shapes:
        if s.shape_id == sid:
            return s
    raise KeyError(sid)


def remove(slide, *sids):
    for sid in sids:
        el = shape(slide, sid)._element
        el.getparent().remove(el)


def set_text(shp, paras, size=None, font=None, color=None, bold=None, align=None, anchor=None, spacing=None):
    """paras: list các đoạn; mỗi đoạn là str hoặc list[(text, dict)] – giữ định dạng run đầu của template."""
    tf = shp.text_frame
    p0 = tf.paragraphs[0]
    r0 = p0.runs[0] if p0.runs else None
    rpr = copy.deepcopy(r0._r.find(qn("a:rPr"))) if r0 is not None and r0._r.find(qn("a:rPr")) is not None else None
    ppr = copy.deepcopy(p0._p.find(qn("a:pPr"))) if p0._p.find(qn("a:pPr")) is not None else None
    for p in list(tf.paragraphs)[1:]:
        p._p.getparent().remove(p._p)
    for r in list(p0.runs):
        r._r.getparent().remove(r._r)
    tf.word_wrap = True
    if anchor is not None:
        tf.vertical_anchor = anchor
    for i, para in enumerate(paras):
        p = p0 if i == 0 else tf.add_paragraph()
        if i > 0 and ppr is not None:
            p._p.insert(0, copy.deepcopy(ppr))
        if align is not None:
            p.alignment = align
        if spacing is not None:
            p.space_after = Pt(spacing)
        runs = [(para, {})] if isinstance(para, str) else para
        for text, opt in runs:
            r = p.add_run()
            if rpr is not None:
                r._r.insert(0, copy.deepcopy(rpr))
            r.text = text
            f = r.font
            if opt.get("size", size):
                f.size = Pt(opt.get("size", size))
            if opt.get("font", font):
                f.name = opt.get("font", font)
            col = opt.get("color", color)
            if col is not None:
                f.color.rgb = col
            b = opt.get("bold", bold)
            if b is not None:
                f.bold = b


def textbox(slide, x, y, w, h, paras, size=22, font=BODY, color=DARK, bold=False, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        runs = [(para, {})] if isinstance(para, str) else para
        for text, opt in runs:
            r = p.add_run()
            r.text = text
            r.font.size = Pt(opt.get("size", size))
            r.font.name = opt.get("font", font)
            r.font.bold = opt.get("bold", bold)
            r.font.color.rgb = opt.get("color", color)
    return tb


def style_chart(ch, legend=True):
    ch.font.name = BODY
    ch.font.size = Pt(16)
    ch.font.color.rgb = DARK
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(16)
    va = ch.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor.from_string("E6E2D6")
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(14)
    ca = ch.category_axis
    ca.format.line.color.rgb = DARK
    ca.tick_labels.font.size = Pt(16)


def match_width(slide, head_id, body_id):
    """Cho tiêu đề thẻ rộng bằng phần thân để tiêu đề tiếng Việt dài không xuống dòng đè lên nội dung."""
    h, b = shape(slide, head_id), shape(slide, body_id)
    h.left, h.width = b.left, b.width


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


# ----------------------------------------------------------------------------- nội dung
def build(template: Path, out: Path):
    prs = Presentation(str(template))
    S = list(prs.slides)
    team = duplicate_slide(prs, S[3])          # bản sao slide 4 (4 thẻ) cho slide Đội ngũ → chỉ số 15
    # thứ tự template: 1 bìa,4 vấn đề,2 vì sao,7 giải pháp,3 demo,5 bằng chứng,9 đo lường,8 thị trường,
    # 13 đối thủ,12 mô hình KD,10 GTM,11 tài chính,(bản sao 4) đội ngũ,6 gọi vốn,15 cảm ơn
    reorder(prs, [0, 3, 1, 6, 2, 4, 8, 7, 12, 11, 9, 10, 15, 5, 14])
    s = list(prs.slides)
    T = {}   # ghi chú diễn giả

    fv = R["forecast"]["visits"]
    bt = R["inventory"]["backtest"]
    mk = R["business"]["market"]
    ue = R["business"]["unit_economics"]
    val = R["business"]["value_to_clinic"]
    fin = R["business"]["financials"]
    ask = R["business"]["ask"]
    ab = R["business"]["ab_test"]
    eq = R["inventory"]["tradeoff"]["equal_service"]
    eq_lo, eq_hi = min(x["inv_reduction_pct"] for x in eq), max(x["inv_reduction_pct"] for x in eq)

    # 1. Bìa -------------------------------------------------------------------------------------
    sl = s[0]
    set_text(shape(sl, 53), ["Nhóm 4 · IT5305E · ĐHBK Hà Nội"], size=24)
    set_text(shape(sl, 54), [[("ScopericFlo", {"font": BRAND, "size": 66})],
                             [("Trợ lý AI nội soi & tủ thuốc thông minh cho phòng khám Tai Mũi Họng nhỏ",
                               {"font": BODY, "size": 24})]])
    for para in shape(sl, 54).text_frame.paragraphs:
        para.line_spacing = 1.05
    shape(sl, 54).text_frame.paragraphs[1].space_before = Pt(12)
    T[1] = ("Sơn", "Xin chào thầy cô và các bạn. Chúng em là nhóm 4 với dự án ScopericFlo – trợ lý AI nội soi và tủ thuốc "
                   "thông minh cho phòng khám Tai Mũi Họng nhỏ ở Hà Nội. Em là Sơn, trưởng nhóm; cùng trình bày hôm nay có "
                   "Linh, Dương và Đức Anh. Trong 10 phút, nhóm sẽ đi qua vấn đề, giải pháp, bằng chứng dữ liệu, mô hình kinh "
                   "doanh và đề nghị gọi vốn.\n→ Chuyển: Hãy bắt đầu từ một buổi tối ở phòng khám của bác sĩ Minh.")

    # 2. Vấn đề ----------------------------------------------------------------------------------
    sl = s[1]
    set_text(shape(sl, 54), ["Một buổi tối ở phòng khám TMH 2 ghế"], font=HEAD, size=48)
    cards = [(50, 46, "3–5 phút/ca nội soi", "Chọn ảnh rõ, gõ mô tả, in phiếu – trẻ cựa quậy làm ảnh mờ, phải chụp lại"),
             (51, 48, "Đứt gãy dữ liệu tái khám", "Phiếu giấy thất lạc, ảnh in mờ – khó so sánh trước và sau điều trị"),
             (52, 47, "Tủ thuốc bằng sổ, Excel", "Trừ kho thủ công: sai tồn, thuốc cận hạn phát hiện quá muộn"),
             (53, 49, "Cao điểm theo ô nhiễm", "PM2.5 tăng → bệnh nhân và nhu cầu thuốc tăng đột ngột, thiếu thuốc nhi")]
    for h, b, ht, bt_ in cards:
        match_width(sl, h, b)
        set_text(shape(sl, h), [ht], size=28)
        set_text(shape(sl, b), [bt_], size=21)
    T[2] = ("Sơn", "Bác sĩ Minh khám 30–45 lượt mỗi tối, khoảng 2/3 có nội soi. Sau mỗi ca, anh mất 3–5 phút chọn ảnh, gõ mô "
                   "tả và in phiếu. Bệnh nhân tái khám thường làm mất phiếu cũ nên khó so sánh. Tủ thuốc ghi bằng sổ, Excel nên "
                   "sai tồn kho, phát hiện thuốc cận hạn quá muộn, và đúng tuần ô nhiễm thì lại hết kháng sinh nhi. Đây là bốn nỗi "
                   "đau nhóm rút ra từ nghiên cứu thị trường; con số 3–5 phút sẽ được kiểm chứng bằng Test Card.\n"
                   "→ Chuyển: Vì sao giải quyết bài toán này ngay bây giờ?")

    # 3. Vì sao lúc này --------------------------------------------------------------------------
    sl = s[2]
    set_text(shape(sl, 35), ["Vì sao là lúc này?"], font=HEAD, size=48)
    set_text(shape(sl, 31), ["Bắt buộc kê đơn điện tử"], font=HEAD, size=28)
    set_text(shape(sl, 32), ["Thông tư 26/2025/TT-BYT: cơ sở khám chữa bệnh không phải bệnh viện phải kê đơn điện tử "
                             "trước 01/01/2026 – phòng khám nhỏ buộc phải chọn công cụ số."], size=22)
    set_text(shape(sl, 33), ["Ô nhiễm kéo dài, thị trường rõ ràng"], font=HEAD, size=28)
    set_text(shape(sl, 34), [f"PM2.5 Hà Nội 2022 gấp hơn 3,12 lần khuyến nghị WHO. Hà Nội và TP.HCM có {vn(mk['tam_clinics'])} "
                             "cơ sở TMH đang hoạt động."], size=22)
    T[3] = ("Sơn", "Có hai lý do để làm ngay. Thứ nhất, Thông tư 26 năm 2025 yêu cầu các cơ sở khám chữa bệnh không phải bệnh "
                   "viện kê đơn điện tử trước 1/1/2026 – phòng khám nhỏ buộc phải số hóa. Thứ hai, PM2.5 ở Hà Nội cao hơn 3 lần "
                   f"khuyến nghị WHO, khiến nhu cầu khám TMH biến động mạnh. Riêng Hà Nội và TP.HCM có {vn(mk['tam_clinics'])} "
                   "cơ sở TMH.\n→ Chuyển: Em xin mời Đức Anh giới thiệu giải pháp.")

    # 4. Giải pháp -------------------------------------------------------------------------------
    sl = s[3]
    cols = [(40, 39, "① Nội soi 1 chạm", "Lấy ảnh mọi hãng máy, lọc ảnh mờ, phiếu nháp để bác sĩ duyệt, so sánh tái khám"),
            (38, 37, "② Tủ thuốc FEFO", "Kê đơn trừ kho theo lô hết hạn trước, cảnh báo trùng hoạt chất, cận hạn"),
            (42, 41, "③ Dự báo 7 ngày", "Dự báo lượt khám, nhu cầu thuốc theo lịch và PM2.5; gợi ý lượng nhập")]
    for h, b, ht, bt_ in cols:
        set_text(shape(sl, h), [ht], size=26)
        set_text(shape(sl, b), [bt_], size=21)
    set_text(shape(sl, 43), [[("ScopericFlo", {"font": BRAND, "size": 56})],
                             [("3 phân hệ – bác sĩ luôn là người quyết định", {"font": HEAD, "size": 32})]])
    T[4] = ("Đức Anh", "ScopericFlo có ba phân hệ khép kín quanh một lượt khám. Một: nhận ảnh từ máy nội soi của bất kỳ hãng nào "
                       "qua thư mục theo dõi hoặc capture card, lọc ảnh mờ và gợi ý bản nháp mô tả theo thuật ngữ TMH; bác sĩ "
                       "bấm duyệt một lần. Hai: kê đơn trừ kho theo lô hết hạn trước, cảnh báo trùng hoạt chất và cận hạn. Ba: "
                       "dự báo lượt khám và nhu cầu thuốc 7 ngày tới. Nguyên tắc xuyên suốt: AI chỉ là bản nháp, bác sĩ là người "
                       "quyết định – vì vậy giai đoạn 1 không phải xin giấy phép trang thiết bị y tế.\n→ Chuyển: Xin mời xem demo.")

    # 5. Demo ------------------------------------------------------------------------------------
    sl = s[4]
    set_text(shape(sl, 37), ["Demo sản phẩm"], font=HEAD, size=54)
    set_text(shape(sl, 34), [f"Chạy trên {vn(R.get('audit', {}).get('entrep', {}).get('n_images', 566))} ảnh nội soi ENTRep thật · "
                             "dữ liệu vận hành mô phỏng"], size=24)
    remove(sl, 35, 36)
    sl.shapes.add_picture(str(ROOT / "report_vi" / "hinh" / "demo_tab1.png"), Inches(9.35), Inches(2.6), width=Inches(9.35))
    T[5] = ("Đức Anh", "[Chuyển sang web demo: run_demo.bat] Tab 1: chọn bệnh nhân BN-0009 – ảnh bị làm mờ giả lập được gắn "
                       "'đề nghị bỏ'; chọn ảnh rõ, tick hai cụm từ, bác sĩ duyệt. Kéo xuống: so sánh mũi trái tháng 7 và tháng "
                       "10/2024. Tab 2: thêm Augmentin vào đơn có Klamentin → cảnh báo trùng hoạt chất; xác nhận đơn → kho trừ "
                       "theo lô gần hạn nhất. Tab 3: cuối tuần dự báo đông hơn, bảng gợi ý nhập thuốc. Nếu mất mạng, dùng ảnh "
                       "trên slide.\n→ Chuyển: Những con số đằng sau demo này đến từ đâu?")

    # 6. Bằng chứng ------------------------------------------------------------------------------
    sl = s[5]
    set_text(shape(sl, 35), ["Bằng chứng từ dữ liệu"], font=HEAD, size=48)
    set_text(shape(sl, 32), ["Dự báo lượt khám 7 ngày"], size=26)
    set_text(shape(sl, 31), [f"Sai số {vn(fv['by_model'][fv['best_realistic_model']]['mae'], 1)} so với "
                             f"{vn(fv['by_model']['seasonal_naive']['mae'], 1)} lượt/ngày (−{vn(fv['best_vs_naive_mae_reduction_pct'], 1)}%), "
                             f"cách giới hạn lý thuyết {vn(fv['best_gap_to_floor_pct'], 1)}%"], size=20)
    set_text(shape(sl, 34), ["Tủ thuốc FEFO + dự báo"], size=26)
    pol = bt["policies"]
    so_m, so_f = (pol[x]["stockout_days"]["mean"] for x in ("manual", "fefo_forecast"))
    set_text(shape(sl, 33), [f"Tồn kho −{vn(bt['avg_inv_value_reduction_pct'], 1)}%, nhưng ngày thiếu thuốc {vn(so_m, 1)} → "
                             f"{vn(so_f, 1)}/năm, tổng chi phí không khác biệt. Cùng mức phục vụ: tồn kho "
                             f"−{vn(eq_lo, 1)}–{vn(eq_hi, 1)}%"], size=20)
    remove(sl, 6)
    cd = CategoryChartData()
    cd.categories = ["Lấy số tuần trước", "ScopericFlo", "Giới hạn lý thuyết"]
    cd.add_series("Sai số", (round(fv["by_model"]["seasonal_naive"]["mae"], 1),
                             round(fv["by_model"][fv["best_realistic_model"]]["mae"], 1),
                             round(fv["noise_floor_mae"], 1)))
    gf = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(11.3), Inches(4.75), Inches(8.0), Inches(6.0), cd)
    ch = gf.chart
    style_chart(ch, legend=False)
    ch.has_title = True
    ch.chart_title.text_frame.text = "Sai số dự báo (lượt khám/ngày) – MÔ PHỎNG"
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(16)
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    for pt, col in enumerate((LIGHT, BLUE_D, LIGHT)):
        f = ch.series[0].points[pt].format.fill
        f.solid(); f.fore_color.rgb = col
    pl = ch.plots[0]
    pl.gap_width = 60
    pl.has_data_labels = True
    pl.data_labels.number_format = '0.0'
    pl.data_labels.number_format_is_linked = False
    pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    pl.data_labels.font.size = Pt(14)
    T[6] = ("Đức Anh", f"Vì chưa có dữ liệu vận hành thật, nhóm mô phỏng một phòng khám 2 ghế trên 4 năm dữ liệu PM2.5 thật. "
                       f"Dự báo theo lịch giảm {vn(fv['best_vs_naive_mae_reduction_pct'], 1)}% sai số so với cách lấy số tuần trước "
                       f"và chỉ cách giới hạn lý thuyết {vn(fv['best_gap_to_floor_pct'], 1)}%. Phát hiện quan trọng: PM2.5 đã quan "
                       "sát gần như không giúp thêm, nên nhóm không hứa 'AI dự báo dịch'. Ở tủ thuốc, FEFO + dự báo giảm "
                       f"{vn(bt['avg_inv_value_reduction_pct'], 1)}% vốn nằm trong tủ. Mặt trái, nhóm nói thẳng: số ngày thiếu "
                       f"ít nhất một mã thuốc tăng từ {vn(so_m, 1)} lên {vn(so_f, 1)} ngày mỗi năm, nên tổng chi phí không khác biệt. "
                       f"So công bằng ở cùng mức phục vụ thì tồn kho thấp hơn {vn(eq_lo, 1)}–{vn(eq_hi, 1)}%. Tất cả là số mô phỏng, sẽ thay "
                       "bằng dữ liệu pilot.\n→ Chuyển: Dương sẽ trình bày cách nhóm đo lường và kiểm chứng.")

    # 7. Đo lường --------------------------------------------------------------------------------
    sl = s[6]
    set_text(shape(sl, 55), ["Đo lường: OMTM và kiểm chứng giả định"], font=HEAD, size=44)
    set_text(shape(sl, 52), ["OMTM"], size=26)
    set_text(shape(sl, 51), ["Số phiếu nội soi bác sĩ duyệt / tuần / phòng khám; kích hoạt = ≥10 phiếu trong 7 ngày đầu"], size=19)
    set_text(shape(sl, 50), ["A/B tin nhắc Zalo"], size=26)
    set_text(shape(sl, 49), [f"Ảnh trước–sau vs tin chữ: {vn(ab['baseline_activation'] * 100)}% → {vn(ab['target_activation'] * 100)}% "
                             f"tái khám đúng hẹn, {vn(ab['n_per_arm'])} bệnh nhân/nhóm"], size=19)
    set_text(shape(sl, 54), ["2 Test Card"], size=26)
    set_text(shape(sl, 53), ["Concierge: bấm giờ 100 ca, đạt nếu tiết kiệm ≥2 phút/ca. Wizard of Oz: gợi ý nhập thuốc 8 tuần"],
             size=19)
    T[7] = ("Dương", "OMTM của nhóm là số phiếu nội soi được bác sĩ duyệt mỗi tuần trên mỗi phòng khám – nó đo việc dùng thật, "
                     "dẫn tới thời gian tiết kiệm và giữ chân. Một phòng khám được coi là kích hoạt khi có ít nhất 10 phiếu duyệt "
                     "trong 7 ngày đầu. Vì có ít phòng khám, A/B test được làm ở cấp bệnh nhân: tin nhắc tái khám qua Zalo kèm "
                     f"ảnh trước–sau, cần {vn(ab['n_per_arm'])} bệnh nhân mỗi nhóm, khoảng 5–7 tuần với 2–3 phòng khám. Hai giả định "
                     "rủi ro nhất – thời gian tiết kiệm và thuốc hủy – được kiểm chứng bằng Test Card Concierge và Wizard of Oz "
                     "trước khi xây thêm tính năng.\n→ Chuyển: Linh sẽ nói về thị trường.")

    # 8. Thị trường ------------------------------------------------------------------------------
    sl = s[7]
    set_text(shape(sl, 40), [[("Thị trường: TAM · SAM · SOM", {"font": HEAD, "size": 44})],
                             [(f"TAM: {vn(mk['tam_clinics'])} cơ sở TMH ở Hà Nội và TP.HCM · {ty('business.market.tam_vnd_year')} tỷ đồng/năm",
                               {"font": BODY, "size": 22})]])
    match_width(sl, 39, 37); match_width(sl, 38, 36)
    set_text(shape(sl, 39), [f"SAM: {vn(mk['sam_clinics'])} phòng khám nhỏ"], size=26)
    set_text(shape(sl, 37), [f"Phòng khám 1–3 ghế × ARPA {k('business.market.arpa_vnd_month')}k/tháng = "
                             f"{ty('business.market.sam_vnd_year')} tỷ/năm; riêng Hà Nội {vn(mk['sam_hanoi_clinics'])} cơ sở"], size=20)
    set_text(shape(sl, 38), [f"SOM năm 3: {vn(mk['som_clinics'])} phòng khám"], size=26)
    set_text(shape(sl, 36), [f"{vn(mk['som_share_of_sam_pct'], 1)}% SAM, {ty('business.market.som_vnd_year')} tỷ/năm – Hà Nội chứng "
                             "minh, mở rộng TP.HCM từ năm 2"], size=20)
    T[8] = ("Linh", "Nhóm tính thị trường từ dưới lên. TAM là toàn bộ cơ sở TMH ở Hà Nội và TP.HCM nhân giá gói Nâng cao. SAM là "
                    f"các phòng khám nhỏ 1–3 ghế: {vn(mk['sam_clinics'])} cơ sở, khoảng {ty('business.market.sam_vnd_year')} tỷ đồng "
                    f"mỗi năm. Mục tiêu năm 3 là {vn(mk['som_clinics'])} phòng khám. Điều nhóm muốn nói thẳng: riêng Hà Nội chỉ "
                    f"khoảng {vn(mk['sam_hanoi_clinics'])} phòng khám nhỏ – quá nhỏ để nuôi một đội sản phẩm, nên Hà Nội là nơi "
                    "chứng minh, còn tăng trưởng đến từ TP.HCM và các chuyên khoa có nội soi khác.\n→ Chuyển: Ai đang giải bài "
                    "toán này?")

    # 9. Đối thủ ---------------------------------------------------------------------------------
    sl = s[8]
    set_text(shape(sl, 35), ["Đối thủ lớn nhất là thói quen"], font=HEAD, size=48)
    remove(sl, 31, 32, 33, 34)
    rows = [["Tiêu chí", "Phần mềm phòng khám*", "Phần mềm kèm máy", "Sổ / Excel / Zalo", "ScopericFlo"],
            ["Kết nối máy nội soi mọi hãng", "Hạn chế", "1 hãng", "Không", "Có"],
            ["Lọc ảnh mờ, phiếu nháp TMH", "Không", "Không", "Không", "Có"],
            ["Xuất kho FEFO, cảnh báo cận hạn", "Một phần", "Không", "Không", "Có"],
            ["Dự báo theo PM2.5, thời tiết", "Không", "Không", "Không", "Có"],
            ["Chi phí với phòng khám 1–3 ghế", "TB–cao", "Mua kèm máy", "Gần 0", "Thấp, theo tháng"]]
    gt = sl.shapes.add_table(len(rows), 5, Inches(2.4), Inches(3.35), Inches(12.6), Inches(5.6))
    tbl = gt.table
    widths = [4.0, 2.4, 2.1, 2.0, 2.1]
    for j, w in enumerate(widths):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, txt in enumerate(row):
            c = tbl.cell(i, j)
            c.text = txt
            c.fill.solid()
            c.fill.fore_color.rgb = BLUE_D if i == 0 else (LIGHT if j == 4 else RGBColor(0xFF, 0xFF, 0xFF))
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            r = p.runs[0]
            r.font.size = Pt(19)
            r.font.name = HEAD if (i == 0 or j == 4) else BODY
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else DARK
    textbox(sl, 2.4, 9.05, 12.6, 0.5, ["* FPT.eClinic, Nanosoft, Medisoft, VNPT Home&Clinic – đánh giá định tính, cần dùng thử để xác nhận"],
            size=15, color=DARK)
    T[9] = ("Linh", "Đối thủ lớn nhất không phải một công ty mà là thói quen: sổ sách, Excel và Zalo – gần như miễn phí. Phần mềm "
                    "phòng khám như FPT.eClinic, Nanosoft, VNPT Home&Clinic mạnh về quản lý tổng thể nhưng không chuyên nội soi TMH "
                    "và không dự báo tồn kho theo môi trường. Phần mềm kèm máy nội soi chỉ chụp, in và gắn với một hãng. "
                    "ScopericFlo là lớp chuyên biệt cho nội soi và tủ thuốc, chạy được độc lập hoặc bên cạnh phần mềm sẵn có. "
                    "Lợi thế phòng thủ: thư viện thuật ngữ TMH tiếng Việt, mô hình dự báo và quan hệ trực tiếp với bác sĩ.\n"
                    "→ Chuyển: Vậy nhóm kiếm tiền thế nào?")

    # 10. Mô hình kinh doanh ---------------------------------------------------------------------
    sl = s[9]
    set_text(shape(sl, 41), ["Mô hình kinh doanh SaaS"], font=HEAD, size=48)
    set_text(shape(sl, 36), [f"Cơ bản · {k('business.value_to_clinic.price_basic_vnd_month')}k/tháng"], size=26)
    set_text(shape(sl, 35), ["Nội soi: lấy ảnh mọi hãng, lọc ảnh mờ, phiếu nháp 1 chạm, so sánh tái khám"], size=20)
    set_text(shape(sl, 38), [f"Nâng cao · {k('business.value_to_clinic.price_advanced_vnd_month')}k/tháng"], size=26)
    set_text(shape(sl, 37), ["+ Tủ thuốc FEFO, dự báo 7 ngày, nhắc tái khám Zalo OA; phí cài đặt 2 triệu"], size=20)
    set_text(shape(sl, 39), [f"Giá trị cho phòng khám ≈ {tr('business.value_to_clinic.value_base_vnd_month', 1)} triệu/tháng"],
             size=28)
    set_text(shape(sl, 40), [f"Giá Nâng cao = {vn(val['price_share_of_value_pct'], 1)}% giá trị · LTV/CAC {vn(ue['ltv_cac'], 1)}× · "
                             f"hoàn vốn CAC {vn(ue['payback_months'], 1)} tháng · biên gộp {vn(ue['gross_margin_pct'], 1)}%"],
             size=20)
    T[10] = ("Linh", "ScopericFlo bán thuê bao tháng theo phòng khám: gói Cơ bản cho phân hệ nội soi, gói Nâng cao thêm tủ thuốc, dự "
                     "báo và nhắc tái khám. Nhóm định giá theo giá trị: thời gian bác sĩ tiết kiệm – khoảng 2,5 phút mỗi ca nội "
                     f"soi – cộng vốn tồn kho giải phóng tương đương khoảng {tr('business.value_to_clinic.value_base_vnd_month', 1)} "
                     f"triệu đồng mỗi tháng; giá gói Nâng cao chỉ bằng {vn(val['price_share_of_value_pct'], 1)}% giá trị đó. Unit "
                     f"economics: LTV/CAC {vn(ue['ltv_cac'], 1)} lần, hoàn vốn CAC {vn(ue['payback_months'], 1)} tháng – đây là giả "
                     "thuyết, sẽ đo trong pilot.\n→ Chuyển: Nhóm sẽ đưa sản phẩm ra thị trường theo từng bước.")

    # 11. Go-to-market ---------------------------------------------------------------------------
    sl = s[10]
    set_text(shape(sl, 33), ["Ra thị trường theo 4 bước"], font=HEAD, size=48)
    set_text(shape(sl, 32), ["Mỗi bước có tiêu chí nghiệm thu"], size=26)
    b = shape(sl, 31)
    b.top, b.height, b.left, b.width = Inches(6.0), Inches(3.9), Inches(5.6), Inches(9.0)
    clinics = fin["base"]["years"]
    set_text(b, [[("0  Khám phá (T1–2): ", {"bold": True}), ("phỏng vấn 10–15 bác sĩ, 2 Test Card", {})],
                 [("1  Pilot (T3–6): ", {"bold": True}), ("2–3 phòng khám miễn phí, A/B tin nhắc", {})],
                 [("2  Ra mắt Hà Nội (T7–12): ", {"bold": True}), (f"{clinics[0]['clinics_end']} phòng khám trả phí", {})],
                 [("3  Mở rộng (năm 2–3): ", {"bold": True}), (f"TP.HCM, {clinics[2]['clinics_end']} phòng khám", {})],
                 [("Kênh: ", {"bold": True}), ("bán trực tiếp · đại lý máy nội soi · giới thiệu", {})]],
             size=21, spacing=6, align=PP_ALIGN.LEFT)
    T[11] = ("Linh", "Nhóm triển khai theo giai đoạn, mỗi giai đoạn có tiêu chí nghiệm thu. Hai tháng đầu là khám phá: phỏng vấn "
                     "10–15 bác sĩ và chạy hai Test Card. Tháng 3–6 pilot miễn phí với 2–3 phòng khám, đạt khi ≥70% phòng khám "
                     f"kích hoạt. Nửa sau năm 1 ra mắt Hà Nội với mục tiêu {clinics[0]['clinics_end']} phòng khám trả phí, năm 2–3 mở "
                     "rộng TP.HCM. Kênh chính là bán trực tiếp vào buổi tối khi bác sĩ có mặt, hợp tác với đại lý máy nội soi và "
                     "giới thiệu giữa các bác sĩ.\n→ Chuyển: Xin mời Dương trình bày kế hoạch tài chính.")

    # 12. Tài chính ------------------------------------------------------------------------------
    sl = s[11]
    set_text(shape(sl, 33), ["Tài chính 3 năm"], font=HEAD, size=54)
    set_text(shape(sl, 30), [f"Hòa vốn dòng tiền tháng {fin['base']['breakeven_month']} (kịch bản cơ sở) · biên gộp "
                             f"{vn(fin['base']['years'][2]['gross_margin_pct'], 1)}% năm 3"], size=24)
    remove(sl, 31, 32)
    cd = CategoryChartData()
    cd.categories = ["Năm 1", "Năm 2", "Năm 3"]
    names = {"conservative": "Thận trọng", "base": "Cơ sở", "optimistic": "Lạc quan"}
    for key_, nm in names.items():
        cd.add_series(nm, [round(y["revenue"] / 1e6) for y in fin[key_]["years"]])
    gf = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(10.2), Inches(3.0), Inches(8.5), Inches(6.2), cd)
    ch = gf.chart
    style_chart(ch)
    ch.has_title = True
    ch.chart_title.text_frame.text = "Doanh thu (triệu đồng) – giả định"
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(16)
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    for ser, col in zip(ch.series, (LIGHT, BLUE_D, DARK)):
        ser.format.fill.solid(); ser.format.fill.fore_color.rgb = col
    pl = ch.plots[0]
    pl.gap_width = 70
    pl.has_data_labels = True
    pl.data_labels.number_format = '#,##0'
    pl.data_labels.number_format_is_linked = False
    pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    pl.data_labels.font.size = Pt(13)
    eb = [y["ebitda"] for y in fin["base"]["years"]]
    textbox(sl, 10.2, 9.25, 8.5, 0.5, [f"EBITDA cơ sở (triệu): {' / '.join(vn(x / 1e6) for x in eb)}"], size=16)
    T[12] = ("Dương", "Mô hình tài chính tính theo tháng với ba kịch bản. Kịch bản cơ sở: "
                      f"{' – '.join(str(y['clinics_end']) for y in fin['base']['years'])} phòng khám cuối năm 1, 2, 3; doanh thu năm 3 "
                      f"khoảng {vn(fin['base']['years'][2]['revenue'] / 1e6)} triệu đồng; biên gộp trên 80%. Nhóm nói thẳng: EBITDA "
                      f"âm cả ba năm ở kịch bản cơ sở, hòa vốn dòng tiền hằng tháng ở tháng {fin['base']['breakeven_month']}; năm 2 "
                      "lỗ nhiều nhất vì tuyển toàn thời gian và chi phí công bố trang thiết bị y tế. Kịch bản lạc quan có lãi năm 3. "
                      "Đây là lý do khoản vốn được giải ngân theo cột mốc.\n→ Chuyển: Ai sẽ làm những việc này?")

    # 13. Đội ngũ --------------------------------------------------------------------------------
    sl = s[12]
    set_text(shape(sl, 54), ["Đội ngũ chữ T + cố vấn bác sĩ TMH"], font=HEAD, size=46)
    people = [(50, 46, "Đào Mai Sơn", "CEO · Product & Data: pipeline dữ liệu, dự báo, tài chính"),
              (51, 48, "Nguyễn Thị Nhã Linh", "Thị trường & Vận hành: giá thuốc, nhà phân phối, Test Card"),
              (52, 47, "Nguyễn Minh Dương", "Sản phẩm & Trải nghiệm: web/app, Zalo OA, PLG"),
              (53, 49, "Nguyễn Đức Anh", "AI & Thị giác máy tính: lọc ảnh, nhận vùng, Grad-CAM")]
    for h, b_, n, r in people:
        match_width(sl, h, b_)
        set_text(shape(sl, h), [n], size=26)
        set_text(shape(sl, b_), [r], size=21)
    textbox(sl, 1.3, 3.35, 17.4, 0.6, ["Cố vấn chuyên môn: bác sĩ TMH (đang mời) – duyệt phác đồ, thư viện thuật ngữ, giữ nguyên tắc "
                                       "bác sĩ quyết định"], size=19, align=PP_ALIGN.CENTER)
    T[13] = ("Dương", "Đội ngũ gồm bốn người theo mô hình chữ T: Sơn phụ trách sản phẩm, dữ liệu và tài chính; Linh phụ trách thị "
                      "trường và vận hành; em phụ trách sản phẩm và trải nghiệm; Đức Anh phụ trách AI. Nhóm đang mời một bác sĩ "
                      "TMH làm cố vấn chuyên môn để duyệt phác đồ và thư viện thuật ngữ. Nhóm làm việc theo Team Agreement với "
                      "định nghĩa hoàn thành rõ ràng.\n→ Chuyển: Xin mời Sơn trình bày đề nghị gọi vốn.")

    # 14. The Ask --------------------------------------------------------------------------------
    sl = s[13]
    use = ask["use_of_funds"]
    set_text(shape(sl, 40), [[("Gọi vốn ", {"font": HEAD, "size": 48})],
                             [(f"{ty('business.ask.amount_vnd', 1)} tỷ đồng pre-seed", {"font": HEAD, "size": 48, "color": BLUE_D})]])
    set_text(shape(sl, 37), [f"{ask['runway_months']} tháng · giải ngân theo cột mốc"], size=26)
    set_text(shape(sl, 36), [f"{vn(use['product_ai'] * 100)}% sản phẩm & AI · {vn(use['pilot_sales'] * 100)}% pilot & bán hàng · "
                             f"{vn(use['compliance_regulatory'] * 100)}% tuân thủ, pháp lý · {vn(use['ops_support'] * 100)}% vận hành · "
                             f"{vn(use['buffer'] * 100)}% dự phòng"], size=20)
    set_text(shape(sl, 39), ["Nhà đầu tư nhận được sau 18 tháng"], size=26)
    set_text(shape(sl, 38), [f"Số liệu pilot thật thay mô phỏng · {clinics[0]['clinics_end']}–{clinics[1]['clinics_end']} phòng khám "
                             "trả phí · hồ sơ TTBYT giai đoạn 2"], size=20)
    T[14] = ("Sơn", f"Nhóm đề nghị {ty('business.ask.amount_vnd', 1)} tỷ đồng vốn pre-seed cho {ask['runway_months']} tháng – bằng thâm "
                    f"hụt tiền mặt lớn nhất của kịch bản cơ sở ({ty('business.ask.max_cash_deficit_base_vnd')} tỷ) cộng 20% dự phòng. "
                    f"Vốn dùng {vn(use['product_ai'] * 100)}% cho sản phẩm và AI, {vn(use['pilot_sales'] * 100)}% cho pilot và bán "
                    "hàng, phần còn lại cho tuân thủ, vận hành và dự phòng, giải ngân theo cột mốc pilot. Sau 18 tháng nhà đầu tư "
                    "có số liệu thật thay mô phỏng, những phòng khám trả phí đầu tiên và hồ sơ pháp lý cho giai đoạn 2.\n"
                    "→ Chuyển: Cảm ơn và mời câu hỏi.")

    # 15. Cảm ơn ---------------------------------------------------------------------------------
    sl = s[14]
    set_text(shape(sl, 53), [[("Cảm ơn thầy cô và các bạn!", {"font": HEAD, "size": 46})],
                             [("Hỏi & đáp · ", {"font": BODY, "size": 26}), ("ScopericFlo", {"font": BRAND, "size": 30})]])
    T[15] = ("Sơn (điều phối Q&A)", "Cảm ơn thầy cô và các bạn đã lắng nghe. Nhóm xin nhận câu hỏi. Phân công trả lời: pháp lý & "
                                    "tài chính – Sơn; thị trường, giá, đối thủ – Linh; sản phẩm, đo lường, dữ liệu bệnh nhân – Dương; "
                                    "AI, độ chính xác, kết nối máy – Đức Anh. Bộ 10 câu hỏi chuẩn bị sẵn ở QA_10_cau.md.")

    for i, slide in enumerate(prs.slides, 1):
        who, text = T[i]
        notes(slide, f"[{who}] {text}")
    prs.save(str(out))
    return T


QA = [
    ("Pháp lý y khoa", "Nếu bản nháp AI sai và bác sĩ duyệt nhầm thì ai chịu trách nhiệm?",
     "Bác sĩ là người duyệt và chịu trách nhiệm chuyên môn như với mọi công cụ hỗ trợ; AI chỉ đưa bản nháp, không đưa kết luận. "
     "Thiết kế giảm rủi ro: bắt buộc duyệt, chỉ số bảo vệ theo dõi tỷ lệ sửa (giảm bất thường = duyệt cho xong), hợp đồng ghi rõ "
     "phạm vi, mua bảo hiểm trách nhiệm. Giai đoạn 1 không đưa thông tin hỗ trợ chẩn đoán.", "Sơn"),
    ("Pháp lý y khoa", "Phần mềm của nhóm có phải trang thiết bị y tế không? Có cần giấy phép?",
     "Theo NĐ 98/2021 sửa đổi bởi NĐ 07/2023, phần mềm đáp ứng định nghĩa TTBYT thì quản lý như TTBYT. Giai đoạn 1 là phần mềm "
     "vận hành (lọc ảnh, nhận vùng, tủ thuốc, dự báo) nên nhóm đánh giá không cần giấy phép – sẽ xin ý kiến chuyên gia pháp lý. "
     "Grad-CAM và gợi ý tình trạng ở giai đoạn 2 sẽ phân loại rủi ro và công bố tiêu chuẩn nếu là loại A/B; đã dự trù 150 triệu năm 2.",
     "Sơn"),
    ("Bảo mật dữ liệu", "Ảnh nội soi là dữ liệu sức khỏe nhạy cảm. Nhóm tuân thủ Luật 91/2025 thế nào?",
     "Tách thông tin định danh khỏi ảnh: ảnh gắn mã giả danh, bảng tên–SĐT mã hóa và phòng khám giữ khóa; mô hình chỉ nhận ảnh đã "
     "xóa siêu dữ liệu. Đồng ý riêng cho lưu ảnh, gửi Zalo, dùng ảnh ẩn danh cải thiện mô hình; có thể rút lại, yêu cầu xóa. Đánh "
     "giá tác động trước khi xử lý theo NĐ 356/2025; nhật ký truy cập; không bán, không chia sẻ dữ liệu.", "Dương"),
    ("Bảo mật dữ liệu", "Gửi ảnh nội soi qua Zalo có an toàn không?",
     "Chỉ gửi khi bệnh nhân/phụ huynh đồng ý; gửi qua Zalo OA của chính phòng khám tới đúng tài khoản đã xác nhận; ảnh không kèm "
     "tên bệnh. A/B test có chỉ số bảo vệ về khiếu nại quyền riêng tư; bệnh nhân không đồng ý vẫn nhận tin nhắc dạng chữ.", "Dương"),
    ("Độ chính xác AI", "Độ chính xác mô hình AI là bao nhiêu? Sao còn ô 'chờ P3'?",
     "Kết quả thị giác máy tính đang chạy trên máy có mạng để tải trọng số; báo cáo tự điền khi xong. Điều nhóm nhấn mạnh là cách "
     "đo đúng: bộ ảnh tai 5 lớp có 3.014 ảnh nhưng chỉ khoảng 354 ảnh gốc, chia ngẫu nhiên sẽ thổi phồng độ chính xác; nhóm chia theo "
     "nhóm ảnh gốc và theo bệnh nhân. Giai đoạn 1 dùng AI cho việc ít rủi ro: lọc ảnh mờ, nhận vùng, gợi ý cụm từ.", "Đức Anh"),
    ("Độ chính xác AI", "Dữ liệu huấn luyện từ nước ngoài, một thiết bị – có dùng được ở Việt Nam?",
     "Đó là hạn chế đã ghi trong báo cáo. Giai đoạn 1 dựa trên ENTRep (bệnh viện Việt Nam, mô tả tiếng Việt). Bộ 5 lớp chỉ dùng cho "
     "giai đoạn 2 và phải kiểm định lại trên ảnh của phòng khám pilot, có bác sĩ gán nhãn, trước khi công bố TTBYT.", "Đức Anh"),
    ("Tích hợp máy nội soi", "Phòng khám dùng máy nội soi nhiều hãng khác nhau, kết nối thế nào?",
     "Ba cơ chế không phụ thuộc hãng: theo dõi thư mục phần mềm của máy lưu ảnh; capture card HDMI/AV chuẩn UVC bắt luồng video từ "
     "cổng màn hình (máy tính nhận như webcam); tải ảnh thủ công. Capture card giá thấp, nằm trong phí cài đặt 2 triệu.", "Đức Anh"),
    ("Thị trường", "Thị trường Hà Nội chỉ khoảng 192 phòng khám nhỏ – có đủ lớn để khởi nghiệp?",
     "Không đủ nếu chỉ ở Hà Nội – nhóm nói thẳng điều này. Hà Nội là nơi chứng minh; năm 2 mở TP.HCM (SAM 375 phòng khám nhỏ ở hai "
     "thành phố); kiến trúc không phụ thuộc chuyên khoa để mở sang nội soi tiêu hóa, sản, răng hàm mặt.", "Linh"),
    ("Kinh doanh", "Số liệu dự báo và tủ thuốc đều là mô phỏng – sao tin được?",
     "Môi trường là dữ liệu thật; vận hành là mô phỏng có hiệu chỉnh và được gắn nhãn rõ. Mô phỏng dùng để thiết kế thí nghiệm và "
     "biết giả định nào quan trọng nhất – nhờ đó nhóm phát hiện PM2.5 đã quan sát ít giá trị và thuốc hủy phụ thuộc cách mua. Hai "
     "Test Card sẽ đo đúng hai giả định đó trên dữ liệu thật trước khi chi tiền lớn.", "Linh"),
    ("Kinh doanh", "LTV/CAC 15,7 lần có quá lạc quan không? Nếu đối thủ lớn làm tương tự?",
     "Đúng là giả thuyết: churn 2%/tháng và CAC 3 triệu chưa đo. Nếu churn gấp đôi LTV/CAC vẫn >3; nếu CAC gấp ba vẫn hoàn vốn dưới "
     "1 năm. Với đối thủ lớn: nhóm tập trung ngách TMH, thư viện thuật ngữ tiếng Việt, mô hình dự báo và quan hệ bác sĩ; cũng có thể "
     "hợp tác tích hợp thay vì cạnh tranh.", "Sơn"),
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--template", default=str(ROOT.parent / "slide.pptx"))
    ap.add_argument("--out", default=str(ROOT / "slides" / "ScopericFlo_PitchDeck.pptx"))
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    T = build(Path(a.template), out)
    md = ["# Kịch bản thuyết trình – ScopericFlo (4 người, ~10 phút)", "",
          "| Người | Slide | Thời lượng gợi ý |", "|---|---|---|",
          "| Sơn | 1–3, 14–15 | 3 phút |", "| Đức Anh | 4–6 (gồm demo) | 3 phút |",
          "| Dương | 7, 12–13 | 2 phút |", "| Linh | 8–11 | 2,5 phút |", ""]
    for i, (who, text) in T.items():
        md += [f"## Slide {i} – {who}", "", text, ""]
    (out.parent / "speaker_notes.md").write_text("\n".join(md), encoding="utf-8")
    qa = ["# 10 câu hỏi Q&A dự kiến", ""]
    for i, (grp, q, ans, who) in enumerate(QA, 1):
        qa += [f"## {i}. [{grp}] {q}", f"**Trả lời ({who}):** {ans}", ""]
    (out.parent / "QA_10_cau.md").write_text("\n".join(qa), encoding="utf-8")
    print("Đã lưu", out, "+ speaker_notes.md + QA_10_cau.md")


if __name__ == "__main__":
    main()
