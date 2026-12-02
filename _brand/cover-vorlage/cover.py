"""V.O.M Cover-Standard.

Nutzung:
  python3 cover.py BILD TITEL AUSGABE [--alt-band] [--alt-logo hell|dunkel]

- BILD: Bild ohne Titel ODER ein altes Cover (dann --alt-band und --alt-logo setzen,
  damit Balken abgeschnitten und altes Logo entfernt wird)
- Ergebnis: 3000 x 3000 px JPEG ohne Metadaten

Standard:
  Balken oben 16 % der Höhe, Farbe #0B1114
  Titel Montserrat SemiBold, GROSSBUCHSTABEN, mittig, feste Größe, max. 2 Zeilen
  Logo unten rechts, 25 % der Breite, 4 % Randabstand, weiß auf dunklem / schwarz auf hellem Grund
"""
import argparse
import os

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 3000
BAND = round(SIZE * 0.16)
BAND_COLOR = (11, 17, 20)
FONT = os.path.join(HERE, "Montserrat-SemiBold.woff")
FONT_PX = round(BAND * 0.36)
TRACKING = 0.05  # Zusatzabstand je Buchstabe, Anteil der Schriftgröße
LINE_GAP = 0.38
MAX_TEXT_W = SIZE * 0.86
LOGO_W = round(SIZE * 0.25)
MARGIN = round(SIZE * 0.04)
LOGO_SRC = os.path.join(HERE, "vom-logo-schwarz.png")


def find_band_end(gray):
    h, w = gray.shape
    rows = [y for y in range(h // 3) if gray[y, : int(w * 0.1)].mean() < 30]
    return (max(rows) + 1) if rows else 0


def remove_old_logo(rgb, kind):
    """Altes Logo unten rechts finden (Abgleich mit der Logo-Vorlage) und exakt wegretuschieren."""
    h, w, _ = rgb.shape
    y0, x0 = int(h * 0.75), int(w * 0.55)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)[y0:, x0:].astype(np.float32) / 255
    signal = gray if kind == "hell" else 1 - gray
    tpl = np.asarray(Image.open(LOGO_SRC))[..., 3].astype(np.float32) / 255
    best = None
    for lw in range(int(w * 0.18), int(w * 0.32), max(2, w // 400)):
        t = cv2.resize(tpl, (lw, round(tpl.shape[0] * lw / tpl.shape[1])))
        if t.shape[0] >= signal.shape[0] or t.shape[1] >= signal.shape[1]:
            continue
        _, score, _, loc = cv2.minMaxLoc(cv2.matchTemplate(signal, t, cv2.TM_CCORR_NORMED))
        if best is None or score > best[0]:
            best = (score, loc, t)
    _, (x, y), t = best
    mask = np.zeros((h, w), np.uint8)
    mask[y0 + y : y0 + y + t.shape[0], x0 + x : x0 + x + t.shape[1]] = (t > 0.15).astype(np.uint8) * 255
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8), iterations=2)
    return cv2.inpaint(rgb, mask, 4, cv2.INPAINT_TELEA)


def text_width(draw, text, font):
    track = FONT_PX * TRACKING
    return sum(draw.textlength(c, font=font) for c in text) + track * (len(text) - 1)


def draw_tracked(draw, x, y, text, font):
    track = FONT_PX * TRACKING
    for c in text:
        draw.text((x, y), c, font=font, fill="white")
        x += draw.textlength(c, font=font) + track


def split_title(draw, title, font):
    if text_width(draw, title, font) <= MAX_TEXT_W:
        return [title]
    words = title.split()
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        width = max(text_width(draw, a, font), text_width(draw, b, font))
        if best is None or width < best[0]:
            best = (width, [a, b])
    return best[1]


def build(src, title, out, alt_band=False, alt_logo=None):
    rgb = np.asarray(Image.open(src).convert("RGB"))
    if alt_logo:
        rgb = remove_old_logo(rgb.copy(), alt_logo)
    if alt_band:
        rgb = rgb[find_band_end(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)) + 2 :]
    img = Image.fromarray(rgb)

    # Bildbereich unter dem Balken füllen (zuschneiden, nicht verzerren)
    area_w, area_h = SIZE, SIZE - BAND
    scale = max(area_w / img.width, area_h / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    left = (img.width - area_w) // 2
    top = img.height - area_h  # unten bündig, oben wird bei Bedarf beschnitten
    img = img.crop((left, top, left + area_w, top + area_h))

    canvas = Image.new("RGB", (SIZE, SIZE), BAND_COLOR)
    canvas.paste(img, (0, BAND))
    draw = ImageDraw.Draw(canvas)

    font = ImageFont.truetype(FONT, FONT_PX)
    lines = split_title(draw, title.upper(), font)
    asc, desc = font.getmetrics()
    cap = font.getbbox("H")
    cap_h = cap[3] - cap[1]
    gap = FONT_PX * LINE_GAP
    block = len(lines) * cap_h + (len(lines) - 1) * gap
    y = (BAND - block) / 2 - cap[1]
    for line in lines:
        x = (SIZE - text_width(draw, line, font)) / 2
        draw_tracked(draw, x, y, line, font)
        y += cap_h + gap

    # Logo
    logo = Image.open(LOGO_SRC).convert("RGBA")
    logo = logo.resize((LOGO_W, round(logo.height * LOGO_W / logo.width)), Image.LANCZOS)
    lx, ly = SIZE - MARGIN - logo.width, SIZE - MARGIN - logo.height
    under = np.asarray(canvas.crop((lx, ly, lx + logo.width, ly + logo.height)).convert("L"))
    dark_bg = under.mean() < 128
    if dark_bg:
        alpha = logo.split()[3]
        logo = Image.new("RGBA", logo.size, (255, 255, 255, 0))
        logo.putalpha(alpha)
    canvas.paste(logo, (lx, ly), logo)

    canvas.save(out, "JPEG", quality=95, optimize=True)  # ohne EXIF/Metadaten
    return lines, "weiß" if dark_bg else "schwarz"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("src")
    p.add_argument("title")
    p.add_argument("out")
    p.add_argument("--alt-band", action="store_true")
    p.add_argument("--alt-logo", choices=["hell", "dunkel"])
    a = p.parse_args()
    print(build(a.src, a.title, a.out, a.alt_band, a.alt_logo))
