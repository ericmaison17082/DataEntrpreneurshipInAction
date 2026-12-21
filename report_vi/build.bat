@echo off
REM Biên dịch báo cáo tiếng Việt: cập nhật số liệu từ experiment_results.json rồi pdflatex + bibtex
cd /d %~dp0..
REM In tiếng Việt ra console không lỗi cp1252
set PYTHONIOENCODING=utf-8
call .venv\Scripts\activate.bat
python -m ent_copilot.business.financials
python scripts\make_numbers_tex.py
python scripts\make_bib.py
python scripts\make_assumptions_tex.py
cd report_vi
pdflatex -interaction=nonstopmode main
bibtex main
pdflatex -interaction=nonstopmode main
pdflatex -interaction=nonstopmode main
copy /Y main.pdf ScopericFlo_BaoCao_VI.pdf
