# -*- coding: utf-8 -*-
"""Les six scènes du motion design « fonctionnement du chatbot ».

Contenu vérifié dans le backend :
- POST /api/chatbot/ask/ (ChatbotAskViewSet), cache Redis 1 h ;
- recherche TF-IDF/FAISS sur 11 800 FAQ, top-3, min_score 0,52 ;
- statuts de confiance : ≥ 0,80 « confident », 0,60–0,80 « uncertain » ;
- sinon pipeline Gen3 : Gemini sur les 3 extraits + validation anti-hallucination.

Zones réservées (1920×1080) :
  en-tête        0–120
  sur-titre      330–370
  titres         392–600
  corps          600–760
  zone média     600–950
  barre d'étapes 950–1080
"""
import math

from PIL import Image, ImageDraw

from core import (ACCENT, ACCENT_DEEP, ACCENT_LIGHT, ACCENT_PALE, ERROR, H, INK,
                  INK2, INK3, LINE, M, SUCCESS, SURFACE, SURFACE_2, W, WARN,
                  WHITE, arrow, card, chip, ease_io, ease_out, font, logo, mix,
                  new_layer, paragraph, smooth, step_tracker, tracked)

STEPS = ["Question", "API", "Recherche", "Scores", "Réponse"]
QUESTION = "Quels sont les frais de scolarité ?"


def _header(img, u, scene_no):
    logo(img, M + 26, 78, 52)
    d = ImageDraw.Draw(img)
    tracked(d, (M + 68, 55), "SUP'ONE AI", font("bold", 26), INK, 0.06)
    tracked(d, (M + 68, 89), "assistant universitaire", font("medium", 15), INK3, 0.05)
    tracked(d, (W - M, 64), "LE FONCTIONNEMENT DU CHATBOT", font("semibold", 15),
            INK3, 0.18, anchor="r")
    tracked(d, (W - M, 88), f"SCÈNE {scene_no} / 6", font("medium", 15), INK3, 0.14,
            anchor="r")


def _kicker(d, u, s):
    a = ease_out((u - 0.15) / 0.5)
    d.text((M, 338 - 20 * (1 - a)), s, font=font("bold", 20),
           fill=ACCENT_LIGHT + (int(240 * a),))


def _heading(d, u, lines, size=72, y=392):
    f = font("bold", size)
    for i, line in enumerate(lines):
        a = ease_out((u - 0.3 - i * 0.12) / 0.65)
        yy = y + i * int(size * 1.14) - 22 * (1 - a)
        d.text((M, yy), line, font=f, fill=INK + (int(255 * a),))


def _body(d, u, text_block, y, size=25, width=700, color=INK2, delay=0.85):
    a = ease_out((u - delay) / 0.7)
    paragraph(d, (M, y), _wrap(text_block, width, font("regular", size)),
              font("regular", size), color + (int(255 * a),), 1.6)


