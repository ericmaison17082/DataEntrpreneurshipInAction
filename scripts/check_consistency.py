"""Đối chiếu số liệu giữa báo cáo VI và EN và với experiment_results.json (Phase 7).

Chạy:  python scripts/check_consistency.py          (sau khi đã biên dịch report_vi và report_en)
Đầu ra: outputs/consistency_report.md; mã thoát 1 nếu có lỗi bắt buộc.

Kiểm tra:
  1. numbers_vi.tex / numbers_en.tex đúng bằng bản sinh lại từ JSON (không cũ, không sửa tay).
  2. Mỗi macro có cùng giá trị ở hai bản (sau khi chuẩn hóa dấu phân cách).
  3. Hai báo cáo dùng đúng cùng một tập macro số liệu.
  4. Không còn macro “[thiếu]”; đếm ô “[chờ P3]”.
  5. Số trang phần thân mỗi bản trong khoảng 25–35; log LaTeX không có lỗi, đếm overfull box.
  6. So sánh các con số xuất hiện trong văn bản PDF của hai bản (tham khảo, không bắt buộc).
"""
from __future__ import annotations

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = {"vi": ROOT / "report_vi", "en": ROOT / "report_en"}
MACRO_DEF = re.compile(r"\\newcommand\{\\N(\w+)\}\{(.*)\}")
MACRO_USE = re.compile(r"\\N([A-Z]\w*)")


def parse_numbers(path: Path) -> dict[str, str]:
    return {m.group(1): m.group(2) for m in map(MACRO_DEF.match, path.read_text(encoding="utf-8").splitlines()) if m}


def norm(val: str, lang: str) -> str:
    v = val.replace("$-$", "-")
    if v.startswith("\\textbf"):
        return v
    if lang == "vi":
        v = v.replace(".", "").replace(",", ".")
    else:
        v = v.replace(",", "")
    try:
        return f"{float(v):.6g}"
    except ValueError:
        return v


def used_macros(folder: Path) -> set[str]:
    out = set()
    for f in [folder / "main.tex", *sorted((folder / "chuong").glob("*.tex"))]:
        out |= set(MACRO_USE.findall(f.read_text(encoding="utf-8")))
    return out


def pdf_pages(folder: Path) -> list[str]:
    pdf = folder / "main.pdf"
    txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
    return txt.split("\f")


def body_range(pages: list[str], lang: str) -> tuple[int, int]:
    first = "CHƯƠNG 1. TỔNG QUAN DỰ ÁN" if lang == "vi" else "CHAPTER 1. PROJECT OVERVIEW"
    refs = "TÀI LIỆU THAM KHẢO" if lang == "vi" else "REFERENCES"
    start = next(i for i, p in enumerate(pages) if first in p and "...." not in p)
    end = next(i for i, p in enumerate(pages) if i > start and refs in p and "[1]" in p)
    return start, end


NUM = re.compile(r"(?<![\w.,])(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)(?![\w])")


def numbers_in(text: str, lang: str) -> Counter:
    c = Counter()
    for tok in NUM.findall(text):
        t = tok
        if lang == "vi":
            if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", t):
                t = t.replace(".", "").replace(",", ".")
            else:
                t = t.replace(",", ".")
        else:
            t = t.replace(",", "")
        try:
            f = float(t)
        except ValueError:
            continue
        if f >= 10 or "." in t:     # bỏ số 1 chữ số (thứ tự, số mục)
            c[f"{f:g}"] += 1
    return c


