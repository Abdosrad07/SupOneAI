#!/bin/sh
# Sert l'API Django (Phase 1) pour la preview Freebuff ou tout hébergement simple.
# - bind 0.0.0.0 sur $PORT (injecté par Freebuff)
# - DEBUG=False et SECURE_SSL_REDIRECT=False : le TLS est terminé par le proxy
# - SECRET_KEY généré une fois et conservé dans .venv/ (dossier ignoré par git)
set -e

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"

PY="$ROOT/.venv/bin/python"
if [ ! -x "$PY" ]; then
  echo "[serve] environnement absent — lancez d'abord: sh scripts/setup_backend_preview.sh" >&2
  exit 1
fi

PORT="${PORT:-8000}"
export DJANGO_SETTINGS_MODULE=config.settings
export DEBUG="${DEBUG:-False}"
export SECURE_SSL_REDIRECT="${SECURE_SSL_REDIRECT:-False}"
# Le proxy de preview ajoute déjà les en-têtes CORS : deux en-têtes ACAO
# identiques feraient échouer la vérification dans le WebView de l'APK.
export EDGE_CORS="${EDGE_CORS:-1}"

if [ -z "${SECRET_KEY:-}" ]; then
  SECRET_FILE="$ROOT/.venv/.django_secret_key"
  if [ ! -f "$SECRET_FILE" ]; then
    "$PY" -c "import pathlib,secrets; pathlib.Path('$SECRET_FILE').write_text(secrets.token_urlsafe(48))"
  fi
  SECRET_KEY="$(cat "$SECRET_FILE")"
  export SECRET_KEY
fi

cd "$ROOT/backend"
"$PY" manage.py migrate --noinput >/dev/null

exec "$PY" -m gunicorn config.wsgi:application \
  --bind "0.0.0.0:$PORT" \
  --workers "${WEB_CONCURRENCY:-2}" \
  --timeout "${GUNICORN_TIMEOUT:-120}" \
  --access-logfile - \
  --error-logfile -