def _wrap(text_block, width, f):
    words = text_block.split()
    lines, cur = [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if f.getlength(cand) <= width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _fade_out(layer, u, dur, span=0.45, rise=26):
    f = (u - (dur - span)) / span
    if f <= 0:
        return layer
    f = smooth(f)
    out = new_layer()
    out.alpha_composite(layer, (0, int(-rise * f)))
    out.putalpha(out.getchannel("A").point(lambda v: int(v * (1 - f))))
    return out


def _enter(layer, u, span=0.5, rise=26):
    f = smooth(u / span)
    out = new_layer()
    out.alpha_composite(layer, (0, int(rise * (1 - f))))
    out.putalpha(out.getchannel("A").point(lambda v: int(v * f)))
    return out


def _img_text(s, f, fill):
    bbox = f.getbbox(s)
    w = int(bbox[2] - bbox[0]) + 8
    h = int(bbox[3] - bbox[1]) + 12
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((4 - bbox[0], 6 - bbox[1]), s, font=f, fill=fill)
    return img


# ── 1 · ouverture ──────────────────────────────────────────────────────────
def scene_intro(u, dur):
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    cx, cy = W - M - 250, H / 2 + 10

    spin = u * 0.5
    for i, rr in enumerate([268, 330, 392]):
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr],
              (spin * 42 + i * 74) % 360, (spin * 42 + i * 74) % 360 + 120,
              fill=ACCENT + (24 - i * 5,), width=2)
    logo(layer, cx, cy, 296)
    d = ImageDraw.Draw(layer)

    a1 = ease_out((u - 0.5) / 0.8)
    a2 = ease_out((u - 0.72) / 0.8)
    base = H / 2 - 172
    layer.alpha_composite(_img_text("Une question.", font("bold", 100),
                                    INK + (int(255 * a1),)),
                          (M, int(base - 30 * (1 - a1))))
    layer.alpha_composite(_img_text("Une réponse sourcée.", font("bold", 100),
                                    ACCENT_LIGHT + (int(255 * a2),)),
                          (M, int(base + 112 - 30 * (1 - a2))))

    d.rounded_rectangle([M, base + 254, M + int(300 * ease_out((u - 1.3) / 0.7)),
                         base + 260], 3, fill=ACCENT + (230,))

    a4 = ease_out((u - 1.55) / 0.8)
    paragraph(d, (M, base + 300),
              ["Comment le chatbot trouve la bonne réponse,",
               "étape par étape."],
              font("regular", 30), INK2 + (int(255 * a4),), 1.6)

    a5 = ease_out((u - 2.05) / 0.8)
    if a5 > 0:
        chip(d, (M, base + 400), "6 SCÈNES  ·  5 ÉTAPES", font("semibold", 16),
             INK2, SURFACE, LINE, anchor="l")
    return _fade_out(layer, u, dur)


# ── 2 · la question ────────────────────────────────────────────────────────
def scene_question(u, dur):
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    _header(layer, u, 2)
    _kicker(d, u, "ÉTAPE 1  ·  LA QUESTION")
    _heading(d, u, ["Vous posez", "votre question"])
    _body(d, u, "En français, comme à un conseiller. Aucune formule à connaître : "
                "le chatbot comprend le langage naturel.", 606, width=640)

    if u > 1.2:
        chip(d, (M, 830), "24 h/24", font("semibold", 18), INK2, SURFACE, LINE)
        chip(d, (M + 168, 830), "mode invité", font("semibold", 18), INK2, SURFACE, LINE)

    px0, py0, px1, py1 = 1180, 168, 1720, 906
    fy = int(7 * math.sin(u * 1.1))
    card(layer, [px0, py0 + fy, px1, py1 + fy], 56, SURFACE_2, LINE, shadow=64, lift=16)
    d = ImageDraw.Draw(layer)
    sx0, sy0, sx1, sy1 = px0 + 12, py0 + fy + 12, px1 - 12, py1 + fy - 12
    d.rounded_rectangle([sx0, sy0, sx1, sy1], 48, fill=mix(SURFACE, (0, 0, 0), 0.3) + (255,))
    logo(layer, sx0 + 54, sy0 + 62, 40)
    d = ImageDraw.Draw(layer)
    tracked(d, (sx0 + 88, sy0 + 44), "SUP'ONE AI", font("bold", 22), INK, 0.04)
    tracked(d, (sx0 + 88, sy0 + 72), "assistant · en ligne", font("medium", 15), SUCCESS, 0.04)
    d.line([(sx0, sy0 + 118), (sx1, sy0 + 118)], fill=LINE + (170,), width=2)

    # message d'accueil de l'assistant (remplit le haut de l'écran)
    gg = font("regular", 21)
    glines = _wrap("Bonjour ! Posez votre question, je m'occupe du reste.", 320, gg)
    gh = 34 + 30 * len(glines)
    d.rounded_rectangle([sx0 + 26, sy0 + 152, sx0 + 26 + 366, sy0 + 152 + gh], 22,
                        fill=SURFACE + (255,))
    for i, ln in enumerate(glines):
        d.text((sx0 + 48, sy0 + 174 + i * 30), ln, font=gg, fill=INK2)

    n = int(max(0.0, min(1.0, (u - 0.9) / 2.4)) * len(QUESTION))
    shown = QUESTION[:n]
    fl = font("medium", 25)
    full_lines = _wrap(QUESTION, 400, fl)
    vis = _wrap(shown, 400, fl) if shown else [""]
    bh = 40 + 38 * len(full_lines)
    bx1 = sx1 - 34
    bx0 = bx1 - 430
    by0 = sy0 + 152 + gh + 40
    d.rounded_rectangle([bx0, by0, bx1, by0 + bh], 26, fill=SURFACE + (255,))
    for i, ln in enumerate(vis):
        d.text((bx0 + 26, by0 + 22 + i * 38), ln, font=fl, fill=INK)
    if n < len(QUESTION) and int(u * 3) % 2 == 0:
        lx = bx0 + 26 + (fl.getlength(vis[-1]) if vis[-1] else 0) + 2
        ly = by0 + 22 + (len(vis) - 1) * 38
        d.line([(lx, ly), (lx, ly + 26)], fill=ACCENT_LIGHT + (255,), width=2)

    if u > 1.6:
        ay0 = by0 + bh + 22
        d.rounded_rectangle([sx1 - 34 - 96, ay0, sx1 - 34, ay0 + 58], 29, fill=SURFACE + (255,))
        for i in range(3):
            py = ay0 + 29 + int(-5 * max(0, math.sin(u * 5 - i * 0.6)))
            d.ellipse([sx1 - 34 - 66 + i * 22, py - 5, sx1 - 34 - 56 + i * 22, py + 5],
                      fill=(INK2 if i else ACCENT_LIGHT) + (210,))

    a = ease_out((u - 1.1) / 0.7)
    tracked(d, ((px0 + px1) / 2, py1 + 30), "Médiane mesurée : 8 ms  ·  FAQ 794",
            font("medium", 17), INK3 + (int(190 * a),), 0.03, anchor="m")
    return _fade_out(layer, u, dur)


