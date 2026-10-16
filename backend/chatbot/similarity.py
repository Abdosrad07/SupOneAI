"""
Module de recherche FAQ - VERSION SIMPLIFIÉE v2.1 (CORRIGÉE)
Conçu pour 6500+ FAQs avec 1GB RAM (Railway: 1 worker, 2 threads)

ARCHITECTURE SIMPLIFIÉE (3 NIVEAUX):
═══════════════════════════════════════════════════════════════════════

NIVEAU 0: RÈGLES CONVERSATIONNELLES (JSON externe)
    Pattern matching simple, AVANT vectorisation
    Règles chargées depuis conversational_rules.json
    Performance: <5ms, RAM: 0 MB
    Résout: ~30% des requêtes

NIVEAU 1: CATÉGORIES PAR POPULARITÉ + CACHE
    Traite catégories par ordre de popularité décroissante
    1 catégorie à la fois (économise RAM)
    Cache: dernière catégorie avec meilleur score
    Commence par cache, puis catégories populaires
    Stop dès que score d'une catégorie = 0 (plus rien à trouver)
    Performance: <2s, RAM: 40-60 MB
    Résout: ~60% des requêtes

NIVEAU 2: FALLBACK GLOBAL
    Si aucune catégorie n'a donné de résultat
    Scan toutes catégories (batch de 3)
    Performance: <5s, RAM: 60-80 MB
    Résout: ~10% des requêtes

═══════════════════════════════════════════════════════════════════════
"""

import logging
import re
import numpy as np
import json
from pathlib import Path
from django.db import models
from django.db.models import Count, Sum
from faq.models import FAQ, FAQVector, Category
from chatbot.vectorization import compute_tfidf_vector, normalize_text
from chatbot.vector_index import refresh_row as _refresh_index_row
from typing import List, Dict, Tuple, Optional

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════
# CONFIGURATION GLOBALE
# ═══════════════════════════════════════════════════════════════════════

# Chemin du fichier JSON des règles conversationnelles
RULES_JSON_PATH = Path(__file__).parent.parent / 'data' / 'json' / 'conversational_rules.json'

# Seuil pour considérer un score comme bon
GOOD_SCORE_THRESHOLD = 0.7

# Cache global: dernière catégorie avec meilleur score
_CATEGORY_CACHE = {
    'category_id': None,
    'category_name': None,
    'last_score': 0.0
}


# ═══════════════════════════════════════════════════════════════════════
# CHARGEMENT RÈGLES CONVERSATIONNELLES
# ═══════════════════════════════════════════════════════════════════════

def load_conversational_rules():
    """
    Charger les règles conversationnelles depuis le fichier JSON.
    Gère les formats Liste [] et Dictionnaire {"conversational_rules": []}.
    
    Returns:
        list: Liste de règles
    """
    try:
        if RULES_JSON_PATH.exists():
            with open(RULES_JSON_PATH, 'r', encoding='utf-8-sig') as f:
                data = json.load(f)
                # CORRECTION: Vérifier si data est une liste ou un dictionnaire
                if isinstance(data, list):
                    return data
                return data.get('conversational_rules', [])
        else:
            logger.warning("Fichier de règles non trouvé: %s", RULES_JSON_PATH)
            return []
    except Exception as e:
        logger.warning("Erreur chargement règles: %s", e)
        return []


# Charger les règles au démarrage du module
CONVERSATIONAL_RULES = load_conversational_rules()


# ═══════════════════════════════════════════════════════════════════════
# UTILITAIRES
# ═══════════════════════════════════════════════════════════════════════

def vector_index_search(user_vec: np.ndarray, user_norm: float, top_k: int = 3,
                        category_id: Optional[int] = None) -> List[Tuple[int, float]]:
    """Recherche via l'index creux en mémoire (chatbot.vector_index)."""
    from chatbot import vector_index

    hits = vector_index.search(user_vec, user_norm, top_k=top_k)
    if not category_id:
        return hits

    # Filtre par catégorie (l'index couvre toutes les FAQs actives)
    active_ids = set(
        FAQ.objects.filter(category_id=category_id, is_active=True).values_list('id', flat=True)
    )
    return [(faq_id, score) for faq_id, score in hits if faq_id in active_ids]


