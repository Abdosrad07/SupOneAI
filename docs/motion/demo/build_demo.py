# -*- coding: utf-8 -*-
"""Vidéo de démonstration réelle : captures de l'app + voix off.

Prérequis :
  - captures `hd-01-accueil.png`, `hd-02-reponse.png`, `hd-03-deuxieme.png`
    dans `artifacts/demo/` (prises sur l'app réelle, backend du projet) ;
  - ffmpeg (PATH ou MOTION_FFMPEG) et edge-tts.

Usage :
  python3 build_demo.py [--out DIR]
"""
import asyncio
import os
import subprocess
import sys
import tempfile
import wave

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "chatbot-flow"))

import build as motion
import core
import scenes
import edge_tts

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
SHOTS_DIR = os.path.join(ROOT, "artifacts/demo")
OUT_DIR = os.environ.get("MOTION_DEMO_OUT", os.path.join(ROOT, "artifacts/demo"))
WORK_DIR = tempfile.mkdtemp(prefix="supone-demo-")
AUDIO_DIR = os.path.join(WORK_DIR, "audio")
FFMPEG, FFPROBE = motion.FFMPEG, motion.FFPROBE
VOICE = "fr-FR-DeniseNeural"
RATE = "+4%"
PAD_IN, PAD_OUT = 0.9, 0.5
FPS = 30

SHOTS = [
    {"img": None, "kicker": "DÉMO RÉELLE", "titre": "SUP'ONE AI en vrai",
     "legende": "Aucune maquette : l'app du dépôt, branchée sur son backend.",
     "voix": "Voici SUP'ONE AI. Pas une maquette : l'application du dépôt, "
             "branchée sur le backend du projet."},
    {"img": "hd-01-accueil.png", "kicker": "01 · ACCUEIL",
     "titre": "L'état du serveur, en direct",
     "legende": "11 800 FAQ indexées, statut du backend affiché sous le champ.",
     "voix": "À l'accueil, l'application affiche l'état du serveur et les onze mille "
             "huit cents FAQ indexées dans la base."},
    {"img": "hd-02-reponse.png", "kicker": "02 · QUESTION RÉELLE",
     "titre": "Une réponse sourcée",
     "legende": "FAQ n° 794 · score 0,98 : les frais de scolarité, texte de la base.",
     "voix": "Je pose une vraie question : les frais de scolarité. La réponse vient de "
             "la FAQ sept cent quatre-vingt-quatorze, avec un score de zéro virgule "
             "quatre-vingt-dix-huit."},
    {"img": "hd-03-deuxieme.png", "kicker": "03 · DEUXIÈME QUESTION",
     "titre": "La recherche continue",
     "legende": "Relevé de notes : FAQ n° 9091 · score 0,85 · recherche TF-IDF.",
     "voix": "Deuxième question : le relevé de notes. La recherche TF-IDF répond en "
             "quelques millisecondes, toujours depuis la base."},
    {"img": None, "kicker": "SUP'ONE AI", "titre": "Web et Android",
     "legende": "APK signé 1.4.0 · backend Django · 11 800 FAQ.",
     "voix": "SUP'ONE AI. Des réponses sourcées, sur le web et sur Android."},
]


async def synth(text, path):
    await edge_tts.Communicate(text, VOICE, rate=RATE).save(path)


def duration(path):
    out = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nk=1:nw=1", path], capture_output=True,
                         text=True, check=True)
    return float(out.stdout.strip())


def phone(img_path, cx, cy, height, zoom, alpha=255):
    """Cadre téléphone + capture réelle, zoom lent."""
    shot = Image.open(img_path).convert("RGB")
    ar = shot.width / shot.height
    w = int(height * ar)
    # zoom : on agrandit légèrement puis on recadre au centre
    zw, zh = int(w * zoom), int(height * zoom)
    scaled = shot.resize((zw, zh), Image.LANCZOS)
    left = (zw - w) // 2
    top = (zh - height) // 2
    crop = scaled.crop((left, top, left + w, top + height))

    layer = core.new_layer()
    pad = 14
    card_w, card_h = w + pad * 2, height + pad * 2
    x0, y0 = int(cx - card_w / 2), int(cy - card_h / 2)
    core.card(layer, [x0, y0, x0 + card_w, y0 + card_h], 46, core.SURFACE_2,
              core.LINE, shadow=70, lift=16)
    mask = Image.new("L", (w, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, height - 1], 34, fill=255)
    if alpha < 255:
        crop = Image.eval(crop, lambda v: int(v * alpha / 255))
        mask = mask.point(lambda v: int(v * alpha / 255))
    layer.paste(crop, (x0 + pad, y0 + pad), mask)
    return layer