def main() -> int:
    errors, notes = [], []
    # 1. sinh lại macro và so với tệp hiện có
    before = {lang: (ROOT / "shared" / f"numbers_{lang}.tex").read_text(encoding="utf-8") for lang in REPORTS}
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_numbers_tex.py")], check=True, capture_output=True)
    for lang in REPORTS:
        if (ROOT / "shared" / f"numbers_{lang}.tex").read_text(encoding="utf-8") != before[lang]:
            errors.append(f"shared/numbers_{lang}.tex đã cũ so với experiment_results.json (vừa sinh lại – cần biên dịch lại PDF)")
    nv, ne = parse_numbers(ROOT / "shared" / "numbers_vi.tex"), parse_numbers(ROOT / "shared" / "numbers_en.tex")
    # 2. cùng giá trị
    diff = [k for k in nv if norm(nv[k], "vi") != norm(ne.get(k, ""), "en")]
    if diff:
        errors.append(f"{len(diff)} macro khác giá trị giữa VI và EN: {diff[:10]}")
    # 3. cùng tập macro
    uv, ue = used_macros(REPORTS["vi"]), used_macros(REPORTS["en"])
    if uv - ue:
        errors.append(f"Macro chỉ có trong bản VI: {sorted(uv - ue)}")
    if ue - uv:
        errors.append(f"Macro chỉ có trong bản EN: {sorted(ue - uv)}")
    undefined = (uv | ue) - set(nv)
    if undefined:
        errors.append(f"Macro dùng nhưng không được định nghĩa: {sorted(undefined)}")
    # 4. ô thiếu / chờ P3
    missing = [k for k, v in nv.items() if "thiếu" in v]
    if missing:
        errors.append(f"Macro thiếu số liệu: {missing}")
    pending = sorted(k for k in uv if "chờ P3" in nv.get(k, ""))
    # 5. số trang, log
    rows = []
    texts = {}
    for lang, folder in REPORTS.items():
        pages = pdf_pages(folder)
        s, e = body_range(pages, lang)
        n_body = e - s
        log = (folder / "main.log").read_text(encoding="latin-1")
        n_err = len(re.findall(r"^! ", log, re.M))
        n_over = len(re.findall(r"Overfull \\hbox", log))
        big_over = [float(x) for x in re.findall(r"Overfull \\hbox \(([\d.]+)pt", log) if float(x) > 10]
        rows.append((lang, len(pages) - 1, n_body, n_err, n_over))
        if not 25 <= n_body <= 35:
            errors.append(f"Bản {lang}: phần thân {n_body} trang, ngoài khoảng 25–35")
        if n_err:
            errors.append(f"Bản {lang}: log có {n_err} lỗi LaTeX")
        if big_over:
            errors.append(f"Bản {lang}: {len(big_over)} dòng tràn lề > 10pt")
        texts[lang] = "\n".join(pages[s:e])
    # 6. so sánh con số trong PDF (tham khảo)
    cv, ce = numbers_in(texts["vi"], "vi"), numbers_in(texts["en"], "en")
    only_vi, only_en = cv - ce, ce - cv
    shared = sum((cv & ce).values())
    total = max(sum(cv.values()), sum(ce.values()))
    notes.append(f"Con số trong phần thân: VI {sum(cv.values())}, EN {sum(ce.values())}; trùng khớp {shared} "
                 f"({shared / total * 100:.1f}%).")

    lines = ["# Báo cáo đối chiếu số liệu VI ↔ EN", "",
             f"**Kết quả: {'ĐẠT' if not errors else 'CHƯA ĐẠT'}**", "",
             "| Bản | Tổng trang | Trang phần thân | Lỗi LaTeX | Overfull box |", "|---|---|---|---|---|"]
    lines += [f"| {l} | {t} | {b} | {e} | {o} |" for l, t, b, e, o in rows]
    lines += ["", f"- Macro số liệu định nghĩa: {len(nv)}; dùng trong báo cáo: VI {len(uv)}, EN {len(ue)}.",
              f"- Giá trị macro VI = EN: {len(nv) - len(diff)}/{len(nv)}.",
              f"- Ô chờ kết quả Phase 3 (CV): {len(pending)} – {', '.join(pending) if pending else 'không'}.",
              *[f"- {n}" for n in notes]]
    if only_vi or only_en:
        lines += ["", "## Con số chỉ xuất hiện ở một bản (tham khảo – thường do cách viết ngày, khoảng giá trị)",
                  f"- Chỉ VI: {dict(sorted(only_vi.items())[:40])}", f"- Chỉ EN: {dict(sorted(only_en.items())[:40])}"]
    if errors:
        lines += ["", "## Lỗi cần sửa", *[f"- {e}" for e in errors]]
    out = ROOT / "outputs" / "consistency_report.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