def compute_similarity_batch(user_vec: np.ndarray, 
                             user_norm: float,
                             faq_vectors: List) -> List[Tuple[FAQ, float]]:
    """
    Calculer les similarités cosinus pour un batch de FAQVectors.
    """
    if not faq_vectors or user_norm == 0:
        return []
    
    # Construire matrice de vecteurs FAQ
    faqs = []
    norms = []
    vectors = []
    
    for faq_vec in faq_vectors:
        faqs.append(faq_vec.faq)
        norms.append(faq_vec.norm)
        vectors.append(faq_vec.tfidf_vector)
    
    # Conversion en numpy arrays (float32 pour économiser RAM)
    faq_matrix = np.array(vectors, dtype=np.float32)
    faq_norms = np.array(norms, dtype=np.float32)
    user_vec_f32 = user_vec.astype(np.float32)
    
    # Calcul vectorisé des similarités cosinus
    dot_products = faq_matrix @ user_vec_f32
    scores = dot_products / (faq_norms * user_norm)
    scores = np.clip(scores, 0.0, 1.0)
    
    # Créer liste de résultats
    results = [(faqs[i], float(scores[i])) for i in range(len(faqs))]
    
    # Trier par score décroissant
    results.sort(key=lambda x: x[1], reverse=True)
    
    # Libérer mémoire explicitement
    del faq_matrix, faq_norms, vectors, scores, dot_products
    
    return results


# ═══════════════════════════════════════════════════════════════════════
# NIVEAU 0: RÈGLES CONVERSATIONNELLES
# ═══════════════════════════════════════════════════════════════════════

# Un motif conversationnel n'a le droit de répondre seul que s'il couvre au
# moins la moitié des mots de la question. Sans ce garde-fou, « bonjour »
# avalait « bonjour, comment m'inscrire ? » et renvoyait un salut au lieu de
# la vraie réponse (le niveau 0 passe avant la recherche TF-IDF).
RULE_MIN_COVERAGE = 0.5

# Intents « politesse » : leurs motifs sont retirés de la question avant la
# vectorisation, pour que « bonjour, comment m'inscrire ? » soit recherché
# comme « comment m'inscrire ? » et non comme « bonjour ».
SOCIAL_INTENTS = {'salutation', 'remerciement', 'au_revoir'}

# Seuil « correspondance solide » aligné sur THRESH_MED du front (0.68) :
# en dessous, un résultat TF-IDF obtenu sur une question émondée d'une
# politesse n'est pas assez sûr pour évincer la réponse de politesse.
STRONG_MATCH_SCORE = 0.68

_TOKEN_RE = re.compile(r"[a-z0-9à-ÿ]+")


def _words(text: str) -> List[str]:
    """Mots d'un texte (minuscules, sans ponctuation)."""
    return _TOKEN_RE.findall(text.lower())


def _phrase_in(text: str, phrase: str) -> bool:
    """Vrai si `phrase` apparaît dans `text` COMME MOTS ENTIERS.

    Le test naïf `phrase in text` faisait matcher le motif « cc » dans
    « d'accès » (normalisé « d acces »), « hi » dans « internships » ou
    « ty » dans « typique » : une question tout à fait légitime se voyait
    alors répondre un salut (audit : 31 détournements de règles).

    Le garde-fou `phrase in text` est conservé en pré-filtre : la regex
    (coûteuse) n'est construite que pour les motifs réellement présents.
    """
    if phrase not in text:
        return False
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text) is not None


# Formules de remplissage retirées de la requête AVANT vectorisation.
# Vérifié sur le corpus (11 262 FAQ) : aucune de ces formes n'y apparaît
# normalisée → leur retrait ne peut pas faire décoter une vraie question.
# Elles ne servent qu'à diluer le vecteur : « j'ai une question : les frais »
# passait sous le seuil (0.61 → 0.51) là où « les frais » obtenait 0.61.
FILLER_PHRASES = (
    "j ai une question",
    "je voudrais bien savoir",
    "je me demandais",
    "peux tu m expliquer",
    "peux tu expliquer",
    "peux tu me dire",
    "peut tu m expliquer",
    "dis moi",
    "dites moi",
    "je te prie de me dire",
    "stp",
    "svp",
    "s il vous plait",
    "s il te plait",
)

