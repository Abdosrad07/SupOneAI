#!/bin/sh
# Entrypoint du conteneur backend SUP'ONE AI (Oracle Cloud / Docker).
set -e

cd /app/backend

echo "[entrypoint] Démarrage du backend SUP'ONE AI..."

# Attendre PostgreSQL si DATABASE_URL contient postgres
if echo "$DATABASE_URL" | grep -q "postgres"; then
  echo "[entrypoint] Attente de PostgreSQL..."
  python - <<'PY'
import os, sys, time
url = os.environ.get("DATABASE_URL", "")
try:
    import psycopg2
except ImportError:
    sys.exit(0)
for attempt in range(60):
    try:
        psycopg2.connect(url).close()
        print("[entrypoint] PostgreSQL prêt.")
        sys.exit(0)
    except Exception as exc:
        print(f"[entrypoint] Postgres ({attempt + 1}/60): {exc}")
        time.sleep(2)
print("[entrypoint] Timeout PostgreSQL.")
sys.exit(1)
PY
fi

# Migrations
echo "[entrypoint] Exécution des migrations..."
python manage.py migrate --noinput

# Static files
echo "[entrypoint] Collecte des fichiers statiques..."
python manage.py collectstatic --noinput 2>/dev/null || true

# Amorçage des FAQ : sans cela l'API répondrait `phase1: empty` sur une base
# neuve et l'APK n'aurait aucune réponse à proposer. Idempotent (SEED_FAQ=1).
if [ "$SEED_FAQ" = "1" ]; then
  COUNT=$(python manage.py shell -c "from faq.models import FAQ; print(FAQ.objects.count())" 2>/dev/null | tail -n 1)
  if [ "$COUNT" = "0" ]; then
    echo "[entrypoint] Base vide → import des FAQ et calcul des vecteurs TF-IDF..."
    python manage.py import_faq_json --skip-rag
  else
    echo "[entrypoint] Base déjà amorcée ($COUNT FAQ)."
  fi
fi

# Bootstrap optionnel (données de démonstration + Gen3)
if [ "$RUN_BOOTSTRAP" = "1" ]; then
  echo "[entrypoint] Bootstrap des données..."
  python manage.py setup_demo 2>/dev/null || true
fi

echo "[entrypoint] Démarrage de Gunicorn..."
exec "$@"
