#!/usr/bin/env python3
"""Compacte les FAQVector : dense (4600 floats) -> creux {index: poids}.

Exécution unique. Idempotent : les lignes déjà creuses sont ignorées.
"""
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ["DEBUG"] = "True"

import django  # noqa: E402

django.setup()

import numpy as np  # noqa: E402

from faq.models import FAQVector  # noqa: E402

batch = []
converted = skipped = 0
for pk, payload in FAQVector.objects.values_list("pk", "tfidf_vector").iterator():
    if isinstance(payload, dict):
        skipped += 1
        continue
    arr = np.asarray(payload, dtype=np.float32)
    nz = np.nonzero(arr)[0]
    sparse = {int(i): float(arr[i]) for i in nz}
    batch.append(FAQVector(pk=pk, tfidf_vector=sparse))
    if len(batch) >= 1000:
        FAQVector.objects.bulk_update(batch, ["tfidf_vector"])
        converted += len(batch)
        print(f"  {converted} compactées…", flush=True)
        batch = []

if batch:
    FAQVector.objects.bulk_update(batch, ["tfidf_vector"])
    converted += len(batch)

print(f"Terminé : {converted} compactées, {skipped} déjà creuses.")
