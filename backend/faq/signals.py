"""
Signaux Django pour l'app FAQ.

Recalcule les poids et scores des vecteurs suite aux feedbacks utilisateurs.
Optimisé avec F() expressions pour éviter les race conditions et réduire les queries.
"""

import logging

from django.db import transaction
from django.db.models import F
from django.db.models.signals import post_save
from django.dispatch import receiver
from faq.models import FAQ, FAQVector, Feedback, l2_norm


def _refresh_index(faq_id):
    """Synchronise l'index en mémoire après modification d'un vecteur."""
    try:
        from chatbot.vector_index import refresh_row
        transaction.on_commit(lambda: refresh_row(faq_id))
    except Exception:
        logger.warning("Rafraîchissement index vecteurs échoué (FAQ #%s)", faq_id, exc_info=True)

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Feedback)
def update_faq_vector_on_feedback(sender, instance, created, **kwargs):
    """
    Signal : quand un feedback est créé, met à jour le poids du vecteur
    et réajuste le score de similarité basé sur la satisfaction.
    
    Optimisé :
    - Utilise F() expressions pour éviter les race conditions
    - Utilise transaction.on_commit() pour réduire la latence per-request
    - Réduit le nombre de queries DB de 4 à 2-3
    
    Args:
        sender: Le modèle Feedback
        instance: L'instance Feedback créée
        created: True si c'est une création, False si modification
    """
    if not created:
        return
    
    faq = instance.faq
    feedback_type = instance.feedback_type
    vector_id = None
    
    try:
        vector = FAQVector.objects.get(faq=faq)
        vector_id = vector.pk
    except FAQVector.DoesNotExist:
        logger.warning("Aucun vecteur trouvé pour FAQ #%s", faq.id)
        return

    # Calcul des ajustements (pas de DB query)
    updates = {}
    
    if feedback_type == 'positif':
        updates['popularity'] = F('popularity') + 1
    
    if feedback_type == 'negatif' and instance.score_similarite:
        # Réduire le score de 30% pour un feedback négatif
        Feedback.objects.filter(pk=instance.pk).update(
            score_similarite=instance.score_similarite * 0.7
        )
        logger.debug("Feedback #%s négatif : score réduit de 30%%", instance.id)
    
    # Ajuster le norm du vecteur.
    #
    # CORRECTION : les bornes étaient absolues (plafond 1.0 / plancher 0.1),
    # comme si les normes TF-IDF étaient toujours ≤ 1. Elles valent en réalité
    # ~11.7 (vecteurs non normalisés), donc LE PREMIER FEEDBACK POSITIF
    # écrasait la norme à 1.0. Le cosinus devient alors dot / (1.0 * |q|) : le
    # score est surévalué puis borné à 1.0, et une FAQ quelconque partageant un
    # mot courant remporte n'importe quelle question (ex. « Comment allez-vous ? »
    # répondait à « Comment m'inscrire ? » avec 1.0). On borne désormais la
    # variation autour de la VRAIE norme du vecteur : ×1.1 / ×0.9 restent
    # appliqués, mais jamais au-delà de [0.5×, 2×] de la norme réelle.
    if vector_id is not None:
        true_norm = l2_norm(vector.tfidf_vector)
        new_norm = vector.norm
        if true_norm > 0:
            if feedback_type == 'positif':
                new_norm = min(vector.norm * 1.1, true_norm * 2.0)
            elif feedback_type == 'negatif':
                new_norm = max(vector.norm * 0.9, true_norm * 0.5)

        if new_norm != vector.norm:
            FAQVector.objects.filter(pk=vector_id).update(norm=new_norm)
            _refresh_index(faq.pk)

    # Appliquer les updates de popularité en une seule query
    if updates:
        FAQ.objects.filter(pk=faq.pk).update(**updates)

    logger.debug(
        "FAQ #%s mise à jour: feedback=%s, norm ajusté",
        faq.id, feedback_type,
    )
