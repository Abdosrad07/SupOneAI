#!/usr/bin/env python3
"""Restaure le vectorizer TF-IDF depuis le cache persistant du workspace.

Les fichiers temporaires (/tmp) ne survivent pas au recyclage du sandbox :
ce script copie le vectorizer entraîné et son flag d'initialisation depuis
backend/.tfidf_cache/ vers l'emplacement attendu par l'application, si l'app
ne les a pas déjà régénérés.
"""
import shutil
import sys
import tempfile
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
CACHE_DIR = BACKEND / ".tfidf_cache"
TMP = Path(tempfile.gettempdir())

FILES = ["tfidf_vectorizer.pkl", "faq_vectorizer_done.flag"]


def main() -> int:
    restored = False
    for name in FILES:
        src = CACHE_DIR / name
        dst = TMP / name
        if not src.exists():
            continue
        if dst.exists():
            continue
        shutil.copy2(src, dst)
        print(f"[tfidf-cache] restauré : {name}")
        restored = True
    if not restored:
        print("[tfidf-cache] rien à restaurer (déjà présent ou cache absent)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