_FILLER_RES = None


def _filler_res():
    """Regex précompilés des fillers (séparateurs acceptés : espace, -, ')."""
    global _FILLER_RES
    if _FILLER_RES is None:
        _FILLER_RES = [
            re.compile(r"(?<!\w)" + r"[-'’\s]+".join(re.escape(w) for w in f.split())
                       + r"(?!\w)")
            for f in FILLER_PHRASES
        ]
    return _FILLER_RES


def _rule_patterns(rule: dict) -> List[str]:
    """
    Patterns d'une règle : 'patterns', 'exemples' et/ou la 'question' elle-même.
    Construit une NOUVELLE liste — l'ancien code faisait `.append()` sur la
    liste du rule, qui grossissait à chaque appel de requête.
    """
    patterns = rule.get('patterns') or rule.get('exemples') or []
    if not isinstance(patterns, (list, tuple)):
        patterns = []
    main_q = rule.get('question')
    out = [p for p in patterns if isinstance(p, str)]
    if isinstance(main_q, str) and main_q:
        out.append(main_q)
    return out


def _rule_response(rule: dict) -> str:
    """Réponse d'une règle : 'response', 'reponse_enrichie' ou 'responses[0]'."""
    responses = rule.get('responses') or []
    return (rule.get('response') or
            rule.get('reponse_enrichie') or
            (responses[0] if isinstance(responses, list) and responses else '') or
            '')


def _strip_social_noise(question: str) -> Tuple[str, bool]:
    """
    Retire les politesses (« bonjour », « merci », « au revoir »…) de la question
    pour que la vectorisation porte sur la VRAIE demande.

    Sans cela, « bonjour, comment m'inscrire ? » vectorisait surtout « bonjour »
    et la FAQ « Bonjour » volait la réponse.

    Returns:
        (texte, True si une politesse a été retirée)
    """
    text = normalize_text(question)
    stripped = False
    for rule in CONVERSATIONAL_RULES:
        intent = rule.get('intent') or rule.get('id') or ''
        if intent not in SOCIAL_INTENTS:
            continue
        for pattern in _rule_patterns(rule):
            norm = normalize_text(pattern).strip()
            if norm and _phrase_in(text, norm):
                m = re.search(r"(?<!\w)" + re.escape(norm) + r"(?!\w)", text)
                text = text[:m.start()] + ' ' + text[m.end():]
                stripped = True
    # Formules de remplissage (« j'ai une question : … ») : elles n'apportent
    # que du bruit au vecteur TF-IDF — voir FILLER_PHRASES.
    for rx in _filler_res():
        new_text, n_sub = rx.subn(' ', text)
        if n_sub:
            text = new_text
            stripped = True
    text = ' '.join(text.split())
    if len(_words(text)) < 2:
        return question, False
    return text, stripped


def _is_bare_politeness(question: str, remainder: str) -> bool:
    """
    Vrai si, après retrait des politesses, il ne reste qu'un bout de phrase
    court et sans point d'interrogation : « merci pour votre aide » → réponse
    de politesse ; « bonjour je veux m'inscrire » (4 mots) ou « frais ? » →
    la question part en recherche FAQ.
    """
    return '?' not in question and len(_words(remainder)) <= 3


