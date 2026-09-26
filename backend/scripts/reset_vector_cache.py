#!/usr/bin/env python3
"""Réinitialise le cache TF-IDF (pickle + flag) avant un rebuild."""
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ["DEBUG"] = "True"

import django  # noqa: E402

django.setup()

from faq.vectorizer_cache import reset_vectorizer_files  # noqa: E402

reset_vectorizer_files()
print("Cache TF-IDF réinitialisé (pickle + flag supprimés).")
