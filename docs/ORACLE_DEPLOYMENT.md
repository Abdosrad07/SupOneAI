# 🆓 Guide de déploiement — Oracle Cloud Free Tier (GRATUIT à vie)

Ce guide te permet de déployer **SUP'ONE AI** sur Oracle Cloud Free Tier pour **$0/mois, pour toujours**.

---

## Table des matières

1. [Ce que tu obtiens](#1-ce-que-tu-obtiens)
2. [Créer le compte Oracle Cloud](#2-créer-le-compte-oracle-cloud)
3. [Créer l'instance VM](#3-créer-linstance-vm)
4. [Configurer le firewall](#4-configurer-le-firewall)
5. [Se connecter au serveur](#5-se-connecter-au-serveur)
6. [Déployer avec Docker (recommandé)](#6-déployer-avec-docker)
7. [Déployer sans Docker](#7-déployer-sans-docker)
8. [Configurer un nom de domaine](#8-configurer-un-nom-de-domaine)
9. [Activer HTTPS](#9-activer-https)
10. [Mettre à jour l'APK](#10-mettre-à-jour-lapk)
11. [Sauvegardes automatiques](#11-sauvegardes-automatiques)
12. [Monitoring et maintenance](#12-monitoring-et-maintenance)
13. [Dépannage](#13-dépannage)

---

## 1. Ce que tu obtiens

| Ressource | Quantité | Prix |
|-----------|----------|------|
| CPU ARM (Ampere A1) | 2 OCPU | $0 |
| RAM | 12 GB | $0 |
| Stockage | 200 GB | $0 |
| Bandwidth sortante | 10 TB/mois | $0 |
| IPv4 publique | 1 | $0 |
| PostgreSQL managed | Inclus | $0 |

**Coût total : $0/mois, pour toujours.**

> 💳 **Carte bancaire** : Oracle demande une carte (ou un moyen de paiement vérifié) à
> l'inscription, pour vérifier l'identité — un débit temporaire de ~1 $ est annulé
> aussitôt. Aucune ressource Always Free n'est facturée. Si tu n'as **aucune** carte,
> Oracle bloquera aussi l'inscription : dans ce cas, la vérification doit être faite
> par un proche, sinon il faut passer par un hébergeur acceptant PayPal.

> ⚠️ **Mémoire** : le palier Always Free x86 (`VM.Standard.E2.1.Micro`, 1 Go de RAM)
> ne suffit **pas** pour `requirements.txt` complet (torch ≈ 2 Go au build) : il faut
> soit une instance ARM `VM.Standard.A1.Flex` (2 OCPU / 12 Go, gratuite mais souvent
> en rupture de capacité), soit le profil allégé `PROFILE=web` (Phase 1 seule).

---

## 2. Créer le compte Oracle Cloud

1. Va sur **https://cloud.oracle.com/free**
2. Clique **"Start for Free"**
3. Remplis le formulaire :
   - Pays : Cameroun (ou France)
   - Email : ton email
   - Mot de passe : choisis un mot de passe fort
4. Vérifie ton email (code à 6 chiffres)
5. Remplis les infos du compte :
   - **Cloud Account Name** : `supone-ai`
   - **Home Region** : **Germany Central (Frankfurt)** — le plus proche
6. Ajoute une **carte bancaire** (bound de $1 temporaire, pas de charge)
7. Clique **"Start My Free Tier"**

> ⏳ Attends 2-5 minutes que le compte soit activé

---

## 3. Créer l'instance VM

1. Connecte-toi à **https://cloud.oracle.com**
2. Menu hamburger → **Compute** → **Instances**
3. Clique **"Create Instance"**

### Configuration de l'instance

| Champ | Valeur |
|-------|--------|
| **Name** | `supone-backend` |
| **Image** | Canonical Ubuntu 24.04 (Always Free Eligible) |
| **Shape** | VM.Standard.A1.Flex |
| **OCPU** | 2 |
| **RAM** | 12 GB |
| **Boot Volume** | 50 GB (défaut) |
| **SSH Keys** | Génère une paire ou uploade la tienne |

> ⚠️ Si tu vois "Out of host capacity" :
> - Change de région (Paris, Amsterdam, Tokyo)
> - Ou attends quelques heures et réessaie

4. Clique **"Create"**
5. Note l'**IP publique** (ex: `129.154.xx.xx`)

---

## 4. Configurer le firewall

### Firewall cloud (Security Lists)

1. Menu hamburger → **Networking** → **Virtual Cloud Networks**
2. Clique sur le VCN créé automatiquement
3. **Security Lists** → **Default Security List**
4. **Add Ingress Rules** :

| Champ | Valeur |
|-------|--------|
| Source CIDR | `0.0.0.0/0` |
| Destination Port Range | `22,80,443` |
| Description | `HTTP, HTTPS, SSH` |

5. Clique **"Add Ingress Rules"**

---

## 5. Se connecter au serveur

### Sur Windows (PowerShell)

```powershell
# Si tu as généré une clé via Oracle
cd ~/Downloads
# Renommer le fichier en .pem si nécessaire
# puis :
ssh -i ton-cle.pem ubuntu@129.154.xx.xx
```

### Sur Mac/Linux

```bash
chmod 400 ~/Downloads/ton-cle.pem
ssh -i ~/Downloads/ton-cle.pem ubuntu@129.154.xx.xx
```

---

## 6. Déployer avec Docker (recommandé)

### Sur le serveur Oracle

```bash
# 1. Mettre à jour le serveur
sudo apt update && sudo apt upgrade -y

# 2. Installer Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# 3. Se déconnecter et se reconnecter (pour le groupe docker)
exit
ssh -i ton-cle.pem ubuntu@129.154.xx.xx

# 4. Installer Docker Compose
sudo apt install -y docker-compose-plugin

# 5. Cloner le projet
cd /home/ubuntu
git clone https://github.com/Abdosrad07/SupOneAI.git
cd SupOneAI

# 6. Configurer l'environnement
cp deploy/oracle/.env.example .env
nano .env  # Édite les variables (voir ci-dessous)
chmod 600 .env

# 7. Lancer le déploiement (build + PostgreSQL + API + nginx + amorçage FAQ)
bash deploy/oracle/deploy.sh

# 8. Obtenir le certificat HTTPS (une seule fois)
DOMAIN=supone.example.com EMAIL=toi@example.com \
  bash deploy/oracle/init-letsencrypt.sh
```

### Variables d'environnement à configurer

Édite le fichier `.env` (aucune valeur secrète ne doit être commitée) :

```bash
# Générer une clé secrète Django
SECRET_KEY=$(python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")

# Mot de passe PostgreSQL (le conteneur db l'utilise)
POSTGRES_PASSWORD=$(openssl rand -hex 24)

# Ta clé Gemini API (laisser vide = Phase 1 + TF-IDF seulement)
GEMINI_API_KEY=

# Domaine public + hôtes acceptés
DOMAIN=supone.example.com
ALLOWED_HOSTS=129.154.xx.xx,supone.example.com,localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=https://supone.example.com,https://suponeai.netlify.app
CSRF_TRUSTED_ORIGINS=https://supone.example.com

# Amorçage automatique des 11 800 FAQ au premier démarrage
SEED_FAQ=1
```

> `docker compose` lit `.env` via l'option `--env-file .env` (déjà présente dans
> `deploy.sh`, `backup.sh` et `init-letsencrypt.sh`) : le fichier reste à la racine.

### Artefacts Gen3 (FAISS)

L'image est construite en mode hors-ligne (`HF_HUB_OFFLINE=1`) : sans artefacts,
`/api/v2/` reste monté mais `faiss_loaded:false`. Deux options :

```bash
# A. Construire l'index une fois, sur un poste avec accès à huggingface.co,
#    puis copier backend/rag_data/ (index.bin, metadata.json) sur le serveur :
scp -r backend/rag_data ubuntu@<ip>:/home/ubuntu/SupOneAI/backend/

# B. Construire directement sur la VM (téléchargement ponctuel du modèle MiniLM) :
docker compose --env-file .env -f deploy/oracle/docker-compose.yml run --rm \
  -e HF_OFFLINE=0 -e HF_HUB_OFFLINE=0 \
  api python manage.py setup_gen3 --allow-download
```

---

## 7. Déployer sans Docker

Si tu préfères ne pas utiliser Docker :

```bash
# Sur le serveur Oracle
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3.13 python3.13-venv python3-pip git nginx certbot python3-certbot-nginx build-essential libpq-dev

# Cloner le projet
cd /home/ubuntu
git clone https://github.com/nkoumougrinnel/SupOneAI.git
cd SupOneAI

# Environnement virtuel
python3.13 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Configurer .env
cp deploy/oracle/.env.example backend/.env
nano backend/.env

# Initialiser la BDD
cd backend
python manage.py migrate
python manage.py collectstatic --noinput

# Lancer avec Gunicorn
gunicorn config.wsgi:application --bind 0.0.0.0:8001 --workers 3 --timeout 120
```

Puis configure Nginx et systemd (voir les fichiers dans `deploy/oracle/`).

---

## 8. Configurer un nom de domaine

### Option A — Aucun achat : sous-domaine `sslip.io` (le plus rapide)

`sslip.io` résout automatiquement `*.<ip>.sslip.io` vers l'IP, sans compte ni DNS.
Let's Encrypt délivre un certificat valide pour ce sous-domaine.

```bash
# IP 129.154.12.34 → domaine supone.129-154-12-34.sslip.io
DOMAIN=supone.129-154-12-34.sslip.io   # dans .env
ALLOWED_HOSTS=129.154.12.34,supone.129-154-12-34.sslip.io,localhost,127.0.0.1
CORS_ALLOWED_ORIGINS=https://supone.129-154-12-34.sslip.io
CSRF_TRUSTED_ORIGINS=https://supone.129-154-12-34.sslip.io
```

> Le domaine ne dépend pas d'un compte : il suit l'IP. Si l'IP publique change,
> le domaine change aussi (réserver une IP réservée sur Oracle évite ce cas).

### Option B — Cloudflare (recommandé)

1. Crée un compte **https://dash.cloudflare.com**
2. Ajoute ton domaine
3. Change les nameservers chez ton registrar
4. Cloudflare donne SSL gratuit + CDN + protection DDoS

### Option C — Domaine payant

Achète un domaine sur Namecheap, Google Domains, ou OVH (~$10/an).

---

## 9. Activer HTTPS

### Avec Docker (Certbot intégré au compose)

```bash
# Une seule fois, après avoir pointé DOMAIN vers l'IP de la VM :
DOMAIN=supone.example.com EMAIL=toi@example.com \
  bash deploy/oracle/init-letsencrypt.sh

# Vérifier
curl -fsS https://supone.example.com/api/health/
curl -I https://supone.example.com/api/health/
```

Le service `certbot` du compose renouvelle le certificat toutes les 12 h ;
`nginx` le recharge via `docker compose restart nginx` (ou `exec nginx nginx -s reload`).

### Sans Docker (VPS classique)

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d suponeapi.com -d www.suponeapi.com
sudo certbot renew --dry-run
```

### Vérifier que HTTPS fonctionne

```bash
curl -I https://suponeapi.com/api/health/
```

---

## 10. Mettre à jour l'APK

### Sur ton PC

```bash
cd frontend/app

# Modifier l'URL du backend
echo "VITE_API_URL=https://suponeapi.com" > .env
# ou sans domaine : echo "VITE_API_URL=http://129.154.xx.xx" > .env

# Rebuild
npm run build
npx cap sync android
cd android && ./gradlew assembleDebug
```

L'APK est dans : `android/app/build/outputs/apk/debug/app-debug.apk`

### Vérifier le backend avant de reconstruire l'APK

```bash
BASE=https://supone.example.com
curl -fsS $BASE/api/health/                     # {"status":"ok","phase1":"ready"}
curl -fsS $BASE/ | head -c 200                  # index de l'API
curl -fsS -X POST $BASE/api/chatbot/ask/ \
  -H 'Content-Type: application/json' \
  -d '{"question":"Je veux réinitialiser mon mot de passe","top_k":3}'
curl -fsS $BASE/api/v2/chatbot/status/
curl -sS -X OPTIONS $BASE/api/chatbot/ask/ \
  -H 'Origin: https://localhost' \
  -H 'Access-Control-Request-Method: POST' \
  -D - -o /dev/null | grep -ci '^access-control-allow-origin'   # doit valoir 1
```

---

## 11. Sauvegardes automatiques

Le script `deploy/oracle/backup.sh` crée des sauvegardes quotidiennes.

### Installer la sauvegarde automatique

```bash
# Rendre exécutable
chmod +x /home/ubuntu/SupOneAI/deploy/oracle/backup.sh

# Ajouter au crontab (tous les jours à 2h du matin)
crontab -e
# Ajouter cette ligne :
0 2 * * * /home/ubuntu/SupOneAI/deploy/oracle/backup.sh >> /home/ubuntu/backup.log 2>&1
```

### Restaurer une sauvegarde

```bash
# Lister les sauvegardes
ls -la /home/ubuntu/backups/

# Restaurer
cd /home/ubuntu/SupOneAI
tar -xzf /home/ubuntu/backups/supone-backup-YYYYMMDD.tar.gz
```

---

## 12. Monitoring et maintenance

### Voir les logs

```bash
# Docker (depuis la racine du dépôt)
docker compose --env-file .env -f deploy/oracle/docker-compose.yml logs -f api
docker compose --env-file .env -f deploy/oracle/docker-compose.yml logs -f nginx

# Sans Docker
sudo journalctl -u supone -f
sudo tail -f /var/log/nginx/access.log
```

### Vérifier l'état

```bash
# Docker
docker compose --env-file .env -f deploy/oracle/docker-compose.yml ps
docker stats

# Sans Docker
sudo systemctl status supone
htop
df -h
```

### Redémarrer

```bash
# Docker (redémarrage automatique déjà actif : restart: unless-stopped)
docker compose --env-file .env -f deploy/oracle/docker-compose.yml restart api
# Sans Docker
sudo systemctl restart supone
```

### Mettre à jour

```bash
cd /home/ubuntu/SupOneAI
git pull origin main
docker compose --env-file .env -f deploy/oracle/docker-compose.yml up -d --build
# ou sans Docker :
source venv/bin/activate && pip install -r requirements.txt
sudo systemctl restart supone
```

---

## 13. Dépannage

| Problème | Solution |
|----------|----------|
| "Out of host capacity" | Change de région ou attends quelques heures |
| API ne répond pas | `docker compose logs api` ou `sudo systemctl status supone` |
| Erreur 502 Bad Gateway | Vérifie que Gunicorn tourne : `docker compose exec api ps aux` |
| SSL ne fonctionne pas | Vérifie les DNS : `dig suponeapi.com` |
| RAM pleine | `docker system prune -a` ou redémarre |
| APK ne connecte pas | Vérifie `VITE_API_URL` dans `.env` et rebuild l'APK |
| `contains multiple values` sur `Access-Control-Allow-Origin` | Un proxy ajoute déjà l'en-tête : retire tout `add_header Access-Control-Allow-Origin` de `deploy/oracle/nginx.conf` (Django s'en charge seul) |
| Boucle de redirection 301 | `X-Forwarded-Proto` non transmis : vérifier `proxy_set_header X-Forwarded-Proto $scheme;` dans nginx |
| `phase1: empty` / 0 FAQ | Base neuve : `SEED_FAQ=1` puis `docker compose … restart api`, ou `python manage.py import_faq_json --skip-rag` dans le conteneur |
| `faiss_loaded:false` | Artefacts Gen3 absents : voir §6 « Artefacts Gen3 (FAISS) » |
| nginx ne démarre pas (certificat manquant) | Lancer `deploy/oracle/init-letsencrypt.sh` : il crée un certificat provisoire pour permettre le premier démarrage |

---

## Architecture finale

```
┌──────────────────────────────────────────────────┐
│           ORACLE CLOUD (GRATUIT $0)              │
│                                                  │
│  ┌──────────┐    ┌──────────────┐               │
│  │  Nginx   │───▶│  Gunicorn    │               │
│  │  :443    │    │  (Django)    │               │
│  │  (HTTPS) │    │  :8001       │               │
│  └──────────┘    └──────┬───────┘               │
│                         │                        │
│                ┌────────▼────────┐               │
│                │  PostgreSQL     │               │
│                │  (Docker)       │               │
│                └────────┬────────┘               │
│                         │                        │
│                ┌────────▼────────┐               │
│                │  FAISS + spaCy  │               │
│                │  (en mémoire)   │               │
│                └─────────────────┘               │
└──────────────────────────────────────────────────┘
                       │
                       │ HTTPS
                       ▼
┌──────────────────────────────────────────────────┐
│         APK Android (Téléphone)                  │
│    VITE_API_URL = https://suponeapi.com          │
└──────────────────────────────────────────────────┘
```

---

*Guide créé pour SUP'ONE AI — Club Informatique SUP'PTIC*
