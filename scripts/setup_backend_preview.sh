#!/bin/sh
# Prépare l'environnement backend pour la preview Freebuff / le déploiement.
# - crée le venv s'il est absent
# - installe le profil de dépendances web (Phase 1, léger)
# - applique les migrations et collecte les fichiers statiques
set -e

cd "$(dirname "$0")/.."

PY=python3
if [ ! -d .venv ]; then
  echo "[setup] création du venv"
  "$PY" -m venv .venv
fi

echo "[setup] installation des dépendances backend (profil web)"
.venv/bin/pip install --quiet -r requirements.web.txt

echo "[setup] migrations Django"
cd backend
../.venv/bin/python manage.py migrate --noinput
../.venv/bin/python manage.py collectstatic --noinput

echo "[setup] terminé"
