@echo off
REM Chay web demo ScopericFlo (Phase 5). Mo bang VS Code terminal hoac double-click.
cd /d %~dp0
call .venv\Scripts\activate.bat
streamlit run app\streamlit_app.py
