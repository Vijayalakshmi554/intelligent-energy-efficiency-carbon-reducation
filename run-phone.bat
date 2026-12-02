@echo off
cd /d "%~dp0"
if not exist .venv ( python -m venv .venv )
call .venv\Scripts\activate.bat
pip install -q -r requirements.txt
set IP=YOUR-COMPUTER-IP
for /f "usebackq" %%i in (`python -c "import socket;s=socket.socket(2,2);s.connect(('8.8.8.8',80));print(s.getsockname()[0])"`) do set IP=%%i
echo.
echo On this computer : http://127.0.0.1:8000/dashboard/
echo On your phone    : http://%IP%:8000/dashboard/   (phone must be on the same Wi-Fi)
echo.
start "" http://127.0.0.1:8000/dashboard/
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
