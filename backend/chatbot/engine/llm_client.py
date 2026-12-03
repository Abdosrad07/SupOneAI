"""
llm_client.py — Client Gemini API (REST, sans SDK).
Génération 3 — remplacement d'Ollama par Gemini Flash.

Interface publique (identique à l'ancienne version Ollama) :
    check_availability()              → dict
    generate(prompt, level, model)    → str
    generate_stream(prompt, level)    → Iterator[str]

Implémentation :
    Appels REST directs sur generativelanguage.googleapis.com via `requests`.
    Le SDK google-generativeai (~60 Mo importés au démarrage) n'est plus
    utilisé : sur le plan Render gratuit (512 Mo de RAM), il faisait déborder
    le worker au démarrage (OOM).

Variables d'environnement :
    GEMINI_API_KEY   (obligatoire)
    GEMINI_MODEL     (défaut : gemini-2.5-flash)
"""

from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Iterator

import requests

logger = logging.getLogger(__name__)

# -------------------------------------------------------------------
# Configuration
# -------------------------------------------------------------------
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL   = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

if not GEMINI_API_KEY:
    logger.warning("[llm_client] GEMINI_API_KEY non définie — le niveau LLM sera inactif.")

# -------------------------------------------------------------------
# Paramètres de génération — optimisés anti-hallucination
# (dictionnaires envoyés tels quels en JSON — camelCase REST)
# -------------------------------------------------------------------
_CONFIG_LLM = {
    "temperature":     0.15,
    "maxOutputTokens": 300,
    "topP":            0.80,
    "topK":            20,
    "candidateCount":  1,
}

_CONFIG_DIRECT = {
    "temperature":     0.1,
    "maxOutputTokens": 150,
    "topP":            0.85,
    "topK":            15,
    "candidateCount":  1,
}

_LEVEL_CONFIGS = {
    "llm":    _CONFIG_LLM,
    "direct": _CONFIG_DIRECT,
}

