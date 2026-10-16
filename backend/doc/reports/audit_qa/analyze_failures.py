"""Analyse des échecs de l'audit : jumeaux vs vraies erreurs."""
import json
import os
import sys

import django

sys.path.insert(0, os.getcwd())  # exécuter depuis backend/
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from chatbot.vectorization import normalize_text  # noqa: E402

# Répertoire des JSONL : défaut = baseline, ou argv[1] (ex. …/after)
root = sys.argv[1] if len(sys.argv) > 1 else "doc/reports/audit_qa"

wrongs, blocked, empty = [], [], []
for i in range(4):
    with open(f"{root}/corpus_{i}_4.jsonl", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r["verdict"] == "mauvaise_affichee":
                wrongs.append(r)
            elif r["verdict"] == "rien_affiche":
                (blocked if r["hit1"] else empty).append(r)

twin = [r for r in wrongs
        if normalize_text(r["top"]["question"]) == normalize_text(r["expected"])]
real = [r for r in wrongs
        if normalize_text(r["top"]["question"]) != normalize_text(r["expected"])]
print(f"mauvaise_affichee={len(wrongs)} | jumeaux={len(twin)} | VRAIES erreurs={len(real)}")

print("\n--- 20 vraies erreurs ---")
for r in real[:20]:
    print(f"[{r['variant']}] {r['q'][:74]}")
    print(f"    attendu : {r['expected'][:68]}")
    print(f"    obtenu  : {r['top']['question'][:68]} ({r['top']['score']})")

print(f"\nrien_affiche hors top1 = {len(empty)} (attendue en tête mais rien affiché)")
for r in empty[:15]:
    print(f"  [{r['variant']}] {r['q'][:74]}")
    top = r.get('top') or {}
    print(f"      top obtenu : {top.get('question', '-')} ({top.get('score')})")

print("\n--- bloquées <0.68 (hit1) : 10 plus hautes scores ---")
blocked.sort(key=lambda r: -r["top"]["score"])
for r in blocked[:10]:
    print(f"  {r['top']['score']:.3f} [{r['variant']}] {r['q'][:70]}")
