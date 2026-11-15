#!/bin/sh
# Prépare l'environnement backend pour la preview Freebuff / le déploiement.
# - crée le venv s'il est absent
# - installe le profil de dépendances web (Phase 1, léger : pas de torch/FAISS)
# - applique les migrations, collecte les fichiers statiques
# - importe les FAQ + vecteurs TF-IDF si la base est vide (idempotent)
set -e

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"

PY="$ROOT/.venv/bin/python"

if [ ! -x "$PY" ]; then
  echo "[setup] création du venv"
  python3 -m venv .venv
fi

echo "[setup] installation des dépendances backend (profil web)"
PIP_NO_CACHE_DIR=1 .venv/bin/pip install --quiet --upgrade pip
PIP_NO_CACHE_DIR=1 .venv/bin/pip install --quiet -r requirements.web.txt

# SECRET_KEY partagée avec serve_backend_preview.sh (dossier ignoré par git)
SECRET_FILE="$ROOT/.venv/.django_secret_key"
if [ ! -f "$SECRET_FILE" ]; then
  "$PY" -c "import pathlib,secrets; pathlib.Path('$SECRET_FILE').write_text(secrets.token_urlsafe(48))"
fi
SECRET_KEY="$(cat "$SECRET_FILE")"
export SECRET_KEY
export DJANGO_SETTINGS_MODULE=config.settings
# Les commandes de préparation n'ont pas besoin du durcissement production
export DEBUG="${SETUP_DEBUG:-True}"
export SECURE_SSL_REDIRECT=False

echo "[setup] migrations Django"
cd "$ROOT/backend"
"$PY" manage.py migrate --noinput
"$PY" manage.py collectstatic --noinput >/dev/null

FAQ_COUNT=$("$PY" manage.py shell -c "from faq.models import FAQ; print(FAQ.objects.filter(is_active=True).count())" 2>/dev/null | tail -n 1)
if [ "${FAQ_COUNT:-0}" = "0" ]; then
  echo "[setup] base vide → import des FAQ et calcul des vecteurs TF-IDF"
  "$PY" manage.py import_faq_json --skip-rag
else
  echo "[setup] base déjà amorcée ($FAQ_COUNT FAQ actives)"
fi

echo "[setup] terminé"