# ── 3 · l'API et le cache ──────────────────────────────────────────────────
def scene_api(u, dur):
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    _header(layer, u, 3)
    _kicker(d, u, "ÉTAPE 2  ·  L'API")
    _heading(d, u, ["L'API reçoit", "la question"])
    _body(d, u, "Django vérifie d'abord le cache : une question déjà posée "
                "repart instantanément, sans recalcul.", 606, width=610)

    a = ease_out((u - 1.15) / 0.6)
    if a > 0:
        d.rounded_rectangle([M, 858, M + 430, 922], 14, fill=SURFACE + (int(255 * a),),
                            outline=LINE + (int(255 * a),), width=2)
        d.text((M + 24, 876), "POST", font=font("bold", 20), fill=SUCCESS + (int(255 * a),))
        d.text((M + 100, 874), "/api/chatbot/ask/", font=font("medium", 21),
               fill=INK + (int(255 * a),))

    y = 706
    n1 = ease_out((u - 0.55) / 0.55)
    n2 = ease_out((u - 1.0) / 0.55)
    n3 = ease_out((u - 1.6) / 0.55)
    nx0, ny0, nx1, ny1 = 880, y - 68, 1230, y + 68
    if n1 > 0:
        _node(layer, (nx0, ny0, nx1, ny1), "Votre question", "en français", INK2, n1)
    arrow(layer, (nx1 + 8, y), (nx1 + 92, y), ACCENT, 3, alpha=int(210 * n2), progress=n2)

    ax0, ay0, ax1, ay1 = 1332, y - 76, 1720, y + 76
    if n2 > 0:
        _node(layer, (ax0, ay0, ax1, ay1), "API Django", "POST /ask/", ACCENT_LIGHT, n2)

    mid = (ax0 + ax1) / 2
    if n3 > 0:
        arrow(layer, (mid, ay0 - 4), (mid, ay0 - 96), ACCENT_PALE, 3,
              alpha=int(190 * n3), progress=n3)
        _node(layer, (ax0 + 30, ay0 - 236, ax1 - 30, ay0 - 116),
              "Cache · 1 h", "déjà répondue", SUCCESS, n3)
        a2 = ease_out((u - 2.5) / 0.55)
        if a2 > 0:
            chip(d, (mid, ay0 - 278), "réponse immédiate", font("semibold", 17),
                 SUCCESS, SURFACE, SUCCESS, anchor="m")
            arrow(layer, (mid, ay1 + 4), (mid, ay1 + 74), ACCENT_LIGHT, 3,
                  alpha=int(210 * a2), progress=a2)
            d.text((mid, ay1 + 88), "sinon · vecteur + recherche",
                   font=font("medium", 21), fill=INK2 + (int(255 * a2),), anchor="ma")
    return _fade_out(layer, u, dur)


