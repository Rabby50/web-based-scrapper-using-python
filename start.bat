@echo off
cd /d %~dp0
if not exist .venv (
  echo First time setup...
  python -m venv .venv
  call .venv\Scripts\activate
  pip install -r requirements.txt
  playwright install chromium
) else (
  call .venv\Scripts\activate
)
python run.py
pause
