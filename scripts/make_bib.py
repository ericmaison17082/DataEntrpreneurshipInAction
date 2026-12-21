"""Sinh shared/references.bib từ data/public/sources.csv (mã nguồn S01, S02,... dùng làm khóa \\cite).
Chạy: python scripts/make_bib.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXTRA = r"""
@book{ries2011lean, author={Eric Ries}, title={The Lean Startup}, publisher={Crown Business}, year={2011}}
@book{maurya2012running, author={Ash Maurya}, title={Running Lean: Iterate from Plan A to a Plan That Works}, publisher={O'Reilly}, year={2012}}
@book{croll2013lean, author={Alistair Croll and Benjamin Yoskovitz}, title={Lean Analytics}, publisher={O'Reilly}, year={2013}}
@book{blank2013startup, author={Steve Blank and Bob Dorf}, title={The Startup Owner's Manual}, publisher={K\&S Ranch}, year={2012}}
@misc{loukides2018ethics, author={Mike Loukides and Hilary Mason and DJ Patil}, title={Ethics and Data Science}, publisher={O'Reilly}, year={2018}}
@inproceedings{selvaraju2017gradcam, author={Ramprasaath R. Selvaraju and others}, title={Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization}, booktitle={ICCV}, year={2017}}
@misc{it5305e, author={Vũ Văn Thiệu and Nguyễn Bình Minh}, title={{Bài giảng IT5305E – Data Entrepreneurship in Action}}, howpublished={Trường CNTT\&TT, ĐHBK Hà Nội}, year={2026}}
"""


def esc(s: str) -> str:
    return s.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_").replace("#", r"\#")


def main() -> None:
    out = []
    for r in csv.DictReader(open(ROOT / "data" / "public" / "sources.csv", encoding="utf-8")):
        out.append("@online{%s,\n  title={{%s}},\n  url={%s},\n  urldate={%s},\n  year={%s},\n  note={%s}\n}\n" % (
            r["source_id"], esc(r["title"]), r["url"], r["accessed"], r["accessed"][:4], esc(r["status"])))
    (ROOT / "shared").mkdir(exist_ok=True)
    (ROOT / "shared" / "references.bib").write_text("\n".join(out) + EXTRA, encoding="utf-8")
    print(len(out), "nguồn →", ROOT / "shared" / "references.bib")


if __name__ == "__main__":
    main()