def _node(img, box, title, sub, accent, a):
    if a <= 0:
        return
    x0, y0, x1, y1 = box
    a = smooth(a)
    y0 -= 14 * (1 - a)
    y1 -= 14 * (1 - a)
    card(img, [x0, y0, x1, y1], 22, SURFACE, accent, shadow=34)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0 + 22, y0 + 18, x0 + 26, y1 - 18], 2, fill=accent + (int(255 * a),))
    d.text((x0 + 46, y0 + 26), title, font=font("semibold", 26), fill=INK + (int(255 * a),))
    d.text((x0 + 46, y0 + 62), sub, font=font("regular", 19), fill=INK3 + (int(255 * a),))


# ── 4 · la recherche ───────────────────────────────────────────────────────
def scene_search(u, dur):
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    _header(layer, u, 4)
    _kicker(d, u, "ÉTAPE 3  ·  LA RECHERCHE")
    _heading(d, u, ["La question devient", "un vecteur"])
    _body(d, u, "Il est comparé aux FAQ indexées par TF-IDF, et par FAISS "
                "quand le pipeline Gen3 est actif.", 606, width=640)

    f = min(1.0, max(0.0, (u - 0.6) / 1.8))
    n = 11800 if f >= 1 else int(round(11800 * (1 - 2 ** (-10 * f))))
    a = ease_out((u - 0.6) / 0.6)
    d.text((M, 762), f"{n:,}".replace(",", " "), font=font("bold", 112),
           fill=ACCENT_LIGHT + (int(255 * a),))
    tracked(d, (M + 4, 902), "FAQ INDEXÉES DANS LA BASE", font("semibold", 18),
            INK3 + (int(220 * a),), 0.2)

    cx, cy = 1420, 640
    pts = [(0.12, 0.08), (0.55, 0.02), (0.86, 0.16), (0.28, 0.24), (0.72, 0.3),
           (0.05, 0.42), (0.46, 0.44), (0.9, 0.5), (0.2, 0.58), (0.62, 0.62),
           (0.96, 0.7), (0.34, 0.72), (0.7, 0.78), (0.1, 0.86), (0.5, 0.9)]
    for i, (px, py) in enumerate(pts):
        x = cx - 320 + px * 640
        yy = cy - 240 + py * 500
        r = 4 + (i % 3)
        al = 110 + int(80 * (0.5 + 0.5 * math.sin(u * 1.6 + i)))
        d.ellipse([x - r, yy - r, x + r, yy + r], fill=mix(INK3, ACCENT_LIGHT, 0.4) + (al,))

    qx = cx - 320 + 0.46 * 640
    qy = cy - 240 + 0.44 * 500
    d.ellipse([qx - 17, qy - 17, qx + 17, qy + 17], outline=ACCENT_PALE + (230,), width=3)
    d.ellipse([qx - 10, qy - 10, qx + 10, qy + 10], fill=ACCENT_LIGHT + (255,))

    for i, (px, py) in enumerate([(0.72, 0.3), (0.9, 0.5), (0.7, 0.78)]):
        x = cx - 320 + px * 640
        yy = cy - 240 + py * 500
        ap = ease_out((u - 1.9 - i * 0.25) / 0.6)
        if ap <= 0:
            continue
        d.line([(qx, qy), (qx + (x - qx) * ap, qy + (yy - qy) * ap)],
               fill=ACCENT + (int(190 * ap),), width=2)
        rr = 13 + 3 * i
        d.ellipse([x - rr, yy - rr, x + rr, yy + rr],
                  outline=ACCENT_LIGHT + (int(230 * ap),), width=3)
        d.ellipse([x - 6, yy - 6, x + 6, yy + 6], fill=ACCENT_PALE + (int(255 * ap),))

    a = ease_out((u - 2.8) / 0.6)
    if a > 0:
        chip(d, (cx, cy + 300), "top-3 réponses retenues", font("semibold", 17),
             INK2, SURFACE, LINE, anchor="m")
    return _fade_out(layer, u, dur)


