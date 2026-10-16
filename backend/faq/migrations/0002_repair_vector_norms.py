"""
Répare `FAQVector.norm` corrompue par l'ancien code de feedback.

L'ancien signal bornait la norme à [0.1, 1.0] (valeurs absolues), alors que
les normes TF-IDF réelles valent ~11.7 : le premier feedback positif sur une
FAQ écrasait sa norme à 1.0. Comme la norme est le dénominateur du cosinus,
la FAQ obtenait alors un score de 1.0 sur n'importe quelle question touchant
un de ses mots (ex. « Comment allez-vous ? » répondait à « Comment m'inscrire ? »).

Cette migration recalcule la norme depuis le vecteur stocké, uniquement pour
les lignes hors des bornes admissibles [0.5×, 2×] de la vraie norme — les
ajustements légitimes de feedback (×1.1 / ×0.9) sont donc conservés.

Idempotente : une seconde exécution ne modifie rien.
"""

from django.db import migrations


def _l2(payload):
    """Norme L2 du vecteur (dict creux {indice: poids} ou liste dense)."""
    if isinstance(payload, dict):
        values = payload.values()
    elif isinstance(payload, (list, tuple)):
        values = payload
    else:
        return 0.0
    total = 0.0
    for value in values:
        try:
            v = float(value)
        except (TypeError, ValueError):
            return 0.0
        total += v * v
    return total ** 0.5


def repair_vector_norms(apps, schema_editor):
    FAQVector = apps.get_model("faq", "FAQVector")
    rows = FAQVector.objects.values_list("pk", "norm", "tfidf_vector")
    repaired = []
    for pk, norm, payload in rows.iterator():
        true_norm = _l2(payload)
        if true_norm <= 0:
            continue
        stored = float(norm or 0.0)
        if stored < 0.5 * true_norm or stored > 2.0 * true_norm:
            repaired.append((pk, true_norm))
    for pk, true_norm in repaired:
        FAQVector.objects.filter(pk=pk).update(norm=true_norm)
    if repaired:
        print(f"[0002] {len(repaired)} norme(s) TF-IDF réparée(s)")


def noop(apps, schema_editor):
    """Réparation de données : rien à faire en arrière."""
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("faq", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(repair_vector_norms, noop),
    ]
