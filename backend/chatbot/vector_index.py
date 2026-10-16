"""
Index TF-IDF en mémoire pour la recherche FAQ.

Pourquoi : les vecteurs FAQ sont stockés en base au format JSON dense
(≈ 4 600 valeurs par FAQ). Relire et parser ~11 700 lignes à chaque
requête coûte plusieurs dizaines de secondes — inutilisable côté mobile.

Principe : l'index complet est chargé UNE FOIS par process sous forme de
matrice creuse (scipy). Une recherche = produit matrice-vecteur ≈ quelques
millisecondes. Les vecteurs creux {indice: poids} ne chargent que les
entrées non nulles (les vecteurs denses hérités sont aussi supportés).

Invalidation : `refresh_row(faq_id)` met à jour une ligne (norm modifiée
par les signaux de feedback), `reload()` reconstruit tout l'index
(après un rebuild_vectors).
"""

import logging
import threading

import numpy as np
from scipy.sparse import csr_matrix
from django.db.models import Q

from faq.models import FAQVector, l2_norm

logger = logging.getLogger(__name__)

# Les FAQs de catégorie « conversationnel » (salutations, « ça va ? », etc.)
# ne doivent PAS entrer dans l'index de similarité : leurs vecteurs très courts
# (souvent un seul mot comme « bonjour ») surévaluent le cosinus dès que la
# requête contient ce mot — « bonjour, comment m'inscrire ? » se voyait alors
# répondre un salut avec un score de 0.82. Ces entrées sont servies par les
# règles du niveau 0 (strictes) et par le repli tolérant, pas par le TF-IDF.
CONVERSATIONAL_CATEGORY = 'conversationnel'

_lock = threading.Lock()
_index = None  # {"matrix", "norms", "faq_ids", "row_of"}


def _row_from_payload(payload):
    """Convertit un payload JSONField (dense ou creux) en (indices, valeurs)."""
    if isinstance(payload, dict):
        idx = [int(k) for k in payload.keys()]
        vals = [float(v) for v in payload.values()]
        return idx, vals
    # Format dense hérité : liste de floats
    arr = np.asarray(payload, dtype=np.float32)
    nz = np.nonzero(arr)[0]
    return nz.tolist(), arr[nz].tolist()


def _build():
    qs = FAQVector.objects.filter(
        Q(faq__category__isnull=True) | ~Q(faq__category__name__iexact=CONVERSATIONAL_CATEGORY)
    ).values_list("faq_id", "norm", "tfidf_vector")
    faq_ids, norms, true_norms, rows = [], [], [], []
    for faq_id, norm, payload in qs.iterator():
        idx, vals = _row_from_payload(payload)
        if not idx:
            continue
        rows.append((idx, vals))
        faq_ids.append(faq_id)
        norms.append(float(norm or 0.0))
        # Vraie norme L2 du vecteur : sert de garde-fou (voir search()).
        true_norms.append(l2_norm(payload))

    if not rows:
        return {"matrix": None, "norms": np.zeros(0, dtype=np.float32),
                "true_norms": np.zeros(0, dtype=np.float32),
                "faq_ids": np.zeros(0, dtype=np.int64), "row_of": {}}

    n_features = max(max(idx) for idx, _ in rows) + 1
    indptr = [0]
    indices, data = [], []
    for idx, vals in rows:
        indices.extend(idx)
        data.extend(vals)
        indptr.append(len(indices))

    matrix = csr_matrix(
        (np.asarray(data, dtype=np.float32),
         np.asarray(indices, dtype=np.int32),
         np.asarray(indptr, dtype=np.int64)),
        shape=(len(rows), n_features),
    )
    return {
        "matrix": matrix,
        "norms": np.asarray(norms, dtype=np.float32),
        "true_norms": np.asarray(true_norms, dtype=np.float32),
        "faq_ids": np.asarray(faq_ids, dtype=np.int64),
        "row_of": {int(f): i for i, f in enumerate(faq_ids)},
    }


def get_index():
    """Retourne l'index en mémoire (chargé au premier appel)."""
    global _index
    if _index is None:
        with _lock:
            if _index is None:
                import time
                t0 = time.time()
                _index = _build()
                n = _index["faq_ids"].size
                logger.info("[VectorIndex] index chargé : %d FAQs en %.1fs", n, time.time() - t0)
    return _index


def reload():
    """Reconstruit entièrement l'index (après rebuild_vectors)."""
    global _index
    with _lock:
        _index = _build()
    logger.info("[VectorIndex] index reconstruit (%d FAQs)", _index["faq_ids"].size)