# ── 5 · les scores ─────────────────────────────────────────────────────────
def scene_scores(u, dur):
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    _header(layer, u, 5)
    _kicker(d, u, "ÉTAPE 4  ·  LES SCORES")
    _heading(d, u, ["Les trois", "meilleures réponses"], size=58)
    _body(d, u, "Chaque réponse reçoit un score et un statut de confiance.",
          566, size=23, width=760)

    # Scores réels renvoyés par POST /api/chatbot/ask/ (top_k=3)
    # pour « Quels sont les frais de scolarité ? » : 0,9797 / 0,6928 / 0,6528.
    cards = [
        ("0,98", "confiant", SUCCESS, "réponse affichée"),
        ("0,69", "incertain", WARN, "score sous le seuil"),
        ("0,65", "incertain", (150, 160, 178), "score sous le seuil"),
    ]
    for i, (score, status, col, note) in enumerate(cards):
        a = ease_out((u - 0.7 - i * 0.22) / 0.7)
        if a <= 0:
            continue
        x0 = M + i * 546
        y0 = 664 + 30 * (1 - a)
        card(layer, [x0, y0, x0 + 496, y0 + 236], 26, SURFACE, LINE, shadow=40)
        d = ImageDraw.Draw(layer)
        d.rounded_rectangle([x0, y0, x0 + 496, y0 + 6], 24, fill=col + (int(255 * a),))
        d.text((x0 + 40, y0 + 38), score, font=font("black", 68), fill=col + (int(255 * a),))
        tracked(d, (x0 + 40, y0 + 124), status.upper(), font("bold", 17),
                col + (int(255 * a),), 0.2)
        d.text((x0 + 40, y0 + 170), note, font=font("regular", 20),
               fill=INK3 + (int(255 * a),))
        val = float(score.replace(",", "."))
        d.rounded_rectangle([x0 + 300, y0 + 54, x0 + 456, y0 + 66], 6, fill=LINE + (200,))
        d.rounded_rectangle([x0 + 300, y0 + 54, x0 + 300 + 156 * val, y0 + 66], 6,
                            fill=col + (int(255 * a),))

    a = ease_out((u - 1.75) / 0.7)
    if a > 0:
        tracked(d, (M, 934), "SEUIL 0,80", font("semibold", 18),
                INK3 + (int(255 * a),), 0.18)
        d.rounded_rectangle([M + 160, 940, M + 160 + 400 * a, 946], 3, fill=ACCENT + (200,))
        tracked(d, (W - M, 934), "au-dessus : réponse directe", font("semibold", 18),
                INK2 + (int(255 * a),), 0.02, anchor="r")
    return _fade_out(layer, u, dur)


