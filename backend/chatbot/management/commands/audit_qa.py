"""
Boucle d'audit du chatbot Phase 1 (FAQ TF-IDF).

Pour CHAQUE FAQ active non « conversationnel », le commandement génère
plusieurs reformulations réalistes d'une question utilisateur (casse,
accents, fragment sans mots interrogatifs, politesse en préfixe, faute de
frappe, tournure informelle) et les fait passer par le VRAI chemin
`find_best_faq(top_k=5, min_score=0.52)` — celui de l'API `/api/chatbot/ask/`.

Métriques par reformulation, reflétant ce que l'utilisateur voit réellement
(les seuils du front : THRESH_LOW=0.52, THRESH_MED=0.68) :

- bonne_affichée   : la bonne FAQ est 1re ET score ≥ 0.68 → réponse affichée
- rien_affiché     : abstention (< 0.52) ou zone « précisez votre demande »
                     (0.52–0.68 avec pourtant la bonne FAQ en tête)
- mauvaise_affichée: une AUTRE entrée finit en tête avec score ≥ 0.68
- rule_hijack      : une règle conversationnelle (id 0) a détourné la question
- top1 / top3      : rang réel de la FAQ attendue (mesure pure du classement)

Utilisation :
    manage.py audit_qa --shard 0/3        # lot de travail i parmi n
    manage.py audit_qa --edge-only        # suite de cas limites (~40 req.)
    manage.py audit_qa --report           # agrège les JSONL → Markdown

Les résultats sont écrits dans backend/doc/reports/audit_qa/.
"""

import json
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand

from faq.models import FAQ
from chatbot.similarity import find_best_faq
from chatbot.vectorization import normalize_text

REPORT_DIR = Path(__file__).resolve().parents[3] / "doc" / "reports" / "audit_qa"

# Seuils « ce que l'utilisateur voit » — alignés sur le front (client.js).
THRESH_LOW = 0.52
THRESH_MED = 0.68


# ══════════════════════════════════════════════════════════════════════
# Génération de reformulations (déterministe : pas de RNG, reproductible)
# ══════════════════════════════════════════════════════════════════════

# Mots interrogatifs / liaison retirés dans la variante « keywords » :
# simule l'utilisateur qui tape un fragment (« frais inscription ? »).
Q_WORDS = {
    "comment", "quel", "quels", "quelle", "quelles", "pourquoi", "quand",
    "ou", "qui", "que", "quoi", "combien", "est", "ce", "c", "est-ce",
    "peux", "peux", "tu", "on", "je", "nous", "vous", "il", "elle", "ils",
    "elles", "pour", "dans", "sur", "par", "avec", "sans", "sous", "vers",
    "chez", "du", "de", "des", "le", "la", "les", "un", "une", "et", "a",
    "au", "aux", "en", "y", "d", "l", "n", "s", "j", "m", "t", "ma", "mes",
    "mon", "ta", "tes", "ton", "sa", "ses", "son", "cette", "ces", "quelque",
    "quelques", "autre", "autres", "fait", "faire", "etre", "avoir", "puis",
    "si", "ne", "pas", "plus", "moins", "tout", "tous", "toute", "toutes",
    "ici", "maintenant", "peut", "peut", "peuvent", "dois", "doit", "veux",
    "veut", "voudrais", "voulez", "il", "suis", "etre", "comment",
}


def _keywords_variant(text: str) -> str:
    """Retire mots interrogatifs et petites fonctions → fragment d'utilisateur."""
    kept = [w for w in normalize_text(text).split() if w not in Q_WORDS]
    return " ".join(kept)


def _typo_variant(text: str) -> str:
    """Une faute de frappe déterministe : échange de deux lettres adjacentes."""
    pos = len(text) // 2
    # Cherche une paure de lettres distinctes autour du milieu.
    for i in range(pos, len(text) - 1):
        a, b = text[i], text[i + 1]
        if a.isalpha() and b.isalpha() and a != b:
            return text[:i] + b + a + text[i + 2:]
    for i in range(max(0, pos - 1), 0, -1):
        a, b = text[i], text[i + 1]
        if a.isalpha() and b.isalpha() and a != b:
            return text[:i] + b + a + text[i + 2:]
    return text


