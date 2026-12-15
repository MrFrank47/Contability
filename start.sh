#!/usr/bin/env bash
# Avvio rapido del progetto "Contabilità a Partita Doppia".
# Esegue backend (FastAPI/PostgreSQL) e frontend (React/Vite) in due terminali separati.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo "================================================"
echo "  Contabilità a Partita Doppia - Avvio rapido"
echo "================================================"

# -------------------- Backend --------------------
echo ""
echo "[1/2] Backend FastAPI"
cd "$BACKEND_DIR"

# Crea l'ambiente virtuale se non esiste
if [ ! -d ".venv" ]; then
  echo "  Creazione ambiente virtuale Python..."
  python3 -m venv .venv
fi

# Attiva l'ambiente virtuale
# shellcheck source=/dev/null
source .venv/bin/activate

# Installa le dipendenze
echo "  Installazione dipendenze Python (può richiedere alcuni minuti)..."
pip install --upgrade pip >/dev/null 2>&1
pip install -r pyproject.toml >/dev/null 2>&1 || {
  echo "  Attenzione: pyproject.toml non installabile direttamente, installo i pacchetti singolarmente..."
  pip install fastapi uvicorn sqlalchemy psycopg[binary,pool] alembic numpy python-dotenv pydantic >/dev/null 2>&1
}

# Avvia il backend in background
echo "  Avvio backend su http://localhost:8000 ..."
uvicorn app.main:app --reload --port 8000 > backend.log 2>&1 &
BACKEND_PID=$!
echo "  Backend avviato (PID $BACKEND_PID). Log: backend/backend.log"

# -------------------- Frontend --------------------
echo ""
echo "[2/2] Frontend React + Vite"
cd "$FRONTEND_DIR"

if [ ! -d "node_modules" ]; then
  echo "  Installazione dipendenze Node (npm install)..."
  npm install >/dev/null 2>&1 || echo "  Attenzione: npm install ha prodotto avvisi (vedi sopra)."
fi

echo "  Avvio frontend su http://localhost:5173 ..."
npm run dev > frontend.log 2>&1 &
FRONTEND_PID=$!
echo "  Frontend avviato (PID $FRONTEND_PID). Log: frontend/frontend.log"

echo ""
echo "================================================"
echo "  Apri il browser su http://localhost:5173"
echo "  Backend API: http://localhost:8000/docs"
echo "================================================"
echo ""
echo "Per arrestare entrambi i processi:"
echo "  kill $BACKEND_PID $FRONTEND_PID"
echo ""

# Attende che i processi terminino (eseguiti in foreground per semplicità)
wait $BACKEND_PID $FRONTEND_PID 2>/dev/null || true
