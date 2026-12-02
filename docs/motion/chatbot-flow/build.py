# -*- coding: utf-8 -*-
"""Build du motion design : voix off -> timeline -> frames -> MP4.

Usage : python3 build.py [--test]
  --test : rend une seule image (poster) pour valider le rendu, sans TTS.
"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import wave

import edge_tts
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import core
import scenes

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))


def _tool(name, env_var):
    """Binaire trouvé dans le PATH, ou chemin imposé par l'environnement."""
    explicit = os.environ.get(env_var)
    if explicit:
        return explicit
    found = shutil.which(name)
    if found:
        return found
    raise SystemExit(
        f"{name} introuvable : installez ffmpeg (apt install ffmpeg, brew install ffmpeg) "
        f"ou pointez {env_var} vers le binaire."
    )


FFMPEG = _tool("ffmpeg", "MOTION_FFMPEG")
FFPROBE = _tool("ffprobe", "MOTION_FFPROBE")
OUT_DIR = os.environ.get("MOTION_OUT", os.path.join(ROOT, "artifacts/motion"))
WORK_DIR = tempfile.mkdtemp(prefix="supone-motion-")
AUDIO_DIR = os.path.join(WORK_DIR, "audio")
VOICE = "fr-FR-DeniseNeural"
RATE = "+4%"
PAD_IN, PAD_OUT = 1.05, 0.55
FPS = 30

# ── Fond rapide (éléments statiques précalculés) ───────────────────────────
STATIC_BG = Image.alpha_composite(
    core.vgrad(core.W, core.H, core.BG1, core.BG0), core.grid_layer()
)
HALO = core.radial_glow(1500, core.ACCENT, 150)
HALO2 = core.radial_glow(900, core.ACCENT_PALE, 42)



GLOW_POS = [(0.42, 0.42), (0.7, 0.35), (0.38, 0.4), (0.75, 0.45), (0.45, 0.42), (0.6, 0.5)]


def background(t, scene_i, frac):
    img = STATIC_BG.copy()
    nxt = min(len(GLOW_POS) - 1, scene_i + 1)
    gx = core.lerp(GLOW_POS[scene_i][0], GLOW_POS[nxt][0], core.smooth((frac - 0.7) / 0.3))
    gy = core.lerp(GLOW_POS[scene_i][1], GLOW_POS[nxt][1], core.smooth((frac - 0.7) / 0.3))
    img.alpha_composite(HALO, (int(gx * core.W - 750), int(gy * core.H - 750)))
    img.alpha_composite(HALO2, (int(core.W - 450 - 340), int(core.H - 450 - 220)))
    return img


def particles(img, t):
    d = ImageDraw.Draw(img)
    for px, py, sp, r, ph in core._PARTICLES:
        x = int((px * core.W + __import__("math").sin(t * sp * 0.35 + ph) * 26) % core.W)
        y = int((py * core.H - (t * 9 * sp) % core.H) % core.H)
        a = int(26 + 26 * (0.5 + 0.5 * __import__("math").sin(t * sp + ph)))
        d.ellipse([x - r, y - r, x + r, y + r], fill=core.ACCENT_PALE + (a,))


# ── Voix off ───────────────────────────────────────────────────────────────
async def synth(text, path):
    await edge_tts.Communicate(text, VOICE, rate=RATE).save(path)


def duration(path):
    out = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nk=1:nw=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def to_wav(src, dst):
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", src, "-ar", "24000",
                    "-ac", "1", "-c:a", "pcm_s16le", dst], check=True)


def read_wav(path):
    with wave.open(path, "rb") as w:
        return w.getframerate(), w.readframes(w.getnframes())


