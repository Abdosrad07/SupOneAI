#!/bin/sh
# Service backend SUP'ONE AI : superviseur à redémarrage automatique.
#
# - charge les variables d'environnement de .env (racine, ignoré par git)
# - boucle : lance backend/scripts/start_production.py (migrations + collectstatic
#   + Gunicorn sur 0.0.0.0:$PORT) ; si le processus meurt, il est relancé après
#   un court délai
# - journalise dans logs/backend.log avec rotation simple à 10 Mo
#
# Usage :
#   setsid nohup sh scripts/run_backend_service.sh >/dev/null 2>&1 &
# Arrêt : kill "$(cat logs/backend.pid)"
set -u

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"

if [ -f "$ROOT/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$ROOT/.env"
  set +a
fi

PY="$ROOT/.venv/bin/python"
LOG_DIR="$ROOT/logs"
LOG="$LOG_DIR/backend.log"
mkdir -p "$LOG_DIR"

echo $$ > "$LOG_DIR/backend.pid"

log() {
  printf '[%s] [supervisor] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >> "$LOG"
}

log "démarrage du superviseur (pid $$, port ${PORT:-8000})"

while :; do
  if [ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -gt 10485760 ]; then
    mv "$LOG" "$LOG.1"
  fi
  log "lancement de start_production.py"
  "$PY" backend/scripts/start_production.py >> "$LOG" 2>&1
  status=$?
  log "processus terminé (code $status) — redémarrage dans 5 s"
  sleep 5
done
