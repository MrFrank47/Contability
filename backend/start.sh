#!/usr/bin/env bash
# Avvio solo del backend (FastAPI + PostgreSQL/SQLite)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR/backend"

if [ ! -d ".venv" ]; then
  echo "Creazione ambiente virtuale Python..."
  python3 -m venv .venv
fi
# shellcheck source=/dev/null
source .venv/bin/activate

echo "Installazione dipendenze Python..."
pip install --upgrade pip >/dev/null 2>&1
pip install -r pyproject.toml >/dev/null 2>&1 || {
  pip install fastapi uvicorn sqlalchemy psycopg[binary,pool] alembic numpy python-dotenv pydantic >/dev/null 2>&1
}

echo "Avvio backend su http://localhost:8000 ..."
uvicorn app.main:app --reload --port 8000
