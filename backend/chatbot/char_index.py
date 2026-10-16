"""
Index TF-IDF n-grammes de CARACTÈRES (char_wb 3-5) sur les questions FAQ.

Pourquoi : le TF-IDF mot-à-mot rate les fautes de frappe (« l'netrée ») et les
variantes morphologiques (« s'inscrit » vs « s'inscrire ») — mots absents du
vocabulaire, donc poids nul. Les n-grammes de caractères comparent l'ORTHOGRAPHE
des questions : « se passe l'netrée à sup ptic » reste très proche de « se passe
l'entrée à sup ptic ».

Usage : ce module ne remplace PAS le moteur littéral — `similarity._fuse_char_results`
fusionne les deux (score = max(littéral, char) par candidat), ce qui corrige les
mauvaises réponses affichées sans régresser (mesuré : 162/286 échecs corrigés,
0/400 régressions sur l'audit).

Chargement : lazy, une fois par process (~1,5 s, ~20 Mo de matrice creuse),
identique à `chatbot.vector_index`.
"""

import logging
import threading

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from chatbot.vectorization import normalize_text

logger = logging.getLogger(__name__)

# FAQ de catégorie « conversationnel » exclues (même règle que vector_index).
CONVERSATIONAL_CATEGORY = "conversationnel"

_lock = threading.Lock()
_index = None  # {"vectorizer", "matrix", "faq_ids"}


def _build():
    from faq.models import FAQ

    faqs = list(
        FAQ.objects.filter(is_active=True)
        .exclude(category__name__iexact=CONVERSATIONAL_CATEGORY)
        .order_by("id")
        .values_list("id", "question")
    )
    if not faqs:
        # Corpus vide : on ne met PAS en cache (permet un rebuild différé).
        return {"vectorizer": None, "matrix": None,
                "faq_ids": np.zeros(0, dtype=np.int64)}

    import time
    t0 = time.time()
    vec = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(3, 5),
        norm="l2",
        preprocessor=normalize_text,
        min_df=1,
    )
    matrix = vec.fit_transform([normalize_text(q) for _, q in faqs])
    logger.info(
        "[CharIndex] index chargé : %d FAQs, %d n-grammes en %.1fs",
        len(faqs), matrix.shape[1], time.time() - t0,
    )
    return {
        "vectorizer": vec,
        "matrix": matrix,
        "faq_ids": np.asarray([f[0] for f in faqs], dtype=np.int64),
    }


def get_index():
    """Index en mémoire (chargé au premier appel)."""
    global _index
    if _index is None:
        with _lock:
            if _index is None:
                built = _build()
                if built["matrix"] is not None:
                    _index = built
                return built
    return _index


def reload():
    """Reconstruit l'index (après rebuild_vectors / import de FAQ)."""
    global _index
    with _lock:
        _index = _build()
    logger.info("[CharIndex] index reconstruit (%d FAQs)",
                int(_index["faq_ids"].size))


def search(query_text, top_k=5):
    """
    Recherche les questions les plus proches orthographiquement.

    Returns:
        list[(faq_id, score)] triée par score décroissant (score > 0).
    """
    idx = get_index()
    matrix = idx["matrix"]
    if matrix is None or not query_text:
        return []

    q = idx["vectorizer"].transform([normalize_text(query_text)])
    if q.nnz == 0:
        return []
    scores = matrix @ q.toarray().ravel()
    if scores.size == 0 or scores.max() <= 0:
        return []

    k = min(top_k, scores.size)
    # top-k par argpartition puis tri (plus rapide qu'un argsort complet)
    top = np.argpartition(-scores, k - 1)[:k]
    top = top[np.argsort(-scores[top])]
    ids = idx["faq_ids"]
    return [(int(ids[i]), float(scores[i])) for i in top if scores[i] > 0]
