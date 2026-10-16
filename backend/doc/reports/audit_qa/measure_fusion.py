"""Mesure fine : où se trouve la BONNE FAQ, et quels scores lit/char elle a.

Pour chaque échec « mauvaise_affichee » de la baseline :
  - rang littéral réel de la FAQ attendue (top 50)
  - score lit/char de la bonne FAQ et du faux top-1
→ valide (ou infirme) la règle de fusion avant implémentation.

Optimisation : on réutilise la matrice CSR de chatbot.vector_index (déjà en
mémoire) au lieu de recharger les 11 262 vecteurs JSON un par un.
"""
import json
import os
import sys
import time

import django

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

import numpy as np  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402

from chatbot.similarity import _strip_social_noise  # noqa: E402
from chatbot.vectorization import compute_tfidf_vector, normalize_text  # noqa: E402
from chatbot import vector_index  # noqa: E402
from faq.models import FAQ  # noqa: E402

_t0 = time.time()

# ── Index char (identique au prototype) ─────────────────────────────────
faqs = list(FAQ.objects.filter(is_active=True)
            .exclude(category__name__iexact="conversationnel")
            .order_by("id").values_list("id", "question"))
ids = [f[0] for f in faqs]
id_pos = {fid: i for i, fid in enumerate(ids)}
norm_qs = [normalize_text(f[1]) for f in faqs]
char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), norm="l2",
                           preprocessor=normalize_text, min_df=1)
char_matrix = char_vec.fit_transform(norm_qs)
print(f"[char] index {char_matrix.shape} en {time.time() - _t0:.1f}s", flush=True)

# ── Matrice littérale = celle de vector_index (CSR, en mémoire) ─────────
idx_cache = vector_index.get_index()
lit_matrix = idx_cache["matrix"]
row_of = idx_cache["row_of"]
lit_norms = idx_cache["true_norms"]


def lit_score(query_vec, query_norm, faq_id):
    row = row_of.get(faq_id)
    if row is None:
        return 0.0
    # Alignement des dimensions (le vecteur requête peut être plus long/ court
    # que la matrice — même garde-fou que vector_index.search).
    n_feat = lit_matrix.shape[1]
    q = np.asarray(query_vec, dtype=np.float32)
    if q.size < n_feat:
        q = np.pad(q, (0, n_feat - q.size))
    elif q.size > n_feat:
        q = q[:n_feat]
    dot = np.asarray(lit_matrix[row] @ q).ravel()[0]
    n = float(lit_norms[row]) or 1.0
    return float(dot) / (n * query_norm)


def char_score(query_text, faq_id):
    pos = id_pos.get(faq_id)
    if pos is None:
        return 0.0
    q = char_vec.transform([normalize_text(query_text)])
    return float((char_matrix[pos] @ q.T).toarray()[0, 0])


def char_ids(query_text, top_k=5):
    q = char_vec.transform([normalize_text(query_text)])
    scores = (char_matrix @ q.T).toarray().ravel()
    if scores.max() <= 0:
        return []
    order = np.argsort(-scores)[:top_k]
    return [(ids[i], float(scores[i])) for i in order if scores[i] > 0]


# ── Échecs réels ────────────────────────────────────────────────────────
wrongs = []
for i in range(4):
    with open(f"doc/reports/audit_qa/corpus_{i}_4.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r["verdict"] == "mauvaise_affichee":
                wrongs.append(r)
print(f"{len(wrongs)} échecs 'mauvaise_affichee'", flush=True)

in_top5 = in_top10 = fusion_ok = 0
rows = []
for i, r in enumerate(wrongs):
    q_stripped, _ = _strip_social_noise(r["q"])
    vec, nrm = compute_tfidf_vector(q_stripped)
    if nrm == 0:
        continue
    hits = vector_index.search(vec, nrm, top_k=50)
    hit_ids = [h[0] for h in hits]
    rank = hit_ids.index(r["faq_id"]) + 1 if r["faq_id"] in hit_ids else None
    if rank and rank <= 5:
        in_top5 += 1
    if rank and rank <= 10:
        in_top10 += 1

    # Pool fusionné TOUT-CHAMPS : top-5 littéral ∪ top-5 char,
    # score = max(lit, char) pour chaque candidat, top-1 du pool.
    pool = {}
    for fid, sc in hits[:5]:
        pool[fid] = max(sc, char_score(r["q"], fid))
    for fid, sc in char_ids(r["q"], 5):
        pool[fid] = max(pool.get(fid, 0.0), sc,
                        lit_score(vec, nrm, fid))
    best_fid = max(pool, key=pool.get) if pool else None
    lit_good = lit_score(vec, nrm, r["faq_id"])
    rows.append((r, rank, lit_good, r["top"]["score"], best_fid,
                 pool.get(r["faq_id"], 0.0), pool.get(best_fid, 0.0)))
    if best_fid == r["faq_id"]:
        fusion_ok += 1
    if i % 60 == 0:
        print(f"  ...{i}/{len(wrongs)} ({time.time() - _t0:.0f}s)", flush=True)

print(f"bonne FAQ dans le top-5 littéral : {in_top5}/{len(wrongs)}")
print(f"bonne FAQ dans le top-10 littéral: {in_top10}/{len(wrongs)}")
print(f"pool fusionné choisirait la bonne: {fusion_ok}/{len(wrongs)}")
print(f"\n[étape 1 : {time.time() - _t0:.0f}s] détail "
      f"(rang, lit_bonne, lit_faussed, top1_fusion, score_bonne, score_top1)")
for r, rank, lg, lb, bf, bs, ts in rows[:30]:
    flag = "OK " if bf == r["faq_id"] else "KO "
    print(f"{flag}[{r['variant']:8}] rang={rank!s:4} lit {lg:.3f}/{lb:.3f} "
          f"fusion→{bf} ({bs:.3f}) vs bonne ({ts:.3f})  {r['q'][:40]}")

# ── Contrôle : la fusion casserait-elle des cas CORRECTS ? ──────────────
import random  # noqa: E402
random.seed(7)
ok_sample = []
for i in range(4):
    with open(f"doc/reports/audit_qa/corpus_{i}_4.jsonl", encoding="utf-8") as fh:
        for line in fh:
            rr = json.loads(line)
            if rr["hit1"] and rr["top"]["score"] >= 0.70:
                ok_sample.append(rr)
random.shuffle(ok_sample)
ok_sample = ok_sample[:400]

broken = 0
broken_detail = []
for r in ok_sample:
    q_stripped, _ = _strip_social_noise(r["q"])
    vec, nrm = compute_tfidf_vector(q_stripped)
    if nrm == 0:
        continue
    hits = vector_index.search(vec, nrm, top_k=5)
    pool = {}
    for fid, sc in hits:
        pool[fid] = max(sc, char_score(r["q"], fid))
    for fid, sc in char_ids(r["q"], 5):
        pool[fid] = max(pool.get(fid, 0.0), sc, lit_score(vec, nrm, fid))
    best_fid = max(pool, key=pool.get) if pool else None
    if best_fid != r["faq_id"]:
        broken += 1
        broken_detail.append((r, best_fid, pool.get(best_fid, 0.0),
                              pool.get(r["faq_id"], 0.0)))

print(f"\nContrôle {len(ok_sample)} cas corrects : la fusion en casserait {broken}")
for r, fid, got, exp in broken_detail[:8]:
    print(f"  [{r['variant']}] fusion choisit {fid} ({got:.3f}) > bonne "
          f"({exp:.3f}) | {r['q'][:50]}")
print(f"[total {time.time() - _t0:.0f}s]")