def match_conversational_rule(question: str,
                              min_coverage: Optional[float] = RULE_MIN_COVERAGE) -> Optional[str]:
    """
    NIVEAU 0 : matcher une question contre les règles conversationnelles.
    Supporte les formats de clés: intent/patterns/response ET question/exemples/reponse_enrichie.

    Args:
        question: question utilisateur.
        min_coverage:
            - `RULE_MIN_COVERAGE` (défaut) : le motif doit couvrir au moins la
              moitié des mots de la question. « Bonjour » matche « Bonjour »,
              mais pas « Bonjour, comment m'inscrire ? » → la question part
              alors en recherche TF-IDF.
            - `None` : match tolérant (tout motif présent), utilisé en DERNIER
              RECOURS quand la FAQ n'a rien trouvé de pertinent — mieux vaut
              un « Avec plaisir ! » qu'un « je n'ai pas trouvé ».
    """
    question_lower = normalize_text(question)   # bas de casse, sans accents, apostrophes → espaces
    question_words = _words(question_lower)
    if not question_words:
        return None

    best = None  # (couverture, réponse, intent, motif)

    for rule in CONVERSATIONAL_RULES:
        intent = rule.get('intent') or rule.get('id') or 'unknown'
        patterns = _rule_patterns(rule)
        response = _rule_response(rule)
        if not patterns or not response:
            continue

        for pattern in patterns:
            # Comparaison INSensible aux accents/apostrophes : « comment ca va »
            # doit matcher « comment ça va » (les utilisateurs tapent souvent
            # sans accents sur mobile)… mais uniquement sur des MOTS ENTIERS :
            # « cc » ne doit pas matcher dans « d'accès » ni « hi » dans
            # « internships » (voir _phrase_in).
            pattern_norm = normalize_text(pattern).strip()
            if not pattern_norm or not _phrase_in(question_lower, pattern_norm):
                continue

            if min_coverage is None:
                coverage = 1.0
            else:
                n_pattern = len(_words(pattern_norm))
                coverage = min(1.0, n_pattern / len(question_words))
                if coverage < min_coverage:
                    continue

            if best is None or coverage > best[0]:
                best = (coverage, response, intent, pattern_norm)

    if best:
        coverage, response, intent, pattern = best
        logger.debug(
            f"[Similarity L0] RÈGLE '{intent}' (match: '{pattern}', "
            f"couverture: {coverage:.2f})"
        )
        return response

    return None


# ═══════════════════════════════════════════════════════════════════════
# NIVEAU 1: CATÉGORIES PAR POPULARITÉ + CACHE
# ═══════════════════════════════════════════════════════════════════════

def get_categories_by_popularity():
    """
    Récupérer les catégories triées par popularité décroissante.
    """
    categories = Category.objects.filter(active=True).annotate(
        total_popularity=Sum('faq__popularity'),
        faq_count=Count('faq', filter=models.Q(faq__is_active=True))
    ).filter(faq_count__gt=0).order_by('-total_popularity')
    
    return list(categories)


def search_in_category(category: Category, user_vec: np.ndarray, user_norm: float,
                      top_k: int = 3) -> Tuple[List[Tuple[FAQ, float]], float]:
    """
    Rechercher dans une catégorie spécifique (via l'index en mémoire).
    """
    hits = vector_index_search(user_vec, user_norm, top_k=top_k * 50, category_id=category.id)
    if not hits:
        return [], 0.0
    faq_map = FAQ.objects.in_bulk([h[0] for h in hits])
    results = [(faq_map[h[0]], h[1]) for h in hits if h[0] in faq_map]
    if not results:
        return [], 0.0
    best_score = results[0][1]
    return results[:top_k], best_score


def search_by_popularity_with_cache(user_vec: np.ndarray, user_norm: float,
                                    top_k: int = 3) -> Optional[List[Dict]]:
    """
    NIVEAU 1: Recherche via l'index en mémoire (remplace le scan catégories,
    qui relisait des milliers de vecteurs JSON denses à chaque requête).
    Conservée pour compatibilité avec l'architecture décrite dans la doc.
    """
    hits = vector_index_search(user_vec, user_norm, top_k)
    if not hits:
        return None
    faq_map = FAQ.objects.in_bulk([h[0] for h in hits])
    results = [{'faq': faq_map[h[0]], 'score': h[1]} for h in hits if h[0] in faq_map]
    return results or None


# ═══════════════════════════════════════════════════════════════════════
# NIVEAU 2: FALLBACK GLOBAL
# ═══════════════════════════════════════════════════════════════════════

def search_fallback_global(user_vec: np.ndarray, user_norm: float,
                          top_k: int = 3) -> List[Dict]:
    """
    NIVEAU 2: Fallback global via l'index en mémoire.
    """
    hits = vector_index_search(user_vec, user_norm, top_k)
    if not hits:
        return []
    faq_map = FAQ.objects.in_bulk([h[0] for h in hits])
    return [{'faq': faq_map[h[0]], 'score': h[1]} for h in hits if h[0] in faq_map]