def build_variants(question: str) -> dict:
    """Reformulations d'une question FAQ. Une variante vide est ignorée."""
    variants = {
        # 1. Copie conforme du corpus (test de identité / vectorisation).
        "exact": question,
        # 2. Saisie mobile : minuscules, sans accents, sans ponctuation.
        "norm": normalize_text(question).replace("?", "").strip(),
        # 3. Fragment : l'utilisateur omet les mots interrogatifs.
        "keywords": _keywords_variant(question),
        # 4. Politesse en préfixe (détournement de règle possible).
        "polite": f"bonjour, {question[0].lower() + question[1:] if question else question}",
        # 5. Faute de frappe.
        "typo": _typo_variant(question),
        # 6. Tournure informelle.
        "informal": f"j'ai une question : {normalize_text(question).replace('?', '').strip()}",
    }
    return {k: v for k, v in variants.items() if v and v.strip()}


# ══════════════════════════════════════════════════════════════════════
# Suite de cas limites (détournements, multi-intents, hors-sujet)
# ══════════════════════════════════════════════════════════════════════

# expect :
#   rule       → la règle conversationnelle DOIT répondre (id 0 en tête)
#   not_rule   → une vraie FAQ DOIT répondre (pas de détournement par une règle)
#   contains   → la question (normalisée) de la 1re FAQ DOIT contenir ce fragment
#   category   → le nom de catégorie de la 1re FAQ DOIT contenir ce fragment
#   abstain    → NE DOIT PAS afficher de réponse confiante (score ≥ 0.68)
EDGE_CASES = [
    # ── Polices pures : la règle doit répondre ──
    {"q": "bonjour", "expect": "rule"},
    {"q": "salut !", "expect": "rule"},
    {"q": "merci beaucoup", "expect": "rule"},
    {"q": "au revoir", "expect": "rule"},
    {"q": "comment ça va ?", "expect": "rule"},
    {"q": "qui es-tu ?", "expect": "rule"},
    {"q": "quelle heure est-il ?", "expect": "rule"},
    {"q": "tu peux faire quoi ?", "expect": "rule"},
    {"q": "raconte-moi une blague", "expect": "rule"},
    # ── Politesse + vraie question : la FAQ doit répondre, PAS la règle ──
    {"q": "bonjour, comment m'inscrire à SUP'ONE ?", "expect": "contains", "value": "inscri"},
    {"q": "salut, c'est combien les frais d'inscription ?", "expect": "contains", "value": "frais"},
    {"q": "merci ! au fait, comment consulter mes résultats ?", "expect": "contains", "value": "resultat"},
    {"q": "bonjour je voudrais des infos sur les examens s'il vous plaît", "expect": "contains", "value": "exam"},
    # ── Vraies questions, formulations libres ──
    {"q": "je veux m'inscrire", "expect": "contains", "value": "inscri"},
    {"q": "comment on s'inscrit", "expect": "contains", "value": "inscri"},
    {"q": "comment s'inscrire et quels sont les frais", "expect": "contains", "value": "inscri"},
    {"q": "j'ai un nouveau étudiant et je veux savoir comment faire pour m'inscrire dans votre école merci d'avance", "expect": "contains", "value": "inscri"},
    {"q": "c'est combien ?", "expect": "contains", "value": "frais"},
    {"q": "et les frais de scolarité ?", "expect": "contains", "value": "frais"},
    {"q": "ou se trouve le campus", "expect": "contains", "value": "campus"},
    {"q": "OU SE TROUVE LE CAMPUS", "expect": "contains", "value": "campus"},
    {"q": "delais d admission", "expect": "contains", "value": "admission"},
    {"q": "les horaires de la bibliotheque", "expect": "contains", "value": "horaire"},
    {"q": "comment conculter mes resultats d'examens", "expect": "contains", "value": "resultat"},
    {"q": "je ne comprends pas, peux-tu m'expliquer les frais ?", "expect": "contains", "value": "frais"},
    {"q": "💰 c'est combien les frais d'inscription", "expect": "contains", "value": "frais"},
    # ── Hors sujet / bruit : ne pas bluffr ──
    {"q": "quel est le président des États-Unis", "expect": "abstain"},
    {"q": "comment faire une tarte au citron", "expect": "abstain"},
    {"q": "how much does it cost to enroll in university", "expect": "abstain"},
    {"q": "azertyuiop qsdfgh jklm", "expect": "abstain"},
    {"q": "aaaaaaaa bbbbbbbb cccccccc", "expect": "abstain"},
]


