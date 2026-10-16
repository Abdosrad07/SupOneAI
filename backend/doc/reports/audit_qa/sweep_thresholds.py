"""Balayage des seuils THRESH_LOW / THRESH_MED sur la baseline de l'audit.

Pour chaque seuil T, compte parmi les requêtes auditées :
  - correct(T) : bonne FAQ en tête ET score >= T  → affichée à l'utilisateur
  - wrong(T)   : AUTRE FAQ en tête ET score >= T  → mauvaise réponse affichée
  - blocked    : bonne FAQ en tête mais score < T  → « précisez votre demande »
Écrit aussi le détail par variante pour le seuil retenu.
"""
import json

recs = []
for i in range(4):
    with open(f"doc/reports/audit_qa/corpus_{i}_4.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r["top"] is None:
                continue
            recs.append(r)

print(f"n = {len(recs)} requêtes avec au moins un résultat\n")
print("| THRESH_LOW | THRESH_MED | affichées correctes | mauvaises affichées | bloquées |")
print("|---|---|---|---|---|")
for low in (0.40, 0.45, 0.52):
    for med in (0.58, 0.60, 0.62, 0.64, 0.65, 0.66, 0.68, 0.70):
        correct = sum(1 for r in recs if r["hit1"] and r["top"]["score"] >= med)
        wrong = sum(1 for r in recs if not r["hit1"] and r["top"]["score"] >= med
                    and r["top"]["id"] != 0)
        blocked = sum(1 for r in recs if r["hit1"] and low <= r["top"]["score"] < med)
        print(f"| {low:.2f} | {med:.2f} | {correct} | {wrong} | {blocked} |")

# Détail du score des MAUVAISES réponses (pour choisir med sans les afficher)
wrong_scores = sorted(
    (r["top"]["score"] for r in recs
     if not r["hit1"] and r["top"]["id"] != 0), reverse=True)
n = len(wrong_scores)
print(f"\nScores des {n} tops non conformes : "
      f"max={wrong_scores[0]:.3f} p95={wrong_scores[int(n * .05)]:.3f} "
      f"med={wrong_scores[n // 2]:.3f}")
for t in (0.58, 0.62, 0.65, 0.68, 0.70, 0.72, 0.75):
    print(f"  mauvaises avec score >= {t:.2f} : "
          f"{sum(1 for s in wrong_scores if s >= t)}")

# Pareil pour les tops « conversationnel » (règles) affichés
conv = [r for r in recs if r["top"]["id"] == 0 and not r["hit1"]]
print(f"\ntops conversationnels (règles) hors FAQ attendue : {len(conv)}")
