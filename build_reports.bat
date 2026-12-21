@echo off
REM Biên dịch cả 2 báo cáo (VI, EN) rồi đối chiếu số liệu -> outputs\consistency_report.md
cd /d %~dp0
call report_vi\build.bat
cd /d %~dp0
call report_en\build.bat
cd /d %~dp0
call .venv\Scripts\activate.bat
python scripts\check_consistency.py
