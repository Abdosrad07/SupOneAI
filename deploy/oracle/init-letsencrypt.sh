#!/usr/bin/env bash
# ============================================================================
# init-letsencrypt.sh — premier certificat Let's Encrypt (Oracle Cloud)
# ============================================================================
# Prérequis :
#   - DNS du domaine déjà pointé vers l'IP publique de la VM (port 80 ouvert)
#   - .env renseigné (SECRET_KEY, POSTGRES_PASSWORD, ALLOWED_HOSTS, DOMAIN)
#
# Usage :
#   DOMAIN=supone.129-154-12-34.sslip.io EMAIL=vous@exemple.com \
#     bash deploy/oracle/init-letsencrypt.sh
#
# Le certificat est déposé dans le volume nginx_certs, puis nginx est rechargé.
# Le service certbot renouvelle ensuite automatiquement toutes les 12 h.
# ============================================================================
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
cd "$ROOT"

DOMAIN=${DOMAIN:-}
EMAIL=${EMAIL:-}

if [ -z "$DOMAIN" ] || [ -z "$EMAIL" ]; then
  echo "Usage: DOMAIN=<domaine> EMAIL=<email> bash deploy/oracle/init-letsencrypt.sh" >&2
  exit 1
fi

COMPOSE="docker compose --env-file .env -f deploy/oracle/docker-compose.yml"

echo "[1/5] Certificat provisoire auto-signé pour $DOMAIN (permet à nginx de démarrer)"
$COMPOSE run --rm --entrypoint sh certbot -c "
  mkdir -p /etc/letsencrypt/live/$DOMAIN &&
  openssl req -x509 -nodes -newkey rsa:2048 -days 1 \
    -keyout /etc/letsencrypt/live/$DOMAIN/privkey.pem \
    -out /etc/letsencrypt/live/$DOMAIN/fullchain.pem \
    -subj '/CN=$DOMAIN' >/dev/null 2>&1"

echo "[2/5] Démarrage de nginx (HTTP + HTTPS provisoire)"
$COMPOSE up -d nginx
sleep 5

echo "[3/5] Suppression du certificat provisoire"
$COMPOSE run --rm --entrypoint sh certbot -c \
  "rm -rf /etc/letsencrypt/live/$DOMAIN /etc/letsencrypt/archive/$DOMAIN /etc/letsencrypt/renewal/$DOMAIN.conf"

echo "[4/5] Demande du certificat Let's Encrypt (webroot)"
$COMPOSE run --rm --entrypoint certbot certbot certonly \
  --webroot -w /var/www/certbot \
  -d "$DOMAIN" \
  --email "$EMAIL" --agree-tos --no-eff-email --non-interactive

echo "[5/5] Rechargement de nginx avec le certificat définitif"
$COMPOSE exec nginx nginx -s reload

echo ""
echo "OK — vérifier : curl -fsS https://$DOMAIN/api/health/"