# -------------------------------------------------------------------
# Safety settings — bloquer le contenu non pertinent
# -------------------------------------------------------------------
_SAFETY_SETTINGS = [
    {"category": "HARM_CATEGORY_HARASSMENT",      "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
    {"category": "HARM_CATEGORY_HATE_SPEECH",     "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
]

# -------------------------------------------------------------------
# Message système — identique à prompt_builder._SYSTEM_MESSAGE
# Gemini accepte un system_instruction séparé du prompt utilisateur.
# -------------------------------------------------------------------
_SYSTEM_INSTRUCTION = (
    "Tu es SUP'ONE, l'assistant officiel de SUP'PTIC, "
    "l'École Supérieure des Postes et Télécommunications du Cameroun.\n\n"
    "RÈGLES ABSOLUES (jamais enfreintes) :\n"
    "1. Tu réponds UNIQUEMENT en français.\n"
    "2. Tu te bases EXCLUSIVEMENT sur le [CONTEXTE] fourni.\n"
    "3. SI l'information n'est PAS dans le [CONTEXTE], tu réponds EXACTEMENT : "
    "\"Je n'ai pas cette information dans ma base. Contactez le secrétariat de SUP'PTIC.\"\n"
    "4. Tu ne fabriques JAMAIS d'information. Pas d'invention, pas de supposition.\n"
    "5. Tes réponses sont courtes : 1 à 3 phrases maximum.\n"
    "6. Tu ne donnes JAMAIS de conseils médicaux, juridiques ou financiers.\n"
    "7. Tu ne réponds qu'aux questions en rapport avec SUP'PTIC.\n"
    "8. Si la question est hors sujet, tu réponds : "
    "\"Cette question ne concerne pas SUP'PTIC. Je suis spécialisé dans les informations de l'école.\"\n"
    "9. Tu ne répètes JAMAIS la question de l'utilisateur.\n"
    "10. Tu n'utilises JAMAIS de formules comme \"D'après mes informations\" ou \"Il semble que\"."
)

# -------------------------------------------------------------------
# Construction de la charge utile REST
# -------------------------------------------------------------------
def _build_payload(prompt: str, level: str) -> dict:
    """Payload JSON pour generateContent (REST v1beta)."""
    return {
        "contents": [
            {"role": "user", "parts": [{"text": prompt}]},
        ],
        "systemInstruction": {"parts": [{"text": _SYSTEM_INSTRUCTION}]},
        "generationConfig": dict(_LEVEL_CONFIGS.get(level, _CONFIG_LLM)),
        "safetySettings": _SAFETY_SETTINGS,
    }


def _raise_for_api_error(resp: "requests.Response") -> None:
    """Traduit une erreur REST Gemini en exception typée (circuit-breaker)."""
    try:
        detail = resp.json().get("error", {}).get("message", resp.text)
    except (ValueError, AttributeError):
        detail = resp.text[:300]

    if resp.status_code == 429:
        _record_failure()
        logger.error("[llm_client] Quota Gemini dépassé : %s", detail)
        raise RuntimeError(f"[llm_client] Quota API Gemini dépassé : {detail}")
    if resp.status_code == 400:
        logger.error("[llm_client] Paramètre invalide Gemini : %s", detail)
        raise RuntimeError(f"[llm_client] Paramètre invalide : {detail}")
    _record_failure()
    logger.error("[llm_client] Erreur API Gemini (HTTP %d) : %s", resp.status_code, detail)
    raise RuntimeError(f"[llm_client] Erreur Gemini (HTTP {resp.status_code}) : {detail}")


# -------------------------------------------------------------------
# Circuit-breaker léger (identique à l'ancienne version Ollama)
# -------------------------------------------------------------------
_cb_failures   = 0
_cb_open_until = 0.0
_CB_THRESHOLD  = 3
_CB_RESET_S    = 30


def _check_circuit() -> None:
    if _cb_failures >= _CB_THRESHOLD and time.time() < _cb_open_until:
        remaining = int(_cb_open_until - time.time())
        raise RuntimeError(
            f"[llm_client] Circuit-breaker ouvert — Gemini en erreur. "
            f"Nouvelle tentative dans {remaining}s."
        )


def _record_success() -> None:
    global _cb_failures
    _cb_failures = 0


def _record_failure() -> None:
    global _cb_failures, _cb_open_until
    _cb_failures += 1
    if _cb_failures >= _CB_THRESHOLD:
        _cb_open_until = time.time() + _CB_RESET_S
        logger.warning("[llm_client] Circuit-breaker ouvert après %d échecs.", _cb_failures)


# -------------------------------------------------------------------
# Extraction du texte brut depuis la réponse Gemini (JSON REST)
# -------------------------------------------------------------------
def _extract_text(data: dict) -> str:
    """Extrait le texte d'une réponse generateContent (gère les cas de blocage)."""
    candidates = data.get("candidates") or []
    if candidates:
        parts = (candidates[0].get("content") or {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts).strip()
        if text:
            return text
        finish = candidates[0].get("finishReason", "UNKNOWN")
    else:
        finish = "NO_CANDIDATE"
    # Réponse bloquée par les filtres de sécurité Gemini
    logger.warning("[llm_client] Réponse Gemini bloquée (finish_reason=%s).", finish)
    return "Je n'ai pas cette information dans ma base. Contactez le secrétariat de SUP'PTIC."


# -------------------------------------------------------------------
# Cache de disponibilité — évite list_models() à chaque requête
# -------------------------------------------------------------------
_avail_cache: dict[str, object] = {"result": None, "expires": 0.0}
_AVAIL_TTL_S = 300  # 5 minutes


# -------------------------------------------------------------------
# Génération complète (non streamée)
# -------------------------------------------------------------------
def generate(
    prompt: str,
    level:  str = "llm",
    model:  str = GEMINI_MODEL,
) -> str:
    """
    Génère une réponse complète via l'API Gemini.

    Args:
        prompt : prompt construit par build_prompt() — contient déjà
                 le [CONTEXTE] FAISS et la question de l'étudiant.
        level  : 'llm' ou 'direct' — détermine les paramètres de génération.
        model  : modèle Gemini à utiliser.

    Returns:
        Texte de la réponse nettoyé.
    """
    if not GEMINI_API_KEY:
        raise RuntimeError("[llm_client] GEMINI_API_KEY non définie.")

    _check_circuit()

    try:
        resp = requests.post(
            f"{_API_BASE}/{model}:generateContent",
            params={"key": GEMINI_API_KEY},
            json=_build_payload(prompt, level),
            timeout=30,
        )
        if resp.status_code != 200:
            _raise_for_api_error(resp)
        data = resp.json()
        _record_success()
        logger.info("[llm_client] generate() OK — model=%s level=%s", model, level)
        return _extract_text(data)

    except RuntimeError:
        raise
    except Exception as exc:
        _record_failure()
        logger.error("[llm_client] Erreur inattendue : %s", exc)
        raise


# -------------------------------------------------------------------
# Génération streamée token par token
# -------------------------------------------------------------------
def generate_stream(
    prompt: str,
    level:  str = "llm",
    model:  str = GEMINI_MODEL,
) -> Iterator[str]:
    """
    Génère une réponse Gemini en streaming.
    Yield chaque chunk de texte au fur et à mesure.

    Utilisé par rag_pipeline.ask_stream() pour le niveau LLM.
    Chaque chunk est retransmis au frontend via SSE (views.py).
    """
    if not GEMINI_API_KEY:
        raise RuntimeError("[llm_client] GEMINI_API_KEY non définie.")

    _check_circuit()

    try:
        resp = requests.post(
            f"{_API_BASE}/{model}:streamGenerateContent",
            params={"key": GEMINI_API_KEY, "alt": "sse"},
            json=_build_payload(prompt, level),
            stream=True,
            timeout=30,
        )
        if resp.status_code != 200:
            _raise_for_api_error(resp)
        _record_success()
        logger.info("[llm_client] generate_stream() démarré — model=%s level=%s", model, level)

        for raw in resp.iter_lines(decode_unicode=True):
            if not raw or not raw.startswith("data:"):
                continue
            payload = raw[5:].strip()
            if not payload or payload == "[DONE]":
                continue
            try:
                data = json.loads(payload)
            except ValueError:
                continue
            candidates = data.get("candidates") or []
            if not candidates:
                continue
            parts = (candidates[0].get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts)
            if text:
                yield text

    except RuntimeError:
        raise
    except Exception as exc:
        _record_failure()
        logger.error("[llm_client] Erreur inattendue (stream) : %s", exc)
        raise


# -------------------------------------------------------------------
# Health check — ping l'API Gemini avec la clé configurée
# Résultat mis en cache 5 min pour éviter list_models() à chaque requête.
# -------------------------------------------------------------------
def check_availability(model: str = GEMINI_MODEL) -> dict:
    """
    Vérifie que la clé Gemini est valide et que le modèle est accessible.
    Résultat mis en cache pendant 5 minutes pour éviter les appels réseau répétés.
    """
    now = time.time()

    # Cache hit
    if _avail_cache["result"] is not None and now < _avail_cache["expires"]:
        return _avail_cache["result"]

    result = {"available": False, "model": model, "error": None}

    if not GEMINI_API_KEY:
        result["error"] = "GEMINI_API_KEY non définie dans les variables d'environnement."
        return result

    try:
        resp = requests.get(
            _API_BASE,
            params={"key": GEMINI_API_KEY},
            timeout=15,
        )
        if resp.status_code == 400:
            result["error"] = "Clé API Gemini invalide. Vérifiez GEMINI_API_KEY."
        elif resp.status_code != 200:
            result["error"] = f"Erreur API Gemini (HTTP {resp.status_code})."
        else:
            available_models = [m.get("name", "") for m in resp.json().get("models", [])]
            model_found = any(model in m for m in available_models)

            if model_found:
                result["available"] = True
            else:
                result["error"] = (
                    f"Modèle '{model}' non trouvé. "
                    f"Modèles disponibles : {', '.join(available_models[:5])}…"
                )

    except Exception as exc:
        result["error"] = str(exc)

    # Mise en cache (même en cas d'erreur temporaire, pour éviter le flood)
    if result["available"]:
        _avail_cache["result"] = result
        _avail_cache["expires"] = now + _AVAIL_TTL_S
    else:
        # Cache les erreurs aussi pendant 60s pour éviter les retries immédiats
        _avail_cache["result"] = result
        _avail_cache["expires"] = now + 60

    return result


# -------------------------------------------------------------------
# Test rapide (python llm_client.py)
# -------------------------------------------------------------------
if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

    print("=== Test llm_client.py — Gemini API ===\n")

    status = check_availability()
    print(f"Disponibilité : {status}")

    if not status["available"]:
        print(f"\nERREUR : {status['error']}")
        print("Vérifiez que GEMINI_API_KEY est définie et valide.")
        sys.exit(1)

    # Test generate() — non streamé
    test_prompt = (
        "[CONTEXTE]\n"
        "[1] Admissions | e-supptic.cm\n"
        "Les frais de scolarité à SUP'PTIC s'élèvent à 500 000 FCFA par an, "
        "payables en deux tranches.\n\n"
        "Question : C'est combien pour s'inscrire ?\n"
        "Réponds uniquement à partir du [CONTEXTE], en français, de façon concise.\n"
    )

    print("\n--- generate() ---")
    t0 = time.time()
    try:
        answer = generate(test_prompt, level="llm")
        print(f"Réponse ({time.time() - t0:.2f}s) : {answer}")
    except Exception as e:
        print(f"ERREUR : {e}")
        sys.exit(1)

    # Test generate_stream() — streamé
    print("\n--- generate_stream() ---")
    t0 = time.time()
    try:
        print("Réponse : ", end="", flush=True)
        for token in generate_stream(test_prompt, level="llm"):
            print(token, end="", flush=True)
        print(f"\n({time.time() - t0:.2f}s)")
    except Exception as e:
        print(f"\nERREUR : {e}")
        sys.exit(1)
