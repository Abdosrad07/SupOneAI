"""Sonde : compare les réponses de quelques paires de doublons signalées."""
import os
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.metrics.pairwise import cosine_similarity  # noqa: E402

from chatbot.vectorization import normalize_text  # noqa: E402
from faq.models import FAQ  # noqa: E402

PAIRS = [(5488, 7294), (8805, 9879), (2254, 8783), (1040, 3927), (74, 550)]

for a, b in PAIRS:
    fa, fb = FAQ.objects.get(id=a), FAQ.objects.get(id=b)
    ta, tb = normalize_text(fa.answer), normalize_text(fb.answer)
    if ta == tb:
        print(f"--- {a}/{b} : RÉPONSES IDENTIQUES après normalisation")
        continue
    v = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    X = v.fit_transform([ta, tb])
    sim = cosine_similarity(X[0:1], X[1:2])[0][0]
    print(f"--- {a}/{b} : sim réponses = {sim:.3f}")
    print(f"  A({len(ta)}): {ta[:200]}")
    print(f"  B({len(tb)}): {tb[:200]}")
