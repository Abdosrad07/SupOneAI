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

from faq.models import FAQVector

logger = logging.getLogger(__name__)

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
    qs = FAQVector.objects.values_list("faq_id", "norm", "tfidf_vector")
    faq_ids, norms, rows = [], [], []
    for faq_id, norm, payload in qs.iterator():
        idx, vals = _row_from_payload(payload)
        if not idx:
            continue
        rows.append((idx, vals))
        faq_ids.append(faq_id)
        norms.append(float(norm or 0.0))

    if not rows:
        return {"matrix": None, "norms": np.zeros(0, dtype=np.float32),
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
    except Exception:
        logger.warning("[VectorIndex] refresh_row(%s) échoué, rechargement complet", faq_id, exc_info=True)
        reload()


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
    if q.size < idx["matrix"].shape[1]:
        q = np.pad(q, (0, idx["matrix"].shape[1] - q.size))

    dots = idx["matrix"] @ q
    denom = idx["norms"] * np.float32(user_norm)
    with np.errstate(divide="ignore", invalid="ignore"):
        scores = np.where(denom > 0, dots / denom, 0.0)
    scores = np.clip(scores, 0.0, 1.0)

    k = min(top_k, scores.size)
    top = np.argpartition(-scores, k - 1)[:k]
    top = top[np.argsort(-scores[top])]
    return [(int(idx["faq_ids"][i]), float(scores[i])) for i in top if scores[i] > 0]
