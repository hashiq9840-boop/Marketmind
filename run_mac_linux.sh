#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3.10 or newer is required. Install it, then run this script again."
  exit 1
fi

if [ ! -d .venv ]; then
  echo "[1/3] Creating virtual environment..."
  python3 -m venv .venv
else
  echo "[1/3] Virtual environment already exists."
fi

echo "[2/3] Installing/checking required packages..."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

echo "[3/3] Starting MarketMind..."
echo "Open http://127.0.0.1:5000 in your browser. Press Ctrl+C to stop."
.venv/bin/python app.py