# ── 6 · la réponse et l'écran final ─────────────────────────────────────────
def scene_answer(u, dur):
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    _header(layer, u, 6)
    _kicker(d, u, "ÉTAPE 5  ·  LA RÉPONSE")
    _heading(d, u, ["Une réponse,", "jamais inventée"], size=58)

    if u > 0.7:
        card(layer, [M, 600, M + 690, 764], 22, SURFACE, SUCCESS, shadow=32)
        d = ImageDraw.Draw(layer)
        tracked(d, (M + 40, 626), "SCORE ≥ 0,80", font("bold", 17), SUCCESS, 0.2)
        d.text((M + 40, 658), "Réponse de la base", font=font("semibold", 28), fill=INK)
        d.text((M + 40, 700), "Texte importé des FAQ, aucune réécriture.", font=font("regular", 19), fill=INK2)
        d.text((M + 40, 730), "Sources conservées dans la réponse.", font=font("regular", 19), fill=INK3)

    if u > 1.4:
        card(layer, [M, 786, M + 690, 944], 22, SURFACE, ACCENT_LIGHT, shadow=32)
        d = ImageDraw.Draw(layer)
        tracked(d, (M + 40, 810), "SCORE < 0,80", font("bold", 17), ACCENT_LIGHT, 0.2)
        d.text((M + 40, 842), "Gemini rédige (si activé)", font=font("semibold", 26), fill=INK)
        d.text((M + 40, 884), "Sur les 3 extraits seulement, puis", font=font("regular", 19), fill=INK2)
        d.text((M + 40, 914), "validation anti-hallucination.", font=font("regular", 19), fill=INK3)

    if u > 2.0:
        x0, y0 = 1080, 396
        card(layer, [x0, y0, x0 + 690, y0 + 470], 28, SURFACE, LINE, shadow=52)
        d = ImageDraw.Draw(layer)
        logo(layer, x0 + 52, y0 + 62, 40)
        d = ImageDraw.Draw(layer)
        tracked(d, (x0 + 86, y0 + 44), "SUP'ONE AI", font("bold", 21), INK, 0.04)
        tracked(d, (x0 + 86, y0 + 72), "réponse sourcée", font("medium", 15), SUCCESS, 0.06)
        d.line([(x0, y0 + 116), (x0 + 690, y0 + 116)], fill=LINE + (180,), width=2)
        # Réponse réelle de la FAQ 794 (GET /api/faq/794/)
        paragraph(d, (x0 + 40, y0 + 148),
                  _wrap("Les frais de scolarité annuels à SUP'PTIC s'élèvent à "
                        "525 000 FCFA pour les étudiants camerounais et 825 000 FCFA "
                        "pour les étudiants étrangers.", 610, font("regular", 23)),
                  font("regular", 23), INK, 1.55)
        d.rounded_rectangle([x0 + 40, y0 + 384, x0 + 392, y0 + 432], 12, fill=SURFACE_2 + (255,))
        tracked(d, (x0 + 58, y0 + 396), "8 ms (médiane)  ·  FAQ #794", font("semibold", 15), INK3, 0.1)

    end = ease_io((u - (dur - 5.2)) / 1.0)
    if end > 0:
        plate = new_layer()
        ImageDraw.Draw(plate).rectangle([0, 0, W, H], fill=(12, 17, 27, 255))
        plate.putalpha(int(255 * end))
        layer = _composite(layer, plate)
        logo(layer, W / 2, H / 2 - 196, 148)
        d = ImageDraw.Draw(layer)
        d.text((W / 2, H / 2 - 56), "Une réponse sourcée,", font=font("bold", 84),
               fill=INK + (int(255 * end),), anchor="ma")
        d.text((W / 2, H / 2 + 50), "en 8 ms, médiane mesurée.", font=font("bold", 78),
               fill=ACCENT_LIGHT + (int(255 * end),), anchor="ma")
        tracked(d, (W / 2, H / 2 + 190), "SUP'ONE AI  ·  ASSISTANT UNIVERSITAIRE",
                font("semibold", 20), INK3 + (int(255 * end),), 0.24, anchor="m")
    return _fade_out(layer, u, dur, span=0.3)


def _composite(base, top):
    out = base.copy()
    out.alpha_composite(top)
    return out


SCENES = [
    {"id": "intro", "draw": scene_intro, "step": -1,
     "voix": "Une question. Une réponse sourcée. Voici, étape par étape, "
             "comment fonctionne SUP'ONE AI."},
    {"id": "question", "draw": scene_question, "step": 0,
     "voix": "Vous posez votre question en français, comme à un conseiller."},
    {"id": "api", "draw": scene_api, "step": 1,
     "voix": "L'API reçoit la question et vérifie aussitôt le cache : "
             "une question déjà posée repart instantanément, sans recalcul."},
    {"id": "search", "draw": scene_search, "step": 2,
     "voix": "Sinon, votre question devient un vecteur, comparé aux onze mille "
             "huit cents FAQ indexées de la base."},
    {"id": "scores", "draw": scene_scores, "step": 3,
     "voix": "Les trois meilleures réponses sont extraites, avec leur score "
             "et leur statut de confiance."},
    {"id": "answer", "draw": scene_answer, "step": 4,
     "voix": "Au-dessus du seuil, la réponse vient de la base, sans invention : "
             "ici la FAQ sept cent quatre-vingt-quatorze, avec son score. "
             "En dessous, et si le LLM est activé, Gemini rédige à partir des trois "
             "extraits seulement, puis une validation anti-hallucination passe. "
             "Résultat : une réponse sourcée, avec sa source. "
             "Médiane mesurée : huit millisecondes."},
]


def render_scene(scene, u, dur, t_global):
    img = scene["draw"](u, dur)
    return _enter(img, u) if u < 0.6 else img