# ══════════════════════════════════════════════════════════════════════
# Exécution
# ══════════════════════════════════════════════════════════════════════

def _top_record(result):
    """Premier résultat → dict compact (id 0 = réponse conversationnelle)."""
    if not result:
        return None
    top = result[0]
    faq = top["faq"]
    return {
        "id": int(faq.id),
        "score": round(float(top["score"]), 4),
        "question": faq.question,
        "category": faq.category.name,
    }


def audit_corpus(shard_i: int, shard_n: int, limit: int, variants_filter: str,
                 out_dir: Path, stdout) -> Path:
    """Fait passer chaque FAQ × variante dans find_best_faq, écrit un JSONL."""
    wanted = None if variants_filter == "all" else set(
        v.strip() for v in variants_filter.split(",") if v.strip()
    )

    faqs = list(
        FAQ.objects.filter(is_active=True)
        .exclude(category__name__iexact="conversationnel")
        .order_by("id")
        .values_list("id", "question", "category__name")
    )
    if shard_n > 1:
        faqs = [f for f in faqs if f[0] % shard_n == shard_i]
    if limit:
        faqs = faqs[:limit]

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"corpus_{shard_i}_{shard_n}.jsonl"

    # Warm-up : chargement de l'index (~10 s) hors chronomètre.
    find_best_faq("bonjour", top_k=5, min_score=THRESH_LOW)

    n_queries = 0
    t_start = time.time()
    with open(out_path, "w", encoding="utf-8") as fh:
        for n, (faq_id, question, category) in enumerate(faqs, 1):
            variants = build_variants(question)
            if wanted:
                variants = {k: v for k, v in variants.items() if k in wanted}
            for name, text in variants.items():
                t0 = time.time()
                results = find_best_faq(text, top_k=5, min_score=THRESH_LOW)
                elapsed_ms = round((time.time() - t0) * 1000, 2)
                n_queries += 1

                top = _top_record(results)
                ids = [int(r["faq"].id) for r in results]
                hit1 = bool(results) and ids[0] == faq_id
                hit3 = faq_id in ids[:3]
                rank = ids.index(faq_id) + 1 if faq_id in ids else None
                hijack = bool(top) and top["id"] == 0

                if hit1 and top["score"] >= THRESH_MED:
                    verdict = "bonne_affichee"
                elif hit1:
                    verdict = "rien_affiche"        # bonne réponse en tête mais < 0.68
                elif hijack:
                    verdict = "rule_hijack"
                elif top and top["score"] >= THRESH_MED:
                    verdict = "mauvaise_affichee"   # AUTRE réponse affichée avec assurance
                else:
                    verdict = "rien_affiche"

                fh.write(json.dumps({
                    "faq_id": faq_id, "variant": name, "q": text,
                    "expected": question, "category": category,
                    "top": top, "hit1": hit1, "hit3": hit3, "rank": rank,
                    "verdict": verdict, "ms": elapsed_ms,
                }, ensure_ascii=False) + "\n")

            if n % 1000 == 0:
                rate = n_queries / max(time.time() - t_start, 0.001)
                stdout.write(f"  {n}/{len(faqs)} FAQs ({n_queries} requêtes, {rate:.0f} req/s)")

    dt = time.time() - t_start
    stdout.write(f"Terminé : {n_queries} requêtes en {dt:.1f}s "
                 f"({n_queries / max(dt, 0.001):.0f} req/s) → {out_path}")
    return out_path