def render_frame(t, timeline):
    i = 0
    for k, sc in enumerate(timeline):
        if sc["start"] <= t < sc["end"]:
            i = k
            break
    else:
        i = len(timeline) - 1
    sc = timeline[i]
    u = t - sc["start"]
    frac = u / sc["dur"]
    img = background(t, i, frac)
    particles(img, t)
    layer = scenes.render_scene(scenes.SCENES[i], u, sc["dur"], t)
    end_card = sc.get("id") == "answer" and u > sc["dur"] - 4.6
    if sc["step"] >= 0 and not end_card:
        d = ImageDraw.Draw(layer)
        core.step_tracker(d, sc["step"], scenes.STEPS, t)
    img = Image.alpha_composite(img, layer)
    return img.convert("RGB")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(AUDIO_DIR, exist_ok=True)

    if "--test" in sys.argv:
        tl = []
        for i, scn in enumerate(scenes.SCENES):
            tl.append({"start": i * 6.0, "end": (i + 1) * 6.0, "dur": 6.0,
                       "index": i, "step": scn["step"]})
        frames = []
        for i, scn in enumerate(scenes.SCENES):
            img = render_frame(i * 6.0 + 4.2, tl)
            img.save(os.path.join(WORK_DIR, f"test-{i + 1}-{scn['id']}.png"))
            frames.append(img.resize((960, 540), Image.LANCZOS))
        sheet = Image.new("RGB", (2880, 1080), (0, 0, 0))
        for i, im in enumerate(frames):
            sheet.paste(im, ((i % 3) * 960, (i // 3) * 540))
        sheet.save(os.path.join(WORK_DIR, "planche.png"))
        print(f"images de test + planche : {WORK_DIR}")
        return

    # 1. Voix off par scène
    print("[1/5] voix off…")
    for i, scn in enumerate(scenes.SCENES):
        mp3 = os.path.join(AUDIO_DIR, f"{i}-{scn['id']}.mp3")
        if not (os.path.exists(mp3) and os.path.getsize(mp3) > 1000):
            asyncio.run(synth(scn["voix"], mp3))
        scn["audio"] = mp3
        scn["duree"] = duration(mp3)
        print(f"   {scn['id']:<9} {scn['duree']:5.2f}s")

    # 2. Timeline
    print("[2/5] timeline…")
    t = 0.0
    timeline = []
    for scn in scenes.SCENES:
        dur = max(3.6, PAD_IN + scn["duree"] + PAD_OUT)
        timeline.append({"start": t, "end": t + dur, "dur": dur, "index": scenes.SCENES.index(scn),
                         "step": scn["step"], "id": scn["id"], "audio_start": t + PAD_IN})
        t += dur
    total = t
    print(f"   durée totale : {total:.2f}s ({int(total * FPS)} images)")

    # 3. Narration continue (silences placés dans la timeline)
    print("[3/5] narration…")
    rate = 24000
    silence = b"\x00\x00" * int(total * rate)
    track = bytearray(silence)
    for scn, sc in zip(scenes.SCENES, timeline):
        wav = scn["audio"].replace(".mp3", ".wav")
        to_wav(scn["audio"], wav)
        r, data = read_wav(wav)
        if r != rate:
            raise SystemExit(f"fréquence inattendue : {r}")
        off = int(sc["audio_start"] * rate) * 2
        track[off:off + len(data)] = data
    narration_wav = os.path.join(AUDIO_DIR, "narration.wav")
    with wave.open(narration_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(track))
    narration_mp3 = os.path.join(OUT_DIR, "supone-chatbot-motion-voix-off.mp3")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", narration_wav, "-b:a", "192k",
                    narration_mp3], check=True)

    # 4. Rendu des images
    print("[4/5] rendu vidéo…")
    video_silent = os.path.join(AUDIO_DIR, "video.mp4")
    total_frames = int(round(total * FPS))
    cmd = [FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{core.W}x{core.H}", "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", video_silent]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(total_frames):
        frame = render_frame(i / FPS, timeline)
        proc.stdin.write(frame.tobytes())
        if i % 150 == 0:
            print(f"   {i}/{total_frames} images", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("échec de l'encodage vidéo")

    # 5. Montage final
    print("[5/5] montage final…")
    final = os.path.join(OUT_DIR, "supone-chatbot-motion-1080p.mp4")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", video_silent, "-i", narration_wav,
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", final], check=True)

    poster_t = timeline[-1]["end"] - 2.4
    render_frame(poster_t, timeline).save(os.path.join(OUT_DIR, "supone-chatbot-motion-poster.png"))

    with open(os.path.join(OUT_DIR, "timeline.json"), "w") as f:
        json.dump({"fps": FPS, "total": round(total, 3),
                   "scenes": [{k: (round(v, 3) if isinstance(v, float) else v)
                               for k, v in sc.items() if k != "audio"} for sc in timeline]}, f, indent=2)

    size = os.path.getsize(final)
    print(f"OK {final} ({size / 1e6:.1f} Mo, {total:.1f}s)")


if __name__ == "__main__":
    main()