# ═══════════════════════════════════════════════════════════════════════
# FONCTION PRINCIPALE
# ═══════════════════════════════════════════════════════════════════════

def _virtual_result(question: str, answer: str, category: str = 'conversationnel',
                    score: float = 1.0, popularity: int = 0) -> List[Dict]:
    """Résultat « virtuel » (hors base FAQ) : règles conversationnelles, repli système."""
    virtual_faq = type('VirtualFAQ', (), {
        'id': 0,
        'question': question,
        'answer': answer,
        'category': type('Category', (), {'name': category})(),
        'popularity': popularity,
    })()
    return [{'faq': virtual_faq, 'score': score}]


def _relaxed_rule_fallback(question: str) -> Optional[List[Dict]]:
    """
    Dernier recours : règle conversationnelle en mode tolérant (tout motif
    présent, sans exigence de couverture).

    Utilisé UNIQUEMENT quand la FAQ n'a rien trouvé d'assez bon : « merci pour
    votre aide » mérite un « Avec plaisir ! » plutôt qu'un « je n'ai pas trouvé
    d'information » — alors que « bonjour, comment m'inscrire ? », qui trouve
    une vraie réponse TF-IDF, ne passe jamais par ce chemin.
    """
    response = match_conversational_rule(question, min_coverage=None)
    if not response:
        return None
    logger.debug("[Similarity L0-bis] Règle tolérante en repli")
    return _virtual_result(question, response, score=1.0, popularity=999)


# Pool de candidats pour la fusion littéral × n-grammes de caractères.
# La mesure (audit) montre que la bonne FAQ est déjà dans le top-5 littéral
# dans 284/286 des échecs : un pool de 6 suffit à la faire entrer en jeu.
FUSION_POOL = 6


def _fuse_char_results(query_text: str, user_vec, user_norm: float,
                       results: List[Dict], top_k: int) -> List[Dict]:
    """
    Fusionne la recherche littérale (TF-IDF mot-à-mot) avec l'index de
    n-grammes de caractères (chatbot.char_index).

    Principe : score_final(candidat) = max(score_littéral, score_char),
    puis tri descendant et coupe à top_k.

    Bénéfice mesuré sur l'audit (67 572 requêtes de baseline) :
      - 162/286 « mauvaise réponse affichée » corrigées
      - 0/400 régression sur des cas pourtant corrects
    Les n-grammes rattrapent les fautes de frappe (« l'netrée ») et la
    morphologie (« s'inscrit » vs « s'inscrire »), que le TF-IDF mot-à-mot
    rate car le mot est hors vocabulaire (poids nul).

    Tolérance : un échec de l'index char (dépendance absente, base indispo-
    sible) ne doit JAMAIS casser la recherche littérale — on retourne les
    résultats inchangés.
    """
    try:
        from chatbot import char_index
        char_hits = char_index.search(query_text, top_k=FUSION_POOL)
        if not char_hits:
            return results

        pool = {}
        for r in results:
            pool[int(r['faq'].id)] = {'faq': r['faq'], 'score': r['score']}

        # Boost des candidats déjà présents (score = max des deux vues).
        for fid, cscore in char_hits:
            if fid in pool:
                pool[fid]['score'] = max(pool[fid]['score'], cscore)

        # Candidats proposés UNIQUEMENT par les n-grammes : on recalcule leur
        # score littéral pour comparer des cosinus du même espace.
        from faq.models import FAQ
        missing = [fid for fid, _ in char_hits if fid not in pool]
        if missing:
            lit_scores = _vector_index_score_ids(user_vec, user_norm, missing)
            faq_map = FAQ.objects.in_bulk(list(lit_scores))
            for fid, cscore in char_hits:
                if fid in pool or fid not in faq_map:
                    continue
                pool[fid] = {
                    'faq': faq_map[fid],
                    'score': max(cscore, lit_scores.get(fid, 0.0)),
                }

        if not pool:
            return results
        fused = sorted(pool.values(), key=lambda r: r['score'], reverse=True)
        return fused[:max(top_k, 1)]
    except Exception:
        # Repli gracieux : la recherche littérale reste fonctionnelle.
        logger.debug("[Similarity] fusion char indisponible", exc_info=True)
        return results


