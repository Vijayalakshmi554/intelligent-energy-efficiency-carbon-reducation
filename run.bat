@echo off
cd /d "%~dp0"
if not exist .venv ( python -m venv .venv )
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt
start "" http://127.0.0.1:8000/dashboard/
python -m uvicorn src.main:app --port 8000
