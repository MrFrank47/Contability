#!/usr/bin/env bash
# Avvio solo del frontend (React + Vite)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR/frontend"

if [ ! -d "node_modules" ]; then
  echo "Installazione dipendenze Node (npm install)..."
  npm install
fi

echo "Avvio frontend su http://localhost:5173 ..."
npm run dev