def _vector_index_score_ids(user_vec, user_norm, faq_ids):
    """Passe-plat vers vector_index.score_ids (import paresseux)."""
    from chatbot import vector_index
    return vector_index.score_ids(user_vec, user_norm, faq_ids)


def find_best_faq(question: str, top_k: int = 3, min_score: float = 0.0) -> List[Dict]:
    """
    Fonction principale de recherche FAQ.
    """
    logger.debug("=" * 70)
    logger.debug(f"[Similarity] RECHERCHE - '{question[:50]}...'")
    logger.debug("=" * 70)
    
    # NIVEAU 0: RÈGLES CONVERSATIONNELLES (couverture ≥ 50 % des mots)
    logger.debug("[Similarity L0] Vérification règles...")
    direct_response = match_conversational_rule(question)
    
    if direct_response:
        logger.debug("[Similarity L0] RÉPONSE DIRECTE")
        logger.debug("=" * 70)
        return _virtual_result(question, direct_response, score=1.0, popularity=999)
    
    logger.debug("[Similarity L0] Aucune règle ne correspond")
    
    # VECTORISATION (politesses retirées : « bonjour, comment m'inscrire ? »
    # devient « comment m'inscrire ? »)
    logger.debug("[Similarity] Vectorisation...")
    query_text, social_stripped = _strip_social_noise(question)
    user_vec, user_norm = compute_tfidf_vector(query_text)
    
    if user_norm == 0:
        logger.debug("[Similarity] Vecteur nul (mots inconnus)")
        logger.debug("=" * 70)
        relaxed = _relaxed_rule_fallback(question)
        if relaxed:
            return relaxed
        return _virtual_result(
            question,
            "Je n'ai pas compris votre question. Pouvez-vous la reformuler avec plus de détails ?",
            category='système', score=0.0,
        )
    
    # NIVEAU 1: CATÉGORIES PAR POPULARITÉ + CACHE
    # (pool élargi à FUSION_POOL pour laisser une chance aux candidats char)
    pool_k = max(top_k, FUSION_POOL)
    results = search_by_popularity_with_cache(user_vec, user_norm, pool_k)
    
    # NIVEAU 2: FALLBACK GLOBAL
    if not results:
        logger.debug("[Similarity] NIVEAU 2 (Fallback)...")
        results = search_fallback_global(user_vec, user_norm, pool_k)

    # FUSION littéral × n-grammes de caractères (typos, morphologie)
    results = _fuse_char_results(query_text, user_vec, user_norm,
                                 results, top_k)
    
    logger.debug("[Similarity] RECHERCHE TERMINÉE")
    logger.debug("=" * 70)
    
    kept = [r for r in results if r['score'] >= min_score]
    if kept:
        # « merci pour votre aide » : une réponse de politesse vaut mieux qu'un
        # résultat TF-IDF hasardé sur les 2-3 mots restants. En revanche une
        # vraie demande (« bonjour, je veux m'inscrire ») garde sa réponse FAQ.
        if social_stripped and kept[0]['score'] < STRONG_MATCH_SCORE \
                and _is_bare_politeness(question, query_text):
            relaxed = _relaxed_rule_fallback(question)
            if relaxed:
                return relaxed
        return kept
    
    # Rien d'assez pertinent dans la FAQ → dernière chance : règle tolérante.
    return _relaxed_rule_fallback(question) or []


# ═══════════════════════════════════════════════════════════════════════
# COMPATIBILITÉ
# ═══════════════════════════════════════════════════════════════════════

def compute_cosine_similarity(vec1, vec2):
    """Fonction de compatibilité avec ancien code."""
    vec1 = np.asarray(vec1, dtype=np.float32)
    vec2 = np.asarray(vec2, dtype=np.float32)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    score = float(np.dot(vec1, vec2) / (norm1 * norm2))
    return max(0.0, min(1.0, score))
