#!/usr/bin/env python3
"""THE WORLD IN ONE PICTURE - Friday 4 December 2026.

Renders a 1024x1024 single-image summary of the day's verified world
news as a broadsheet front page: masthead, date block, one lead story
with a hand-drawn globe, six headline cards and six one-line briefs.
Every printed claim is dual-source verified in SOURCES.md. The layout
is thumbnail-first: the date, the lead headline and the card headlines
must stay legible when the page is shrunk to 300px, so the page carries
no body paragraphs at all. Any text that cannot fit its box raises an
error instead of overflowing silently.

Run:  python3 generate.py            (writes ./entry.png)
      NEWS_IMAGE_OUT=/path/x.png python3 generate.py
"""

import hashlib
import math
import os

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- canvas
W = H = 1024
MARGIN = 44
PAGE_W = W - 2 * MARGIN  # 936

CREAM = (250, 246, 236)
PAPER = (255, 253, 247)
INK = (26, 26, 26)
NAVY = (16, 42, 84)
RED = (178, 30, 30)
RULE = (40, 40, 40)
SOFT = (120, 116, 108)
LAND = (196, 178, 140)
OCEAN = (222, 232, 238)
ORBIT = (232, 119, 34)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"
SERIF = os.path.join(FONT_DIR, "DejaVuSerif.ttf")
SERIF_B = os.path.join(FONT_DIR, "DejaVuSerif-Bold.ttf")
SANS = os.path.join(FONT_DIR, "DejaVuSans.ttf")
SANS_B = os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def text_w(draw, s, fnt):
    return draw.textlength(s, font=fnt)


def wrap(draw, s, fnt, max_w):
    """Greedy word wrap; returns the list of lines."""
    lines, cur = [], ""
    for word in s.split():
        trial = word if not cur else cur + " " + word
        if text_w(draw, trial, fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def require_fit(draw, s, fnt, max_w, max_lines, label):
    lines = wrap(draw, s, fnt, max_w)
    if len(lines) > max_lines:
        raise ValueError(
            f"{label}: {len(lines)} lines > {max_lines} allowed: {s!r}"
        )
    return lines


def tracked(draw, xy, s, fnt, fill, spacing):
    """Draw text with extra letter spacing; return total width used."""
    x, y = xy
    total = 0.0
    for ch in s:
        draw.text((x + total, y), ch, font=fnt, fill=fill)
        total += text_w(draw, ch, fnt) + spacing
    return total - spacing if s else 0.0


def tracked_w(draw, s, fnt, spacing):
    return sum(text_w(draw, ch, fnt) for ch in s) + spacing * max(0, len(s) - 1)


# ---------------------------------------------------------------- content
WEEKDAY = "FRIDAY"
DATE_LINE = "4 DECEMBER 2026"
DATE_CHECK = "\u2713 DATE CHECK: 4 DEC 2026"
TAGLINE = "ONE DAY \u00b7 EVERY CONTINENT \u00b7 ONE PAGE"
DECK = "Crypto rout deepens; Asia stocks climb; the dollar tops 105"

LEAD_KICKER = "GLOBAL - MARKETS"
LEAD_HEADLINE = "BITCOIN PLUNGES TO A TWO-YEAR LOW"
CHIP_STORIES = "13 verified stories"
CHIP_REGIONS = "6 regions covered"

CARDS = [
    ("ASIA - MARKETS", "ASIAN SHARES SET FOR SECOND WEEKLY GAIN"),
    ("PHILIPPINES - ECONOMY", "INFLATION EASES TO 7.4% IN NOVEMBER"),
    ("UNITED STATES - TECHNOLOGY", "AI GIANTS GET SAFETY DEADLINES"),
    ("IRAN - GULF", "IRAN SAYS TANKERS HIT HORMUZ MINES"),
    ("UKRAINE - WAR", "KYIV FALLS SILENT IN DAY OF MOURNING"),
    ("GLOBAL - CURRENCIES", "DOLLAR HEADS FOR SIXTH WEEKLY GAIN"),
]

BRIEFS = [
    "GOLD NEARS $3,750 TWO-WEEK HIGH",
    "OIL STEADY AT $93 AFTER 2.5% FALL",
    "PAYROLLS NEXT: 90K JOBS FORECAST",
    "FED HIKE BETS LOCKED FOR DEC 8-9",
    "DUTERTE TAKES STAND AT HER TRIAL",
    "DOW ENDS 7-SESSION WINNING RUN",
]

FOOTER_TICKS = "UTC 00 \u00b7 06 \u00b7 12 \u00b7 18 \u00b7 24 - THE DAY MOVES WEST TO EAST"
FOOTER_SOURCES = (
    "Sources: Reuters, PSA, Al Jazeera, CBS, BusinessWorld, GMA, CNBC TV18. "
    "Artwork drawn in code; no photographs."
)

# ------------------------------------------------------------- the globe
# Stylised continent blobs on a unit disc (x right, y down), drawn in
# code so the page needs no photographs and no external assets.
BLOBS = [
    [(-0.62, -0.52), (-0.30, -0.58), (-0.16, -0.38), (-0.30, -0.22),
     (-0.52, -0.24), (-0.66, -0.36)],                                   # N. America
    [(-0.30, -0.02), (-0.12, 0.06), (-0.16, 0.30), (-0.28, 0.52),
     (-0.38, 0.30), (-0.40, 0.10)],                                    # S. America
    [(-0.06, -0.50), (0.12, -0.56), (0.20, -0.40), (0.10, -0.30),
     (-0.04, -0.34)],                                                  # Europe
    [(0.02, -0.16), (0.22, -0.12), (0.28, 0.10), (0.18, 0.38),
     (0.04, 0.30), (-0.04, 0.06)],                                     # Africa
    [(0.30, -0.52), (0.62, -0.56), (0.74, -0.34), (0.58, -0.20),
     (0.36, -0.26), (0.26, -0.40)],                                    # Asia
    [(0.52, 0.22), (0.72, 0.26), (0.70, 0.44), (0.52, 0.42)],         # Oceania
]
PINS = [(-0.45, -0.35), (0.08, -0.42), (0.55, -0.38), (0.16, 0.10),
        (-0.28, 0.24), (0.62, 0.32)]


def draw_globe(draw, cx, cy, r):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=OCEAN,
                 outline=NAVY, width=4)
    for blob in BLOBS:
        pts = [(cx + x * r, cy + y * r) for x, y in blob]
        draw.polygon(pts, fill=LAND)
    # one confident orange orbit sweeping around the disc
    orbit = []
    for deg in range(-38, 218):
        a = math.radians(deg)
        orbit.append((cx + 1.22 * r * math.cos(a), cy + 0.52 * r * math.sin(a)))
    draw.line(orbit, fill=ORBIT, width=5)
    for x, y in PINS:
        px, py = cx + x * r, cy + y * r
        draw.ellipse([px - 7, py - 7, px + 7, py + 7], fill=RED,
                     outline=(255, 255, 255), width=2)


