"""Prototype des deux replis candidats — mesure AVANT toute modification du code.

1. Requête lemmatisée (morphologie : « s'inscrit » → « s'inscrire »)
2. Repli n-grammes de caractères (fautes de frappe : « l'netrée », « uitlise »)

Mesure sur : (a) échecs réels de la baseline, (b) contrôle aléatoire de
questions correctes (pas de régression), (c) hors-sujet (calibrage du seuil).
"""
import json
import os
import random
import sys
import time

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

import numpy as np  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402

from chatbot.similarity import _strip_social_noise  # noqa: E402
from chatbot.preprocessing import get_preprocessor  # noqa: E402
from chatbot.vectorization import compute_tfidf_vector, normalize_text  # noqa: E402
from chatbot import vector_index  # noqa: E402
from faq.models import FAQ  # noqa: E402

# ── Corpus ──────────────────────────────────────────────────────────────
faqs = list(FAQ.objects.filter(is_active=True)
            .exclude(category__name__iexact="conversationnel")
            .order_by("id").values_list("id", "question"))
ids = [f[0] for f in faqs]
questions = [f[1] for f in faqs]
norm_qs = [normalize_text(q) for q in questions]
by_id = {f[0]: f[1] for f in faqs}


def lit_search(text, top_k=1):
    """Recherche littérale (le vrai chemin de find_best_faq)."""
    vec, n = compute_tfidf_vector(text)
    if n == 0:
        return None, 0.0
    hits = vector_index.search(vec, n, top_k=top_k)
    return (hits[0][0], hits[0][1]) if hits else (None, 0.0)


# ── 1. Lemmatisation côté requête ───────────────────────────────────────
def lemma_text(text):
    doc = get_preprocessor().nlp(text)
    return normalize_text(" ".join(t.lemma_.lower() for t in doc if not t.is_space))


# ── 2. Vectorizer char n-grammes (entraîné sur le corpus) ──────────────
t0 = time.time()
char_vec = TfidfVectorizer(
    analyzer="char_wb", ngram_range=(3, 5), norm="l2",
    preprocessor=normalize_text, min_df=1,
)
char_matrix = char_vec.fit_transform(norm_qs)
print(f"[char] entraîné : {char_matrix.shape} en {time.time() - t0:.1f}s "
      f"({char_matrix.nnz} nnz, {char_matrix.nnz / 1e6:.1f}M)")


def char_search(text, top_k=1):
    q = char_vec.transform([normalize_text(text)])
    scores = (char_matrix @ q.T).toarray().ravel()
    if scores.max() <= 0:
        return None, 0.0
    i = int(np.argmax(scores))
    return ids[i], float(scores[i])


# ── Jeux de test ────────────────────────────────────────────────────────
# (a) échecs réels : requêtes « typo » et morphologiques de la baseline
hard = [
    ("typo", "Comment se passe l'netrée à SUP'PTIC ?", "Comment se passe l'entrée à SUP'PTIC ?"),
    ("typo", "Quels moyens de communication SUP'PTIC uitlise-t-il pour informer les étudiants ?",
     "Quels moyens de communication SUP'PTIC utilise-t-il pour informer les étudiants ?"),
    ("morpho", "comment on s'inscrit", None),
    ("morpho", "je veux payer ma scolarite", None),
    ("morpho", "ou trouver les resultats des examens", None),
    ("morpho", "comment consulter mes notes", None),
    ("morpho", "quelles sont les filieres proposees", None),
    ("morpho", "quel est le delai pour les frais", None),
    ("morpho", "comment faire pour candidater", None),
    ("morpho", "j ai un nouveau etudiant et je veux savoir comment faire pour m inscrire dans votre ecole merci d avance", None),
    ("typo", "Où trouver le lpan d'accès ?", None),
    ("typo", "SUP'PTIC formations : quels profisl sont acceptés ou recommandés ?", None),
    ("typo", "les horaires de la bibliotheqe", None),
    ("typo", "delai d'obtention du diplome", None),
]
# (b) contrôle : 150 requêtes correctes tirées de la baseline
random.seed(42)
sample = []
for i in range(4):
    with open(f"doc/reports/audit_qa/corpus_{i}_4.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r["hit1"] and r["top"]["score"] >= 0.70 and r["variant"] == "keywords":
                sample.append((r["q"], r["faq_id"]))
random.shuffle(sample)
sample = sample[:150]
# (c) hors-sujet
oos = ["comment faire une tarte au citron", "quel est le président des États-Unis",
       "how much does it cost to enroll in university", "azertyuiop qsdfgh jklm",
       "les scores de la ligue des champions", "meteo paris demain"]

print("\n═══ (a) ÉCHECS RÉELS ═══")
print(f"{'type':7} {'reqête':58} {'literal':>18} {'lemme':>18} {'char':>18}")
for kind, q, _ in hard:
    q_stripped, _s = _strip_social_noise(q)
    lid, lsc = lit_search(q_stripped)
    lem = lemma_text(q_stripped)
    mid, msc = lit_search(lem)
    cid, csc = char_search(q_stripped)
    def fmt(i, s):
        return "—" if i is None else f"{i}:{s:.3f}"
    print(f"{kind:7} {q[:58]:58} "
          f"{fmt(lid, lsc):>18} {fmt(mid, msc):>18} {fmt(cid, csc):>18}")
    if lid != mid and mid is not None:
        print(f"        lemme gagne → {by_id.get(mid, '?')[:70]} (vs literal {by_id.get(lid, '?')[:50]})")
    if cid is not None and cid != lid:
        print(f"        char  → {by_id.get(cid, '?')[:70]} ({csc:.3f})")

print("\n═══ (b) CONTRÔLE : 150 requêtes correctes (keywords) ═══")
lit_ok = lem_ok = char_ok = 0
reg_lem, reg_char = [], []
for q, expected in sample:
    q_stripped, _s = _strip_social_noise(q)
    lid, _ = lit_search(q_stripped)
    mid, _ = lit_search(lemma_text(q_stripped))
    cid, _ = char_search(q_stripped)
    lit_ok += lid == expected
    lem_ok += mid == expected
    char_ok += cid == expected
    if lid == expected and mid != expected:
        reg_lem.append((q, expected, mid))
    if lid == expected and cid != expected:
        reg_char.append((q, expected, cid))
print(f"literal : {lit_ok}/150   lemmatisé : {lem_ok}/150   char : {char_ok}/150")
print(f"régressions lemmatisation : {len(reg_lem)} | régressions char : {len(reg_char)}")
for q, exp, got in reg_lem[:5]:
    print(f"  LEM-REG {q[:60]!r} attendu {exp} obtenu {got} : {by_id.get(got, '?')[:50]}")
for q, exp, got in reg_char[:5]:
    print(f"  CHAR-REG {q[:60]!r} attendu {exp} obtenu {got} : {by_id.get(got, '?')[:50]}")

print("\n═══ (c) HORS-SUJET : calibration du seuil char ═══")
for q in oos:
    cid, csc = char_search(q)
    lid, lsc = lit_search(q)
    print(f"  char={csc:.3f} literal={lsc:.3f}  {q[:60]}  → {by_id.get(cid, '?')[:45] if cid else '—'}")