def render(t, timeline):
    i = 0
    for k, sc in enumerate(timeline):
        if sc["start"] <= t < sc["end"]:
            i = k
            break
    else:
        i = len(timeline) - 1
    sc = timeline[i]
    u = t - sc["start"]
    shot = SHOTS[i]

    img = motion.background(t, 0, 0.5)
    motion.particles(img, t)
    layer = core.new_layer()
    d = ImageDraw.Draw(layer)

    fade = core.ease_out(u / 0.8)
    out_fade = 1 - core.smooth((u - (sc["dur"] - 0.45)) / 0.45) if u > sc["dur"] - 0.45 else 1
    a = int(255 * fade * out_fade)

    core.logo(layer, core.M + 26, 78, 52)
    d = ImageDraw.Draw(layer)
    core.tracked(d, (core.M + 68, 55), "SUP'ONE AI", core.font("bold", 26),
                 core.INK + (a,), 0.06)
    core.tracked(d, (core.M + 68, 89), "démonstration réelle", core.font("medium", 15),
                 core.INK3 + (a,), 0.05)
    core.tracked(d, (core.W - core.M, 64), shot["kicker"], core.font("semibold", 16),
                 core.ACCENT_LIGHT + (a,), 0.2, anchor="r")
    core.tracked(d, (core.W - core.M, 88), "2 DÉCEMBRE 2026", core.font("medium", 15),
                 core.INK3 + (a,), 0.14, anchor="r")

    if shot["img"]:
        zoom = 1.0 + 0.045 * (u / sc["dur"])
        ph = phone(os.path.join(SHOTS_DIR, shot["img"]), core.W - 470, 540, 760, zoom, a)
        layer.alpha_composite(ph)
        d = ImageDraw.Draw(layer)
        # colonne de texte
        core.tracked(d, (core.M, 330), shot["kicker"], core.font("bold", 20),
                     core.ACCENT_LIGHT + (a,), 0.24)
        y = 380
        for line in _wrap(shot["titre"], 620, core.font("bold", 62)):
            d.text((core.M, y), line, font=core.font("bold", 62), fill=core.INK + (a,))
            y += 72
        core.paragraph(d, (core.M, y + 26), _wrap(shot["legende"], 600,
                       core.font("regular", 24)), core.font("regular", 24),
                       core.INK2 + (a,), 1.55)
    else:
        core.logo(layer, core.W / 2, 380, 150)
        d = ImageDraw.Draw(layer)
        d.text((core.W / 2, 560), shot["titre"], font=core.font("bold", 88),
               fill=core.INK + (a,), anchor="ma")
        core.tracked(d, (core.W / 2, 690), shot["legende"].upper(),
                     core.font("semibold", 20), core.INK3 + (a,), 0.18, anchor="m")

    # pagination
    for k in range(len(timeline)):
        x = core.W / 2 - (len(timeline) - 1) * 14 + k * 28
        col = core.ACCENT if k == i else core.LINE
        d.ellipse([x - 5, core.H - 66, x + 5, core.H - 56], fill=col + (210,))

    img = Image.alpha_composite(img, layer)
    return img.convert("RGB")


def _wrap(text, width, f):
    words, lines, cur = text.split(), [], ""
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


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(AUDIO_DIR, exist_ok=True)

    print("[1/4] voix off…")
    for i, shot in enumerate(SHOTS):
        mp3 = os.path.join(AUDIO_DIR, f"{i}.mp3")
        asyncio.run(synth(shot["voix"], mp3))
        shot["audio"] = mp3
        shot["duree"] = duration(mp3)
        print(f"   {i + 1}/{len(SHOTS)} {shot['duree']:5.2f}s  {shot['titre']}")

    t = 0.0
    timeline = []
    for shot in SHOTS:
        dur = max(3.6, PAD_IN + shot["duree"] + PAD_OUT)
        timeline.append({"start": t, "end": t + dur, "dur": dur,
                         "audio_start": t + PAD_IN})
        t += dur
    total = t
    print(f"[2/4] durée totale {total:.2f}s ({int(total * FPS)} images)")

    narr_wav = os.path.join(AUDIO_DIR, "narration.wav")
    rate = 24000
    track = bytearray(b"\x00\x00" * int(total * rate))
    for shot, sc in zip(SHOTS, timeline):
        wav = shot["audio"].replace(".mp3", ".wav")
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", shot["audio"], "-ar", "24000",
                        "-ac", "1", "-c:a", "pcm_s16le", wav], check=True)
        with wave.open(wav, "rb") as w:
            data = w.readframes(w.getnframes())
        off = int(sc["audio_start"] * rate) * 2
        track[off:off + len(data)] = data
    with wave.open(narr_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(track))

    print("[3/4] rendu…")
    silent = os.path.join(WORK_DIR, "video.mp4")
    proc = subprocess.Popen(
        [FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{core.W}x{core.H}", "-r", str(FPS), "-i", "-", "-an",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", silent], stdin=subprocess.PIPE)
    n = int(total * FPS)
    for i in range(n):
        proc.stdin.write(render(i / FPS, timeline).tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("encodage vidéo échoué")

    print("[4/4] montage final…")
    final = os.path.join(OUT_DIR, "supone-demo-reelle-1080p.mp4")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", silent, "-i", narr_wav,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", final], check=True)
    render(timeline[2]["start"] + 3.0, timeline).save(
        os.path.join(OUT_DIR, "supone-demo-reelle-apercu.png"))
    print(f"OK {final} ({os.path.getsize(final) / 1e6:.1f} Mo, {total:.1f}s)")


if __name__ == "__main__":
    main()
