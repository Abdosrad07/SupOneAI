"""
Génère les assets de marque SUP'PTIC pour l'APK Android et la PWA
à partir du logo institutionnel indexé (src/assets/supptic-logo.png).

Design : médaillon circulaire blanc (le fond du logo) posé sur un fond
bleu institutionnel — cohérent sur le launcher, l'adaptive icon, le
splash screen et les favicons PWA.

Assets générés :
- mipmap-*/ic_launcher.png            : icône launcher
- mipmap-*/ic_launcher_round.png      : variante ronde
- mipmap-*/ic_launcher_foreground.png : couche avant adaptive icon (transparente)
- drawable*/splash.png                : splash screens (portrait + paysage)
- public/icon.png, icon-512, icon-192, icon-48, icon-32, icon-16
- public/favicon-16/32/48.png, public/apple-touch-icon.png

Usage : .venv/bin/python scripts/generate_supptic_assets.py
"""

import os

from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.join(BASE, "frontend", "app")
RES_DIR = os.path.join(APP_DIR, "android", "app", "src", "main", "res")
PUBLIC_DIR = os.path.join(APP_DIR, "public")
LOGO_PATH = os.path.join(APP_DIR, "src", "assets", "supptic-logo.png")

# Bleu institutionnel SUP'PTIC (assorti au dégradé du logo, lisible partout)
BRAND_BG = (26, 58, 132, 255)  # #1a3a84


def load_logo():
    return Image.open(LOGO_PATH).convert("RGBA")


def circular_logo(size):
    """Logo découpé en médaillon circulaire (fond blanc du logo conservé)."""
    logo = load_logo().resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse([(0, 0), (size - 1, size - 1)], fill=255)
    logo.putalpha(mask)
    return logo


def brand_icon(size):
    """Icône launcher : fond bleu + médaillon blanc avec le logo."""
    img = Image.new("RGBA", (size, size), BRAND_BG)
    badge = int(size * 0.88)
    medallion = circular_logo(badge)
    offset = ((size - badge) // 2, (size - badge) // 2)
    img.paste(medallion, offset, medallion)
    return img


def adaptive_foreground(size):
    """Couche avant de l'adaptive icon : médaillon dans la zone sûre (~66%)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    medallion = circular_logo(int(size * 0.66))
    offset = ((size - medallion.width) // 2, (size - medallion.height) // 2)
    img.paste(medallion, offset, medallion)
    return img


def splash(portrait=True, size=None):
    """Splash screen : fond bleu institutionnel, médaillon centré (~38% largeur)."""
    if portrait:
        w, h = size or (960, 1600)
    else:
        h, w = size or (960, 1600)
    img = Image.new("RGBA", (w, h), BRAND_BG)
    medallion = circular_logo(int(w * 0.38))
    offset = ((w - medallion.width) // 2, (h - medallion.height) // 2)
    img.paste(medallion, offset, medallion)
    return img


def write(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, format="PNG", optimize=True)
    print(f"  ✓ {os.path.relpath(path, BASE)}")


def main():
    print("Génération des assets SUP'PTIC depuis", os.path.relpath(LOGO_PATH, BASE))

    mipmaps = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
    for dpi, size in mipmaps.items():
        write(brand_icon(size), os.path.join(RES_DIR, f"mipmap-{dpi}", "ic_launcher.png"))
        write(brand_icon(size), os.path.join(RES_DIR, f"mipmap-{dpi}", "ic_launcher_round.png"))
        fg_size = int(size * 108 / 72)
        write(adaptive_foreground(fg_size), os.path.join(RES_DIR, f"mipmap-{dpi}", "ic_launcher_foreground.png"))

    write(splash(True), os.path.join(RES_DIR, "drawable", "splash.png"))
    write(splash(True), os.path.join(RES_DIR, "drawable-port-mdpi", "splash.png"))
    write(splash(True, (1280, 2134)), os.path.join(RES_DIR, "drawable-port-hdpi", "splash.png"))
    write(splash(True, (1600, 2560)), os.path.join(RES_DIR, "drawable-port-xhdpi", "splash.png"))
    write(splash(True, (1920, 3200)), os.path.join(RES_DIR, "drawable-port-xxhdpi", "splash.png"))
    write(splash(True, (2560, 3200)), os.path.join(RES_DIR, "drawable-port-xxxhdpi", "splash.png"))
    write(splash(False), os.path.join(RES_DIR, "drawable-land-mdpi", "splash.png"))
    write(splash(False, (2134, 1280)), os.path.join(RES_DIR, "drawable-land-hdpi", "splash.png"))
    write(splash(False, (2560, 1600)), os.path.join(RES_DIR, "drawable-land-xhdpi", "splash.png"))
    write(splash(False, (3200, 1920)), os.path.join(RES_DIR, "drawable-land-xxhdpi", "splash.png"))
    write(splash(False, (3200, 2560)), os.path.join(RES_DIR, "drawable-land-xxxhdpi", "splash.png"))

    write(brand_icon(512), os.path.join(PUBLIC_DIR, "icon-512.png"))
    write(brand_icon(192), os.path.join(PUBLIC_DIR, "icon-192.png"))
    write(brand_icon(48), os.path.join(PUBLIC_DIR, "icon-48.png"))
    write(brand_icon(32), os.path.join(PUBLIC_DIR, "icon-32.png"))
    write(brand_icon(16), os.path.join(PUBLIC_DIR, "icon-16.png"))
    write(brand_icon(512), os.path.join(PUBLIC_DIR, "icon.png"))
    write(brand_icon(16), os.path.join(PUBLIC_DIR, "favicon-16.png"))
    write(brand_icon(32), os.path.join(PUBLIC_DIR, "favicon-32.png"))
    write(brand_icon(48), os.path.join(PUBLIC_DIR, "favicon-48.png"))
    apple = brand_icon(180).convert("RGB")
    apple.save(os.path.join(PUBLIC_DIR, "apple-touch-icon.png"), format="PNG", optimize=True)
    print("  ✓ frontend/app/public/apple-touch-icon.png")

    print("Terminé.")


if __name__ == "__main__":
    main()
