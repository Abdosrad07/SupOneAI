# Runbook de déploiement — Render (URL permanente, gratuit, sans carte)

> Remplace le runbook Oracle (`deploy/oracle/`) qui exigeait une carte bancaire.
> Plan **Free** : 0 €, **aucune carte bancaire** à aucune étape.
> Source officielle : <https://render.com/docs/free>

## 1. Créer le compte (2 min, sans carte)

1. Ouvrir <https://dashboard.render.com/register>
2. **Sign up with GitHub** (compte `Abdosrad07`) → pas de carte demandée
3. Workspace : **Hobby (Free)**

## 2. Créer la base Supabase (permanente)

1. <https://supabase.com/dashboard> → **New project**
2. Région la plus proche : *Frankfurt* ou *Johannesburg*
3. Noter le **Database URL** (Settings → Connection string → URI) :
   `postgresql://postgres:...@db.<ref>.supabase.co:5432/postgres`
   ⚠️ Remplacer `postgresql://` par `postgres://` si Django le réclame (dj-database-url accepte les deux).

> Pourquoi pas la Postgres de Render : elle **expire après 30 jours**.

## 3. Clé Gemini (gratuite)

1. <https://aistudio.google.com/app/apikey> → **Create API key**
2. À coller dans `GEMINI_API_KEY` (Render → Environment)

## 4. Créer le service Web sur Render

**New → Web Service** puis :

| Champ | Valeur |
|---|---|
| Repository | `Abdosrad07/SupOneAI` |
| Branch | `main` |
| Region | **Frankfurt** (`eu-central-1`) |
| Runtime | Python 3 |
| **Plan** | **Free** ⚠️ (0 €) |
| Build command | `pip install -r requirements.txt && cd backend && python manage.py collectstatic --no-input` |
| Start command | `cd backend && python manage.py migrate --no-input && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 120` |

> Le `migrate` est mis dans le **start** (et non le build) : le plan Free n'a pas
> d'accès shell, et ainsi une DB indisponible ne casse pas le build.

## 5. Variables d'environnement (Environment → Add)

| Variable | Valeur |
|---|---|
| `SECRET_KEY` | (généré — voir chat/opencode, ne pas committer) |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS` | `suponeai.onrender.com` |
| `CSRF_TRUSTED_ORIGINS` | `https://suponeai.onrender.com` |
| `CORS_ALLOWED_ORIGINS` | `https://suponeai.onrender.com` |
| `DATABASE_URL` | (chaîne Supabase de l'étape 2) |
| `GEMINI_API_KEY` | (clé de l'étape 3) |
| `GEMINI_MODEL` | `gemini-2.0-flash` |
| `SECURE_SSL_REDIRECT` | `True` |
| `HF_OFFLINE` | `1` |

## 6. URL permanente

`https://suponeai.onrender.com` → l'APK pointera dessus (health : `/api/health/`).

## Limites connues du plan Free (honnêteté)

1. **Veille après 15 min sans trafic** → 1ʳᵉ requête ~50-60 s.
   Solution gratuite : UptimeRobot (ping `/api/health/` toutes les 5 min).
2. **Disque éphémère** → SQLite perdu à chaque redéploiement → d'où Supabase.
3. **5 Go de trafic/mois** → dépassé = service **suspendu** (jamais facturé, pas de carte).
4. **512 Mo de RAM / 0,1 CPU** → le RAG FAISS/torch se charge à la demande ; si OOM,
   passer `--workers 1 --threads 1` ou alléger `requirements.txt`.
5. PyTorch est installé en **CPU-only** (`--extra-index-url .../whl/cpu`, ~200 Mo au
   lieu de 900 Mo) pour que le build tienne dans les limites.

## Commandes utiles

```bash
# Redéployer après un push
git push origin main        # Render détecte le push et redéploye

# Vérifier l'API
curl https://suponeai.onrender.com/api/health/

# Logs en direct : Render → service → Logs
```