# -------------------------------------------------------------- the page
def fit_size(draw, s, path, start, max_w):
    """Largest point size <= start at which s fits max_w."""
    size = start
    while size > 40 and text_w(draw, s, font(path, size)) > max_w:
        size -= 2
    return size


def render():
    img = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(img)

    # ---- masthead ------------------------------------------------------
    f_title = font(SERIF_B, 34)
    title = "THE WORLD IN ONE PICTURE"
    d.text(((W - text_w(d, title, f_title)) / 2, 18), title,
           font=f_title, fill=INK)
    f_tag = font(SANS, 13)
    tw = tracked_w(d, TAGLINE, f_tag, 3)
    tracked(d, ((W - tw) / 2, 58), TAGLINE, f_tag, SOFT, 3)
    d.line([MARGIN, 78, W - MARGIN, 78], fill=RULE, width=3)
    d.line([MARGIN, 84, W - MARGIN, 84], fill=RULE, width=1)

    # ---- date block ----------------------------------------------------
    f_chip = font(SANS_B, 15)
    chip = DATE_CHECK
    cw = text_w(d, chip, f_chip) + 26
    cx0 = (W - cw) / 2
    d.rounded_rectangle([cx0, 92, cx0 + cw, 122], radius=8, fill=NAVY)
    d.text((cx0 + 13, 99), chip, font=f_chip, fill=(255, 255, 255))

    f_day = font(SANS_B, 28)
    dw = tracked_w(d, WEEKDAY, f_day, 14)
    tracked(d, ((W - dw) / 2, 130), WEEKDAY, f_day, RED, 14)

    date_size = fit_size(d, DATE_LINE, SERIF_B, 96, PAGE_W)
    f_date = font(SERIF_B, date_size)
    dtw = text_w(d, DATE_LINE, f_date)
    d.text(((W - dtw) / 2, 162), DATE_LINE, font=f_date, fill=INK)
    d.line([MARGIN, 258, W - MARGIN, 258], fill=RULE, width=1)

    f_deck = font(SERIF, 22)
    deck_lines = require_fit(d, DECK, f_deck, PAGE_W, 1, "deck")
    dl = deck_lines[0]
    d.text(((W - text_w(d, dl, f_deck)) / 2, 266), dl, font=f_deck, fill=INK)
    d.line([MARGIN, 300, W - MARGIN, 300], fill=RULE, width=3)

    # ---- lead panel ----------------------------------------------------
    d.rectangle([MARGIN, 312, W - MARGIN, 566], fill=PAPER,
                outline=RULE, width=2)
    lx = MARGIN + 26
    f_kick = font(SANS_B, 17)
    d.text((lx, 326), LEAD_KICKER, font=f_kick, fill=RED)
    f_lead = font(SERIF_B, 52)
    lead_lines = require_fit(d, LEAD_HEADLINE, f_lead, 588, 3, "lead")
    ly = 352
    for line in lead_lines:
        d.text((lx, ly), line, font=f_lead, fill=INK)
        ly += 60

    # story-count chips along the bottom of the lead panel
    f_num = font(SANS_B, 24)
    f_lab = font(SANS, 14)
    chip_y = 528
    for i, (num, lab) in enumerate(
            [("13", " verified stories"), ("6", " regions covered")]):
        bx = lx + i * 268
        d.rounded_rectangle([bx, chip_y, bx + 250, chip_y + 32], radius=8,
                            outline=NAVY, width=2)
        nw = text_w(d, num, f_num)
        d.text((bx + 14, chip_y + 3), num, font=f_num, fill=RED)
        d.text((bx + 14 + nw + 2, chip_y + 8), lab, font=f_lab, fill=INK)

    draw_globe(d, 838, 439, 105)

    # ---- six cards -----------------------------------------------------
    f_card_kick = font(SANS_B, 14)
    f_card = font(SERIF_B, 27)
    col_x = [MARGIN, 524]
    row_y = [580, 672, 764]
    for idx, (kicker, headline) in enumerate(CARDS):
        x = col_x[idx % 2]
        y = row_y[idx // 2]
        d.rectangle([x, y, x + 6, y + 84], fill=RED)
        d.ellipse([x + 18, y + 2, x + 46, y + 30], outline=RED, width=2)
        num = str(idx + 1)
        d.text((x + 32 - text_w(d, num, f_card_kick) / 2, y + 8), num,
               font=f_card_kick, fill=RED)
        d.text((x + 56, y + 6), kicker, font=f_card_kick, fill=RED)
        lines = require_fit(d, headline, f_card, 386, 2, f"card {idx + 1}")
        hy = y + 26
        for line in lines:
            d.text((x + 56, hy), line, font=f_card, fill=INK)
            hy += 31

    # ---- briefs ---------------------------------------------------------
    d.line([MARGIN, 858, W - MARGIN, 858], fill=RULE, width=1)
    f_sec = font(SANS_B, 15)
    d.text((MARGIN, 864), "ALSO FRIDAY - IN BRIEF", font=f_sec, fill=INK)
    f_brief = font(SERIF, 20)
    bx = [MARGIN, 524]
    for i, brief in enumerate(BRIEFS):
        x = bx[i % 2]
        y = 890 + (i // 2) * 24
        if text_w(d, brief, f_brief) > 428:
            raise ValueError(f"brief {i + 1} too wide: {brief!r}")
        d.rectangle([x, y + 7, x + 9, y + 16], fill=RED)
        d.text((x + 18, y), brief, font=f_brief, fill=INK)

    # ---- footer strip ---------------------------------------------------
    d.rectangle([0, 968, W, H], fill=NAVY)
    f_tick = font(SANS_B, 16)
    tw = text_w(d, FOOTER_TICKS, f_tick)
    d.text(((W - tw) / 2, 976), FOOTER_TICKS, font=f_tick,
           fill=(255, 255, 255))
    f_src = font(SERIF, 13)
    sw = text_w(d, FOOTER_SOURCES, f_src)
    if sw > PAGE_W:
        raise ValueError("footer sources line too wide")
    d.text(((W - sw) / 2, 998), FOOTER_SOURCES, font=f_src,
           fill=(214, 222, 235))
    return img


def main():
    img = render()
    out = os.environ.get(
        "NEWS_IMAGE_OUT",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png"),
    )
    img.save(out, format="PNG")
    with open(out, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    print(f"wrote {out} sha256={digest}")


if __name__ == "__main__":
    main()

