#!/usr/bin/env python3
"""Point d'entrée production (Railway, Render, VPS) : migrations, static, Gunicorn."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent


def run_manage(*args: str) -> None:
    subprocess.run([sys.executable, "manage.py", *args], cwd=BACKEND, check=True)


def maybe_bootstrap() -> None:
    if os.environ.get("RUN_BOOTSTRAP", "").strip() != "1":
        return
    run_manage("setup_demo")
    if os.environ.get("SKIP_GEN3", "").strip() == "1":
        return
    subprocess.run(
        [sys.executable, "manage.py", "setup_gen3", "--allow-download"],
        cwd=BACKEND,
        check=True,
    )


def maybe_seed_faq() -> None:
    """Amorce la base avec le jeu FAQ complet quand elle est vide.

    Utile pour un hébergement neuf (ou sans base persistante) : sans cela
    l'API répondrait `phase1: empty` et l'application mobile n'aurait aucune
    réponse à proposer. Activé par SEED_FAQ=1.
    """
    if os.environ.get("SEED_FAQ", "").strip() != "1":
        return

    probe = subprocess.run(
        [
            sys.executable,
            "manage.py",
            "shell",
            "-c",
            "from faq.models import FAQ; print(FAQ.objects.count())",
        ],
        cwd=BACKEND,
        check=True,
        capture_output=True,
        text=True,
    )
    lines = [line.strip() for line in probe.stdout.splitlines() if line.strip()]
    count = lines[-1] if lines else "0"
    if count.isdigit() and int(count) > 0:
        print(f"[start] base FAQ déjà amorcée ({count} entrées)")
        return

    print("[start] base vide → import des FAQ et calcul des vecteurs TF-IDF")
    run_manage("import_faq_json", "--skip-rag")


def main() -> None:
    run_manage("migrate")
    run_manage("collectstatic", "--noinput")
    maybe_seed_faq()
    maybe_bootstrap()

    port = os.environ.get("PORT", "8000")
    workers = os.environ.get("WEB_CONCURRENCY", "2")
    timeout = os.environ.get("GUNICORN_TIMEOUT", "120")

    # Gunicorn doit tourner depuis backend/ : `config.wsgi` et les apps
    # (faq, chatbot, users) ne sont importables que depuis ce dossier. Sans ce
    # chdir, `python backend/scripts/start_production.py` lancé depuis la racine
    # échoue avec « No module named 'users' ».
    os.chdir(BACKEND)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

    # Passage par sys.executable -m gunicorn : le binaire gunicorn du venv
    # n'est pas forcément dans le PATH selon l'environnement d'exécution.
    os.execvp(
        sys.executable,
        [
            sys.executable,
            "-m",
            "gunicorn",
            "--chdir",
            str(BACKEND),
            "config.wsgi:application",
            "--bind",
            f"0.0.0.0:{port}",
            "--workers",
            workers,
            "--timeout",
            timeout,
            "--access-logfile",
            "-",
            "--error-logfile",
            "-",
        ],
    )


if __name__ == "__main__":
    main()
