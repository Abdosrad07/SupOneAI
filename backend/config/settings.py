import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

# Charge les variables d'environnement depuis un fichier .env si présent
# (recherche backend/.env puis la racine du projet). python-dotenv est
# optionnel : son absence ne doit pas empêcher Django de démarrer.
try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / '.env')
    load_dotenv(BASE_DIR.parent / '.env')
except ImportError:
    pass


def env_list(name, default=''):
    """Lit une variable d'environnement sous forme de liste séparée par des virgules."""
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(',') if item.strip()]


DEBUG = os.environ.get('DEBUG', 'False') == 'True'

# La clé secrète DOIT être fournie via l'environnement en production.
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-change-me-in-production')
if not DEBUG and SECRET_KEY == 'django-insecure-change-me-in-production':
    raise RuntimeError(
        "SECRET_KEY doit être définie via une variable d'environnement lorsque DEBUG=False."
    )

# Hôtes autorisés. Django attend un point initial pour les sous-domaines
# (ex. ".up.railway.app"), pas une étoile.
ALLOWED_HOSTS = env_list('ALLOWED_HOSTS', 'localhost,127.0.0.1,0.0.0.0,192.168.10.82') + [
    '.up.railway.app',
    '.netlify.app',
    '.vercel.app',
    # Backends de prévisualisation (Freebuff / E2B)
    '.e2b.app',
]

# Origines envoyées par l'application mobile (Capacitor) : le WebView Android
# sert l'app depuis https://localhost, celui d'iOS depuis capacitor://localhost.
# Sans elles, l'APK reçoit « Serveur inaccessible » alors que l'API répond.
MOBILE_APP_ORIGINS = [
    'https://localhost',
    'capacitor://localhost',
    'http://localhost',
]

MOBILE_APP_ORIGIN_REGEXES = [
    r'^https?://localhost(:\d+)?$',
    r'^capacitor://localhost$',
    r'^https://.*\.e2b\.app$',
]

CSRF_TRUSTED_ORIGINS = env_list('CSRF_TRUSTED_ORIGINS') + [
    'https://*.up.railway.app',
    'https://*.netlify.app',
    'https://*.vercel.app',
    'https://*.ngrok-free.app',
    'https://*.e2b.app',
    'https://localhost',
    'capacitor://localhost',
]
if DEBUG:
    CSRF_TRUSTED_ORIGINS += [
        'http://localhost:5174',
        'http://127.0.0.1:5174',
        'http://localhost:5500',
        'http://127.0.0.1:5500',
        'http://localhost:3000',
        'http://127.0.0.1:3000',
        'http://192.168.10.82:3000',
    ]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
    'faq',
    'chatbot.apps.ChatbotConfig',
    'users',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'supone-cache',
    }
}

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# Certains proxys d'hébergement (preview Freebuff) injectent déjà
# Access-Control-Allow-Origin. Si Django en ajoute un second, le navigateur /
# WebView reçoit « contains multiple values » et refuse la réponse : EDGE_CORS=1
# délègue donc entièrement le CORS au proxy. Inutile sur un hôte direct
# (Railway, VPS) où Django doit répondre lui-même.
if os.environ.get('EDGE_CORS') == '1':
    MIDDLEWARE.remove('corsheaders.middleware.CorsMiddleware')

WSGI_APPLICATION = 'config.wsgi.application'

_db_url = os.getenv('DATABASE_URL', '').strip()
if _db_url:
    DATABASES = {
        'default': dj_database_url.config(
            default=_db_url,
            conn_max_age=600,
            conn_health_checks=True,
        )
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Africa/Douala'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
AUTH_USER_MODEL = 'users.CustomUser'

# Le renderer navigable de DRF n'est exposé qu'en développement.
_DEFAULT_RENDERERS = ['rest_framework.renderers.JSONRenderer']
if DEBUG:
    _DEFAULT_RENDERERS.append('rest_framework.renderers.BrowsableAPIRenderer')

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_RENDERER_CLASSES': _DEFAULT_RENDERERS,
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        # Protection anti-abus de l'API publique (mobile)
        'anon': '120/hour',
        'user': '300/hour',
        # Freine le brute-force sur login/register
        'auth': '30/hour',
    },
}

# CORS : permissif en développement, restreint à une liste blanche en production.
if DEBUG:
    CORS_ALLOW_ALL_ORIGINS = True
else:
    CORS_ALLOW_ALL_ORIGINS = False
    # Les origines de l'app mobile sont toujours autorisées : elles ne sont
    # pas configurables côté serveur (ni Railway ni Netlify ne les connaissent).
    CORS_ALLOWED_ORIGINS = env_list('CORS_ALLOWED_ORIGINS') + MOBILE_APP_ORIGINS
    CORS_ALLOWED_ORIGIN_REGEXES = [
        r'^https://.*\.up\.railway\.app$',
        r'^https://.*\.netlify\.app$',
        r'^https://.*\.vercel\.app$',
        *MOBILE_APP_ORIGIN_REGEXES,
    ]
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_METHODS = ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS', 'PATCH']
CORS_ALLOW_HEADERS = [
    'Content-Type',
    'Authorization',
    'X-Requested-With',
    'Accept',
    'Cache-Control',
    'X-Accel-Buffering',
]

# Durcissement de sécurité actif uniquement hors développement.
if not DEBUG:
    SECURE_SSL_REDIRECT = os.environ.get('SECURE_SSL_REDIRECT', 'True') == 'True'
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 30  # 30 jours
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': os.environ.get('LOG_LEVEL', 'INFO'),
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Mode hors ligne HuggingFace — le modèle MiniLM est embarqué dans rag_data/.
# Configurable via HF_OFFLINE (défaut activé).
if os.environ.get('HF_OFFLINE', '1') == '1':
    os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
    os.environ.setdefault('HF_DATASETS_OFFLINE', '1')