def audit_edge(out_dir: Path, stdout) -> Path:
    """Exécute la suite de cas limites et écrit edge.jsonl."""
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "edge.jsonl"
    find_best_faq("bonjour", top_k=5, min_score=THRESH_LOW)  # warm-up

    passed = 0
    with open(out_path, "w", encoding="utf-8") as fh:
        for case in EDGE_CASES:
            q = case["q"]
            results = find_best_faq(q, top_k=5, min_score=THRESH_LOW)
            top = _top_record(results)
            expect = case["expect"]
            value = normalize_text(case.get("value", "")).strip()

            if expect == "rule":
                ok = bool(top) and top["id"] == 0
            elif expect == "not_rule":
                ok = bool(top) and top["id"] != 0
            elif expect == "contains":
                ok = bool(top) and top["id"] != 0 and value in normalize_text(top["question"])
            elif expect == "category":
                ok = bool(top) and value in normalize_text(top["category"])
            elif expect == "abstain":
                ok = (not top) or top["id"] == 0 or top["score"] < THRESH_MED
            else:
                ok = False

            passed += ok
            fh.write(json.dumps({
                "q": q, "expect": expect, "value": case.get("value"),
                "ok": ok, "top": top,
                "results": [_top_record([r]) for r in results[:3]],
            }, ensure_ascii=False) + "\n")

    stdout.write(f"Suite edge : {passed}/{len(EDGE_CASES)} conformes → {out_path}")
    return out_path


# ══════════════════════════════════════════════════════════════════════
# Rapport
# ══════════════════════════════════════════════════════════════════════

