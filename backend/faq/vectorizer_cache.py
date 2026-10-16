"""Utilitaires pour réinitialiser le cache TF-IDF (fichiers temporaires)."""

import tempfile
from pathlib import Path


def reset_vectorizer_files() -> None:
    """Supprime le flag, le verrou et le pickle du vectorizer."""
    tmp = Path(tempfile.gettempdir())
    for name in ('faq_vectorizer_done.flag', 'faq_vectorizer.lock', 'tfidf_vectorizer.pkl'):
        (tmp / name).unlink(missing_ok=True)


def rebuild_faq_vectors() -> int:
    """
    Réentraîne le vectorizer et recalcule tous les FAQVector.
    Recharge ensuite les deux index en mémoire (littéral + char) pour que
    la prochaine requête voie les nouveaux vecteurs sans redémarrage.
    Retourne le nombre de FAQs vectorisées.
    """
    from chatbot.vectorization import compute_and_store_vectors
    from faq.models import FAQ, FAQVector

    reset_vectorizer_files()
    compute_and_store_vectors()

    try:
        from chatbot import vector_index
        vector_index.reload()
    except Exception:
        pass
    try:
        from chatbot import char_index
        char_index.reload()
    except Exception:
        pass

    return FAQVector.objects.count()