def refresh_row(faq_id):
    """Met à jour une seule ligne (ex. norm modifiée par un feedback)."""
    idx = get_index()
    row = idx["row_of"].get(int(faq_id))
    if row is None:
        return
    try:
        vec = FAQVector.objects.filter(faq_id=faq_id).values_list("norm", "tfidf_vector").first()
        if vec is None:
            return
        norm, payload = vec
        m_idx, m_val = _row_from_payload(payload)
        # Canonicalisation : indices triés (CSR suppose un ordre croissant).
        order = np.argsort(m_idx, kind="stable")
        m_idx = np.asarray(m_idx, dtype=np.int32)[order]
        m_val = np.asarray(m_val, dtype=np.float32)[order]
        # Réécriture en place d'une ligne CSR (indptr figé) : la nouvelle ligne
        # doit tenir dans les créneaux existants ; le surplus lève une erreur
        # et déclenche le rechargement complet du fallback.
        matrix = idx["matrix"]
        start, end = int(matrix.indptr[row]), int(matrix.indptr[row + 1])
        n_slots = end - start
        if m_idx.size > n_slots:
            raise ValueError(
                f"ligne {row} : {m_idx.size} entrées > {n_slots} emplacements"
            )
        matrix.indices[start:start + m_idx.size] = m_idx
        matrix.data[start:start + m_val.size] = m_val
        # Cases restantes : zéros explicites (ne participent pas au produit).
        if m_idx.size < n_slots:
            matrix.indices[start + m_idx.size:end] = 0
            matrix.data[start + m_val.size:end] = 0.0
        idx["norms"][row] = float(norm or 0.0)
        idx["true_norms"][row] = np.float32(l2_norm(payload))
    except Exception:
        logger.warning("[VectorIndex] refresh_row(%s) échoué, rechargement complet", faq_id, exc_info=True)
        reload()


def score_ids(user_vec, user_norm, faq_ids):
    """
    Score cosinus littéral pour des FAQ précises (fusion avec char_index).

    Même normalisation que search() : norme stockée bornée à [0.5×, 2×] de la
    vraie norme, scores bornés à [0, 1].

    Returns:
        dict {faq_id: score} — les IDs absents de l'index sont ignorés.
    """
    out = {}
    fid_list = [int(f) for f in faq_ids]
    if not fid_list:
        return out
    idx = get_index()
    if idx["matrix"] is None or user_norm == 0:
        return out

    q = np.asarray(user_vec, dtype=np.float32)
    n_features = idx["matrix"].shape[1]
    if q.size < n_features:
        q = np.pad(q, (0, n_features - q.size))
    elif q.size > n_features:
        q = q[:n_features]
        user_norm = float(np.linalg.norm(q)) or user_norm

    rows, ids = [], []
    for fid in fid_list:
        row = idx["row_of"].get(fid)
        if row is not None:
            rows.append(row)
            ids.append(fid)
    if not rows:
        return out

    dots = np.asarray(idx["matrix"][rows] @ q).ravel()
    true_n = idx["true_norms"][rows]
    stored = idx["norms"][rows]
    eff = np.clip(stored, true_n * np.float32(0.5), true_n * np.float32(2.0))
    denom = np.where(true_n > 0, eff, stored) * np.float32(user_norm)
    with np.errstate(divide="ignore", invalid="ignore"):
        scores = np.where(denom > 0, dots / denom, 0.0)
    scores = np.clip(scores, 0.0, 1.0)
    for fid, sc in zip(ids, scores):
        out[fid] = float(sc)
    return out


def search(user_vec, user_norm, top_k=3):
    """
    Recherche les FAQs les plus similaires.

    Args:
        user_vec: vecteur TF-IDF dense de la question (numpy array)
        user_norm: norme L2 du vecteur
        top_k: nombre de résultats

    Returns:
        list[(faq_id, score)] triée par score décroissant (scores > 0).
    """
    idx = get_index()
    if idx["matrix"] is None or user_norm == 0:
        return []

    q = np.asarray(user_vec, dtype=np.float32)
    n_features = idx["matrix"].shape[1]
    if q.size < n_features:
        # Le vecteur requête peut être plus court (vocabulaire plus petit).
        q = np.pad(q, (0, n_features - q.size))
    elif q.size > n_features:
        # …ou plus long : l'index ne couvre que les indices réellement présents
        # dans les vecteurs stockés (le vocabulaire complet fait 4 542 entrées).
        # On recalcule la norme sur la partie conservée pour rester un cosinus.
        q = q[:n_features]
        user_norm = float(np.linalg.norm(q)) or user_norm

    dots = idx["matrix"] @ q
    # Garde-fou : la norme stockée sert de dénominateur cosinus. Si elle a été
    # corrompue (ex. un feedback qui l'a écrasée à 1.0 alors que la vraie norme
    # vaut ~11.7), le score serait surévalué puis borné à 1.0 et cette FAQ
    # remporterait n'importe quelle question. On limite la norme utilisée à
    # [0.5×, 2×] de la vraie norme du vecteur : les ajustements de feedback
    # restent possibles, la corruption ne peut plus fabriquer un score de 1.0.
    true_norms = idx["true_norms"]
    stored = idx["norms"]
    eff_norm = np.clip(stored, true_norms * np.float32(0.5), true_norms * np.float32(2.0))
    denom = np.where(true_norms > 0, eff_norm, stored) * np.float32(user_norm)
    with np.errstate(divide="ignore", invalid="ignore"):
        scores = np.where(denom > 0, dots / denom, 0.0)
    scores = np.clip(scores, 0.0, 1.0)

    k = min(top_k, scores.size)
    top = np.argpartition(-scores, k - 1)[:k]
    top = top[np.argsort(-scores[top])]
    return [(int(idx["faq_ids"][i]), float(scores[i])) for i in top if scores[i] > 0]
