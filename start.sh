#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ ! -d "$PROJECT_DIR/.venv" ]; then
  echo "Creating Python virtual environment..."
  python3 -m venv "$PROJECT_DIR/.venv"
  "$PROJECT_DIR/.venv/bin/python" -m pip install -r "$PROJECT_DIR/requirements.txt"
fi

if [ ! -f "$PROJECT_DIR/.env" ] && [ -f "$PROJECT_DIR/.env.example" ]; then
  cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
  echo "Created .env from .env.example. Add OPENROUTER_API_KEY or GROQ_API_KEY in .env or Settings."
fi

echo "Starting Adaptive AI Tutor (Streamlit)..."
exec "$PROJECT_DIR/.venv/bin/python" -m streamlit run "$PROJECT_DIR/app.py" --server.address 127.0.0.1 --server.port 8501
