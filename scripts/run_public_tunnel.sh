#!/bin/sh
# Backend SUP'ONE AI + tunnel public Cloudflare (gratuit, sans compte ni carte).
#
# Ouvre un accès HTTPS public vers le backend local, pour brancher l'APK
# Android dessus (Réglages → Serveur) sans hébergement payant.
#
# Limites : l'URL change à chaque lancement et meurt avec la machine.
# Ce n'est pas un service 24 h/24 — seulement un banc d'essai.
#
# Usage : sh scripts/run_public_tunnel.sh
# Arrêt  : kill "$(cat logs/tunnel.pid)"   (le backend reste supervisé)
set -u

ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"

mkdir -p logs bin
CF="$ROOT/bin/cloudflared"
PORT="${PORT:-3000}"

# .env doit autoriser le domaine du tunnel (fait dans la config par défaut).
if [ ! -f "$ROOT/.env" ]; then
  echo "ERREUR : .env absent à la racine (voir .env.example)." >&2
  exit 1
fi
if ! grep -q 'trycloudflare\.com' "$ROOT/.env"; then
  echo "ERREUR : ALLOWED_HOSTS doit contenir '.trycloudflare.com' dans .env" >&2
  exit 1
fi

if [ ! -x "$CF" ]; then
  echo "Téléchargement de cloudflared…"
  curl -fsSL -o "$CF" \
    https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 || {
    echo "ERREUR : téléchargement de cloudflared impossible." >&2
    exit 1
  }
  chmod +x "$CF"
fi

# ─── Backend (superviseur à redémarrage automatique) ─────────────────────────
# Un PID peut survivre dans le fichier sous forme de zombie : « kill -0 »
# réussit encore. On lit donc l'état réel du processus.
alive() {
  [ -f "$1" ] || return 1
  pid=$(cat "$1" 2>/dev/null) || return 1
  [ -n "$pid" ] || return 1
  stat=$(ps -o stat= -p "$pid" 2>/dev/null | tr -d ' ')
  case "$stat" in ''|Z*) return 1 ;; *) return 0 ;; esac
}

if alive logs/backend.pid; then
  echo "backend : déjà actif (pid $(cat logs/backend.pid), port $PORT)"
else
  setsid nohup sh scripts/run_backend_service.sh >/dev/null 2>&1 < /dev/null &
  echo "backend : démarrage du superviseur (journal logs/backend.log)"
fi

# ─── Tunnel public ──────────────────────────────────────────────────────────
if alive logs/tunnel.pid; then
  echo "tunnel  : déjà actif (pid $(cat logs/tunnel.pid))"
  echo "          URL : $(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' logs/tunnel.log | head -1)"
else
  setsid nohup "$CF" tunnel --no-autoupdate --protocol http2 \
    --url "http://127.0.0.1:$PORT" > logs/tunnel.log 2>&1 < /dev/null &
  echo $! > logs/tunnel.pid
  echo "tunnel  : ouverture (journal logs/tunnel.log)"
fi

URL=''
i=0
while [ "$i" -lt 20 ]; do
  sleep 3
  URL=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' logs/tunnel.log | head -1)
  [ -n "$URL" ] && break
  i=$((i + 1))
done

if [ -z "$URL" ]; then
  echo "ERREUR : pas d'URL de tunnel (voir logs/tunnel.log)." >&2
  exit 1
fi

echo
echo "URL publique : $URL"
echo

# Vérifie que le backend répond réellement derrière le tunnel.
i=0
while [ "$i" -lt 20 ]; do
  code=$(curl -s -o /dev/null -m 15 -w '%{http_code}' "$URL/api/health/" 2>/dev/null)
  if [ "$code" = "200" ]; then
    echo "health  : 200 OK — le backend répond via le tunnel"
    echo
    echo "Dans l'APK : Réglages → Serveur → $URL  (bouton « Tester »)"
    exit 0
  fi
  [ "$code" = "400" ] && echo "health  : 400 DisallowedHost — ajouter le domaine à ALLOWED_HOSTS"
  sleep 3
  i=$((i + 1))
done

echo "health  : pas de réponse 200 (dernier code : ${code:-aucun}) — voir logs/backend.log" >&2
exit 1
