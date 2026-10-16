"""Rapport de doublons du corpus FAQ.

Pour chaque paire de questions quasi identiques (cosinus char n-grammes
>= SEUIL), indique si les RÉPONSES sont identiques (fusion sûre), proches
(fusion à arbitrer) ou différentes (à trancher à la main).

Usage (depuis backend/) :
    .venv/bin/python doc/reports/audit_qa/find_duplicates.py > doc/reports/audit_qa/DOUBLONS.md
"""
import os
import sys

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.neighbors import NearestNeighbors  # noqa: E402

from chatbot.vectorization import normalize_text  # noqa: E402
from faq.models import FAQ  # noqa: E402

SEUIL = 0.90  # cosinus char_wb(3,5) entre questions normalisées

faqs = list(
    FAQ.objects.filter(is_active=True)
    .order_by("id")
    .values_list("id", "question", "answer", "category__name")
)
print(f"# Doublons du corpus FAQ — {len(faqs)} entrées actives\n")
print(f"Seuil : cosinus n-grammes de caractères >= {SEUIL} sur questions normalisées.\n")

qs = [normalize_text(q) for _, q, _, _ in faqs]
vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), norm="l2")
M = vec.fit_transform(qs)

nn = NearestNeighbors(n_neighbors=6, metric="cosine", algorithm="brute", n_jobs=-1)
nn.fit(M)
dists, idxs = nn.kneighbors(M)

# Paires (i < j) au-dessus du seuil, une seule fois
pairs = {}
for i in range(len(faqs)):
    for d, j in zip(dists[i], idxs[i]):
        if i == j:
            continue
        sim = 1.0 - d
        if sim < SEUIL:
            continue
        key = (min(i, j), max(i, j))
        pairs[key] = max(pairs.get(key, 0.0), sim)

# Regroupement en composantes connexes
parent = list(range(len(faqs)))

def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x

for i, j in pairs:
    ri, rj = find(i), find(j)
    if ri != rj:
        parent[ri] = rj

groups = {}
for i, j in pairs:
    groups.setdefault(find(i), set()).update((i, j))

def norm_text(t):
    return " ".join(normalize_text(t).split())

def answers_equivalent(a, b):
    na, nb = norm_text(a), norm_text(b)
    if na == nb:
        return "identiques"
    va = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform([na, nb])
    from sklearn.metrics.pairwise import cosine_similarity
    sim = cosine_similarity(va[0:1], va[1:2])[0][0]
    return "identiques" if sim >= 0.97 else ("proches" if sim >= 0.75 else "différentes")

n_pairs = len(pairs)
n_groups = len(groups)
ident = proche = diff = 0
print(f"**{n_pairs} paires** en **{n_groups} groupes** de doublons.\n")

rows = []
for root, members in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    members = sorted(members)
    for a in range(len(members)):
        for b in range(a + 1, len(members)):
            i, j = members[a], members[b]
            if (i, j) not in pairs:
                continue
            eq = answers_equivalent(faqs[i][2], faqs[j][2])
            if eq == "identiques":
                ident += 1
            elif eq == "proches":
                proche += 1
            else:
                diff += 1
            rows.append((pairs[(i, j)], eq, i, j))

print(f"- réponses **identiques** (fusion sûre) : {ident}")
print(f"- réponses **proches** (arbitrage)       : {proche}")
print(f"- réponses **différentes** (trancher)    : {diff}\n")

order = {"identiques": 0, "proches": 1, "différentes": 2}
rows.sort(key=lambda r: (order[r[1]], -r[0]))

print("| réponses | similarité q. | id | question A | id | question B |")
print("|---|---|---|---|---|---|")
for sim, eq, i, j in rows[:200]:
    qa = faqs[i][1].replace("|", "/")[:70]
    qb = faqs[j][1].replace("|", "/")[:70]
    print(f"| {eq} | {sim:.3f} | {faqs[i][0]} | {qa} | {faqs[j][0]} | {qb} |")

if len(rows) > 200:
    print(f"\n… {len(rows) - 200} paires supplémentaires (relancer avec plus de lignes).")
