#!/usr/bin/env bash
# Runs the project so your phone (same Wi-Fi) can open it too.
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt
IP=$(python - <<'PY'
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try:
    s.connect(("8.8.8.8", 80)); print(s.getsockname()[0])
except Exception:
    print("YOUR-COMPUTER-IP")
PY
)
echo ""
echo "On this computer : http://127.0.0.1:8000/dashboard/"
echo "On your phone    : http://$IP:8000/dashboard/   (phone must be on the same Wi-Fi)"
echo ""
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
