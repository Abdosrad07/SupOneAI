# Backend à URL fixe — Oracle Cloud (séquence exacte)

Objectif : remplacer le tunnel `trycloudflare.com` (éphémère) par
`https://supone.<ip-avec-tirets>.sslip.io`, stable tant que l'IP réservée ne change pas.

Le stack est déjà dans le dépôt : `deploy/oracle/` (Docker Compose + nginx + Certbot +
PostgreSQL + script `deploy.sh`). Ce document ne fait que donner l'ordre exact des
commandes et les valeurs à mettre.

---

## A. Console Oracle (une seule fois, ~15 min)

| Champ | Valeur |
|-------|--------|
| Image | Ubuntu 24.04 (Always Free eligible) |
| Shape | `VM.Standard.A1.Flex` — 2 OCPU / 12 Go (le Micro 1 Go est trop petit) |
| Boot volume | 50 Go |
| SSH | clé publique uploadée |
| IP publique | **IP réservée** (Networking → Reserved public IP → assigner à l'instance) |

Puis Networking → VCN → Security List → **Add Ingress Rules** :
`0.0.0.0/0`, TCP, ports `22,80,443`.

> Si « Out of host capacity » : changer de région (Paris, Amsterdam, Francfort) ou réessayer plus tard.

Récupérer l'IP :

```bash
# sur ton poste
IP=129.154.12.34                       # ← IP réservée de l'instance
DOMAIN=supone.$(echo "$IP" | tr '.' '-').sslip.io
echo "$DOMAIN"                          # ex. supone.129-154-12-34.sslip.io
ssh -i ~/Downloads/ta-cle.pem ubuntu@"$IP"
```

---

## B. Sur la VM — séquence complète

À lancer dans cet ordre, en une seule session SSH. Les 3 premières lignes sont les
variables à adapter (IP, email).

```bash
# --- 0. Variables ------------------------------------------------------------
IP=129.154.12.34
DOMAIN=supone.$(echo "$IP" | tr '.' '-').sslip.io
EMAIL=ton.email@exemple.com
```

```bash
# --- 1. Système + Docker -----------------------------------------------------
sudo apt-get update && sudo apt-get upgrade -y
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"
sudo apt-get install -y docker-compose-plugin git ufw

# Déconnexion / reconnexion obligatoire pour le groupe docker :
exit
# puis : ssh -i ~/Downloads/ta-cle.pem ubuntu@"$IP"
```

```bash
# --- 2. Pare-feu local (les images Ubuntu Oracle filtrent 80/443 par défaut) --
sudo iptables -I INPUT 5 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 5 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo netfilter-persistent save
```

```bash
# --- 3. Code ----------------------------------------------------------------
cd /home/ubuntu
git clone https://github.com/Abdosrad07/SupOneAI.git
cd SupOneAI
git checkout main && git pull
```

```bash
# --- 4. .env (aucune valeur secrète ne doit être commitée) -------------------
cd /home/ubuntu/SupOneAI
SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(50))")
POSTGRES_PASSWORD=$(openssl rand -hex 24)

cat > .env <<EOF
SECRET_KEY=$SECRET_KEY
DEBUG=False

DOMAIN=$DOMAIN
ALLOWED_HOSTS=$IP,$DOMAIN,localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=https://$DOMAIN
CSRF_TRUSTED_ORIGINS=https://$DOMAIN

POSTGRES_PASSWORD=$POSTGRES_PASSWORD

GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.0-flash

PORT=8001
WEB_CONCURRENCY=2
GUNICORN_TIMEOUT=120

SEED_FAQ=1
RUN_BOOTSTRAP=0
SKIP_GEN3=0
HF_OFFLINE=1
LOG_LEVEL=INFO
EOF

chmod 600 .env
grep -c CHANGE_ME .env      # doit afficher 0, sinon deploy.sh s'arrête
```

```bash
# --- 5. Build + démarrage (compte 5 à 8 min : image + amorçage 11 800 FAQ) ---
bash deploy/oracle/deploy.sh
```

```bash
# --- 6. Certificat HTTPS (une seule fois) ------------------------------------
DOMAIN="$DOMAIN" EMAIL="$EMAIL" bash deploy/oracle/init-letsencrypt.sh
```

---

## C. Vérifications avant de toucher à l'APK

Depuis ton poste (ou la VM), les 4 contrôles doivent passer :

```bash
BASE=https://$DOMAIN

curl -fsS "$BASE/api/health/" | head -c 200; echo
# attendu : {"status":"ok","database":true,"faq_count":11800,...}

curl -fsS -X POST "$BASE/api/chatbot/ask/" \
  -H 'Content-Type: application/json' \
  -d '{"question":"inscription"}' | head -c 200; echo

curl -sS -X OPTIONS "$BASE/api/chatbot/ask/" \
  -H 'Origin: https://localhost' \
  -H 'Access-Control-Request-Method: POST' \
  -D - -o /dev/null | grep -ci '^access-control-allow-origin'
# attendu : 1 (un seul en-tête, sinon le WebView de l'APK refuse)

curl -fsS "$BASE/api/auth/me/" -o /dev/null -w '%{http_code}\n'
# attendu : 401 (endpoint protégé, joignable)
```

Puis, dans l'app, créer un compte de test, modifier le profil, se déconnecter,
se reconnecter : le profil doit revenir modifié (validation du `PATCH /api/auth/me/`).

---

## D. APK définitif (URL figée)

La clé release vit **hors du dépôt**, dans `~/.android-keys/` :

```
~/.android-keys/supone-release.jks        # RSA 4096, valide jusqu'en 2056
~/.android-keys/keystore.properties       # storeFile / storePassword / keyAlias / keyPassword
```

`app/build.gradle` lit ce fichier automatiquement (ou `SUPONE_KEYSTORE_PROPERTIES` /
`SUPONE_RELEASE_*`). Un `assembleRelease` sans clé échoue avec un message explicite
au lieu de produire un APK non signé.

```bash
# sur ton poste, à la racine du dépôt
cd frontend/app
VITE_API_URL=https://$DOMAIN npm run build
npx cap sync android

# version : 1.4.0 a déjà servi pour un build de test sur tunnel.
# Pour la release à URL fixe, monter en 1.4.1 / versionCode 8 :
sed -i 's/versionCode 7/versionCode 8/; s/versionName "1.4.0"/versionName "1.4.1"/' \
  android/app/build.gradle

cd android && ./gradlew assembleRelease
cp app/build/outputs/apk/release/app-release.apk ~/supone-ai-1.4.1.apk
```

Vérifier avant diffusion :

```bash
$ANDROID_HOME/build-tools/35.0.0/aapt dump badging ~/supone-ai-1.4.1.apk | head -1
$ANDROID_HOME/build-tools/35.0.0/apksigner verify --print-certs ~/supone-ai-1.4.1.apk \
  | grep SHA-256
# empreinte attendue : f67aeab834236a0e1f2ee3d84ec4aa95d36ab8bd7ce0fe4497420281c339a52c
```

> **Sauvegarde de la clé** : sans `supone-release.jks` + son mot de passe, plus aucune
> mise à jour ne pourra être installée par-dessus (Android exige la même signature).
> Copie `~/.android-keys/` dans un gestionnaire de mots de passe ou sur un support chiffré,
> jamais dans le dépôt.

---

## E. Exploitation courante

```bash
# sauvegarde quotidienne à 2 h
( crontab -l 2>/dev/null; echo '0 2 * * * cd /home/ubuntu/SupOneAI && bash deploy/oracle/backup.sh >> /home/ubuntu/backup.log 2>&1' ) | crontab -

# état / logs / redémarrage
cd /home/ubuntu/SupOneAI
docker compose --env-file .env -f deploy/oracle/docker-compose.yml ps
docker compose --env-file .env -f deploy/oracle/docker-compose.yml logs -f api
docker compose --env-file .env -f deploy/oracle/docker-compose.yml restart api

# mise à jour du code
git pull origin main
docker compose --env-file .env -f deploy/oracle/docker-compose.yml up -d --build

# renouvellement du certificat : automatique (service certbot, toutes les 12 h)
```

Le redémarrage après reboot est déjà géré (`restart: unless-stopped`) : l'URL survit
aux reboots et aux redéploiements. Elle ne change que si l'IP publique change — d'où
l'IP **réservée**.

---

## F. Dépannage express

| Symptôme | Cause / correctif |
|----------|-------------------|
| `curl` HTTPS timeout, HTTP timeout aussi | ingress Oracle non ouvert, ou `iptables` (étape B.2) |
| `DisallowedHost` | `ALLOWED_HOSTS` sans le domaine → corriger `.env`, `docker compose … up -d` |
| Boucle 301 | `SECURE_SSL_REDIRECT=True` alors que le certificat n'existe pas encore → faire B.6 d'abord |
| `contains multiple values` sur `Access-Control-Allow-Origin` | retirer tout `add_header Access-Control-Allow-Origin` de `deploy/oracle/nginx.conf` |
| `faq_count: 0` | base neuve : `SEED_FAQ=1` puis `docker compose … restart api` |
| `faiss_loaded:false` | artefacts Gen3 absents (voir `docs/ORACLE_DEPLOYMENT.md` §6) — Phase 1/TF-IDF fonctionne quand même |
| APK « Connexion impossible » au 1er lancement | l'index TF-IDF met ~15 s à se charger après un redémarrage : attendre ou « Réessayer » |
