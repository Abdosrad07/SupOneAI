#!/bin/sh
# Prépare l'environnement pour la preview Freebuff : backend + PWA.
# - crée le venv s'il est absent
# - installe le profil de dépendances web (Phase 1, léger)
# - applique les migrations et collecte les fichiers statiques
# - installe les dépendances frontend et build la PWA (dist/)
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
cd ..

echo "[setup] dépendances frontend (PWA)"
cd frontend/app
if [ -d node_modules ]; then
  npm install --no-audit --no-fund --silent
else
  npm install --no-audit --no-fund
fi

echo "[setup] build de la PWA (frontend/app/dist)"
npm run build

echo "[setup] terminé"
