#!/bin/sh
# Preview Freebuff : PWA (vite preview, port exposé) + backend Django (interne).
#
# Ordre volontaire : la PWA est lancée EN PREMIER pour que la détection de port
# de Freebuff cible le serveur front (0.0.0.0:$PORT). Le backend Django tourne
# ensuite sur 127.0.0.1:8001 — uniquement atteignable via le proxy /api de Vite.
set -e

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# Restaure le cache TF-IDF du workspace s'il existe
if [ -d .venv ]; then
  .venv/bin/python backend/scripts/restore_tfidf_cache.py || true
fi

# --- PWA (premier processus qui écoute) ---
cd frontend/app
if [ ! -d node_modules ]; then
  echo "[preview] node_modules absent — npm install"
  npm install --no-audit --no-fund
fi
if [ ! -d dist ]; then
  echo "[preview] dist absent — build de la PWA"
  npm run build
fi
echo "[preview] PWA sur 0.0.0.0:${PORT:-41542}"
npx vite preview --host 0.0.0.0 --port "${PORT:-41542}" --strictPort &
VITE_PID=$!

# --- Backend Django (interne, loopback:8001) ---
cd "$ROOT"
( cd backend && ../.venv/bin/python manage.py migrate --noinput >/dev/null 2>&1 ) || true
( cd backend && exec ../.venv/bin/python -m gunicorn config.wsgi:application \
    --bind 127.0.0.1:8001 --workers 2 --timeout 120 \
    --access-logfile - --error-logfile - ) &
BACKEND_PID=$!

cleanup() {
  kill "$VITE_PID" "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Attente de la santé du backend (max 120 s)
i=0
until .venv/bin/python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/api/health/', timeout=2)" 2>/dev/null; do
  if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
    echo "[preview] le backend a terminé son processus en erreur" >&2
    exit 1
  fi
  i=$((i + 1))
  if [ "$i" -ge 120 ]; then
    echo "[preview] backend non prêt après 120 s" >&2
    exit 1
  fi
  sleep 1
done
echo "[preview] backend prêt sur 127.0.0.1:8001"

# Premier plan : la PWA est le processus principal de la preview.
wait "$VITE_PID"