def build_report(out_dir: Path, stdout) -> Path:
    """Agrège tous les JSONL du répertoire en un rapport Markdown."""
    corpus_files = sorted(out_dir.glob("corpus_*.jsonl"))
    if not corpus_files:
        stdout.write("Aucun fichier corpus_*.jsonl à agréger.")
        return None

    per_variant = defaultdict(lambda: defaultdict(int))
    per_category = defaultdict(lambda: defaultdict(int))
    hijacks, wrongs, hard, latencies = [], [], [], []
    expected_scores_correct = []   # score de la FAQ bonne quand elle est en tête
    total = 0

    for path in corpus_files:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                rec = json.loads(line)
                total += 1
                v = rec["variant"]
                per_variant[v]["n"] += 1
                per_variant[v][rec["verdict"]] += 1
                per_variant[v]["top1"] += rec["hit1"]
                per_variant[v]["top3"] += rec["hit3"]
                per_category[rec["category"]][rec["verdict"]] += 1
                per_category[rec["category"]]["n"] += 1
                latencies.append(rec["ms"])
                if rec["hit1"]:
                    expected_scores_correct.append(rec["top"]["score"])

                if rec["verdict"] == "rule_hijack" and len(hijacks) < 25:
                    hijacks.append(rec)
                elif rec["verdict"] == "mauvaise_affichee" and len(wrongs) < 40:
                    wrongs.append(rec)
                if not rec["hit3"] and len(hard) < 60:
                    hard.append(rec)

    latencies.sort()
    p50 = latencies[len(latencies) // 2]
    p95 = latencies[int(len(latencies) * 0.95)]
    # Combien de bonnes réponses bloquées en zone « précisez votre demande ».
    blocked = sum(1 for s in expected_scores_correct if s < THRESH_MED)

    lines = [
        f"# Audit QA chatbot — {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"- **{total} requêtes** auditées ({len(corpus_files)} lot(s), "
        f"{len(per_variant)} reformulations par FAQ)",
        f"- Latence find_best_faq : p50 **{p50:.1f} ms**, p95 **{p95:.1f} ms**",
        f"- Bonne FAQ en tête : **{sum(p['top1'] for p in per_variant.values())}/{total}** "
        f"({100 * sum(p['top1'] for p in per_variant.values()) / max(total, 1):.1f} %), "
        f"top-3 : **{100 * sum(p['top3'] for p in per_variant.values()) / max(total, 1):.1f} %**",
        f"- Bonne FAQ en tête mais score < {THRESH_MED} (bloquée côté front) : "
        f"**{blocked}/{sum(p['top1'] for p in per_variant.values())}**",
        "",
        "## Métriques par reformulation",
        "",
        "| variante | n | bonne_affichée | rien_affiché | mauvaise_affichée | rule_hijack | top1 | top3 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name in sorted(per_variant):
        p = per_variant[name]
        lines.append(
            f"| {name} | {p['n']} | {p['bonne_affichee']} | {p['rien_affiche']} "
            f"| {p['mauvaise_affichee']} | {p['rule_hijack']} "
            f"| {100 * p['top1'] / max(p['n'], 1):.1f}% | {100 * p['top3'] / max(p['n'], 1):.1f}% |"
        )

    lines += ["", "## Catégories (verdicts non conformes)", "",
              "| catégorie | n | bonne | rien | mauvaise | hijack |", "|---|---|---|---|---|---|"]
    cat_rows = sorted(
        per_category.items(),
        key=lambda kv: kv[1]["mauvaise_affichee"] + kv[1]["rule_hijack"],
        reverse=True,
    )
    for name, p in cat_rows:
        lines.append(f"| {name} | {p['n']} | {p['bonne_affichee']} | {p['rien_affiche']} "
                     f"| {p['mauvaise_affichee']} | {p['rule_hijack']} |")

    def _dump_recs(title, recs, with_expected=True):
        lines.extend(["", f"## {title} ({len(recs)} extraits)", ""])
        for r in recs:
            top = r.get("top") or {}
            lines.append(f"- **{r['variant']}** « {r['q'][:90]} »")
            if with_expected:
                lines.append(f"  - attendu : {r['expected'][:80]}")
            lines.append(f"  - obtenu : [{top.get('category')}] {top.get('question', '—')[:80]} "
                         f"({top.get('score')})")

    _dump_recs("Détournements par règle conversationnelle", hijacks, with_expected=True)
    _dump_recs("Mauvaise réponse affichée avec assurance", wrongs)
    _dump_recs("FAQ jamais en top-3 (échecs)", hard)

    # ── Suite edge ──
    edge_files = sorted(out_dir.glob("edge.jsonl"))
    if edge_files:
        lines += ["", "## Suite de cas limites", "",
                  "| question | attendu | obtenu | ok |", "|---|---|---|---|"]
        n_ok = n_all = 0
        for path in edge_files:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    rec = json.loads(line)
                    top = rec.get("top") or {}
                    n_all += 1
                    n_ok += rec["ok"]
                    got = (f"règle (score {top.get('score')})" if top.get("id") == 0
                           else f"[{top.get('category')}] {str(top.get('question', '—'))[:60]}")
                    lines.append(f"| {rec['q'][:70]} | {rec['expect']} "
                                 f"{rec.get('value') or ''} | {got[:70]} | {'✅' if rec['ok'] else '❌'} |")
        lines += ["", f"**Conformité edge : {n_ok}/{n_all}**"]

    report_path = out_dir / "AUDIT_QA.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Résumé console
    bonne = sum(p["bonne_affichee"] for p in per_variant.values())
    mauvaise = sum(p["mauvaise_affichee"] for p in per_variant.values())
    hijack = sum(p["rule_hijack"] for p in per_variant.values())
    stdout.write(f"Rapport : {report_path}")
    stdout.write(f"  bonne_affichée {bonne}/{total} · mauvaise_affichée {mauvaise} "
                 f"· rule_hijack {hijack} · bloquées <{THRESH_MED} {blocked}")
    return report_path


class Command(BaseCommand):
    help = "Boucle d'audit du chatbot : reformulations de chaque FAQ + cas limites + rapport."

    def add_arguments(self, parser):
        parser.add_argument("--shard", default="0/1",
                            help="i/n — découpage du corpus par faq.id %% n (défaut 0/1)")
        parser.add_argument("--limit", type=int, default=0,
                            help="Ne traiter que les N premières FAQs du lot (smoke test).")
        parser.add_argument("--variants", default="all",
                            help="Sous-ensemble de variantes, ex: exact,norm,keywords")
        parser.add_argument("--edge-only", action="store_true",
                            help="N'exécuter que la suite de cas limites.")
        parser.add_argument("--report", action="store_true",
                            help="Agréger les JSONL en un rapport Markdown.")
        parser.add_argument("--out-dir", default=str(REPORT_DIR))

    def handle(self, *args, **opts):
        out_dir = Path(opts["out_dir"])

        if opts["report"]:
            build_report(out_dir, self.stdout)
            return

        if opts["edge_only"]:
            audit_edge(out_dir, self.stdout)
            return

        try:
            shard_i, shard_n = (int(x) for x in opts["shard"].split("/"))
        except ValueError:
            raise SystemExit("--shard attend le format i/n, ex. --shard 0/3")

        audit_edge(out_dir, self.stdout)          # toujours : ~40 requêtes
        audit_corpus(shard_i, shard_n, opts["limit"],
                     opts["variants"], out_dir, self.stdout)
