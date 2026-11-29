# SPDX-License-Identifier: MIT
"""Render the news-image-20261129 front page (1024x1024 PNG).

Reads pre-cut, source-verified headlines from headlines.json next to
this file and draws a newspaper front page: masthead, one hero story,
two lead stories, a numbers band, a briefs strip and a footer carrying
a DATE CHECK plus the live dev-bar score block. Deterministic: the same
headlines.json always renders the same bytes (no clock, no network,
no randomness in this file).
"""

import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
DATA_PATH = HERE / "headlines.json"
OUT_PATH = HERE / "entry.png"

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
SERIF_BOLD = FONT_DIR / "DejaVuSerif-Bold.ttf"
SANS_BOLD = FONT_DIR / "DejaVuSans-Bold.ttf"
SANS = FONT_DIR / "DejaVuSans.ttf"

CANVAS = (1024, 1024)
MARGIN = 24
GUTTER = 14

INK = (16, 20, 28)
PAPER = (250, 248, 242)
NAVY = (16, 28, 51)
HERO_BG = (61, 13, 13)
HERO_KICKER = (232, 184, 96)
SPAIN_BG = (245, 230, 200)
TAIWAN_BG = (216, 236, 236)
BAND_BG = (16, 28, 51)
GOLD = (198, 148, 52)
MUTED = (90, 92, 98)
RULE = (180, 178, 170)
WHITE = (255, 255, 255)
OFFWHITE = (238, 236, 230)


def font_bytes(path):
    """Read a font file's bytes, asserting the path exists (no fallback)."""
    blob = Path(path).read_bytes()
    if len(blob) < 1000:
        raise ValueError("font file suspiciously small: %s" % path)
    return blob


def load_font(path, size):
    """Load one font, logging its bytes as the first log lines."""
    blob = font_bytes(path)
    digest = hashlib.sha256(blob).hexdigest()[:8]
    print("font=%s size=%d len=%d hash=%s" % (Path(path).name, size, len(blob), digest))
    return ImageFont.truetype(str(path), size)


def wrap(draw, text, font, max_width):
    """Greedy word wrap; returns a list of lines, each fitting max_width."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        trial = (current + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_lines(draw, xy, lines, font, fill, leading):
    """Draw stacked lines starting at xy; returns the y after the last line."""
    x, y = xy
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += leading
    return y


def fit_or_raise(draw, text, font, max_width, max_lines, what):
    """Wrap text and fail fast when it does not fit its budget."""
    lines = wrap(draw, text, font, max_width)
    if len(lines) > max_lines:
        raise ValueError("%s needs %d lines, budget %d: %r" % (what, len(lines), max_lines, text))
    for line in lines:
        if draw.textlength(line, font=font) > max_width:
            raise ValueError("%s line too wide: %r" % (what, line))
    return lines


def main():
    with open(DATA_PATH, encoding="utf-8") as fh:
        data = json.load(fh)

    canvas = Image.new("RGB", CANVAS, PAPER)
    draw = ImageDraw.Draw(canvas)

    serif46 = load_font(SERIF_BOLD, 46)
    serif32 = load_font(SERIF_BOLD, 32)
    sans18 = load_font(SANS_BOLD, 18)
    sans15 = load_font(SANS_BOLD, 15)
    sans14 = load_font(SANS, 14)
    sans13 = load_font(SANS_BOLD, 13)
    sans12 = load_font(SANS, 12)
    sans12b = load_font(SANS_BOLD, 12)
    sans20 = load_font(SANS_BOLD, 20)

    # ---- masthead ---------------------------------------------------
    draw.rectangle([0, 0, 1024, 108], fill=NAVY)
    title = "THE WORLD IN ONE DAY"
    tw = draw.textlength(title, font=serif46)
    draw.text(((1024 - tw) / 2, 12), title, font=serif46, fill=WHITE)
    sub = "SUNDAY, NOVEMBER 29, 2026  ·  13 DATED STORIES  ·  9 REGIONS"
    sw = draw.textlength(sub, font=sans15)
    draw.text(((1024 - sw) / 2, 72), sub, font=sans15, fill=HERO_KICKER)
    draw.rectangle([0, 108, 1024, 112], fill=GOLD)

    # ---- hero: Hormuz ----------------------------------------------
    hx0, hy0, hx1, hy1 = MARGIN, 122, 1024 - MARGIN, 348
    draw.rectangle([hx0, hy0, hx1, hy1], fill=HERO_BG)
    hero = data["hero"]
    draw.text((hx0 + 18, hy0 + 14), "%s · %s" % (hero["region"], hero["event_date"]),
              font=sans12b, fill=HERO_KICKER)
    hero_lines = fit_or_raise(draw, hero["headline"], serif32, hx1 - hx0 - 36, 2, "hero headline")
    draw_lines(draw, (hx0 + 18, hy0 + 38), hero_lines, serif32, WHITE, 38)
    deck_lines = fit_or_raise(draw, hero["deck"], sans14, hx1 - hx0 - 36, 2, "hero deck")
    draw_lines(draw, (hx0 + 18, hy0 + 122), deck_lines, sans14, (226, 224, 218), 19)
    chip = hero["stat"]
    chip_w = draw.textlength(chip, font=sans12b) + 24
    draw.rectangle([hx0 + 18, hy1 - 40, hx0 + 18 + chip_w, hy1 - 12], fill=GOLD)
    draw.text((hx0 + 30, hy1 - 36), chip, font=sans12b, fill=HERO_BG)
    src = "Sources: " + hero["sources"]
    draw.text((hx0 + 18 + chip_w + 14, hy1 - 36), src, font=sans12, fill=(200, 198, 192))

    # ---- leads: Spain (warm) + Taiwan (cool) ------------------------
    ly0, ly1 = 362, 576
    card_w = (1024 - 2 * MARGIN - GUTTER) // 2
    lead_specs = [(MARGIN, SPAIN_BG, data["leads"][0]), (MARGIN + card_w + GUTTER, TAIWAN_BG, data["leads"][1])]
    for lx0, bg, lead in lead_specs:
        lx1 = lx0 + card_w
        draw.rectangle([lx0, ly0, lx1, ly1], fill=bg)
        draw.rectangle([lx0, ly0, lx1, ly0 + 4], fill=NAVY)
        draw.text((lx0 + 16, ly0 + 14), "%s · %s" % (lead["region"], lead["event_date"]),
                  font=sans12b, fill=NAVY)
        head_lines = fit_or_raise(draw, lead["headline"], sans18, card_w - 32, 2, "lead headline")
        y = draw_lines(draw, (lx0 + 16, ly0 + 40), head_lines, sans18, INK, 23)
        deck_lines = fit_or_raise(draw, lead["deck"], sans14, card_w - 32, 3, "lead deck")
        draw_lines(draw, (lx0 + 16, y + 8), deck_lines, sans14, (52, 54, 60), 19)
        draw.text((lx0 + 16, ly1 - 30), "Sources: " + lead["sources"], font=sans12, fill=MUTED)

    # ---- numbers band ------------------------------------------------
    by0, by1 = 590, 654
    draw.rectangle([MARGIN, by0, 1024 - MARGIN, by1], fill=BAND_BG)
    cell_w = (1024 - 2 * MARGIN) // 5
    for i, item in enumerate(data["numbers"]):
        cx0 = MARGIN + i * cell_w
        if i:
            draw.line([cx0, by0 + 10, cx0, by1 - 10], fill=(60, 72, 96), width=1)
        fig = item["figure"]
        fw = draw.textlength(fig, font=sans20)
        draw.text((cx0 + (cell_w - fw) / 2, by0 + 6), fig, font=sans20, fill=HERO_KICKER)
        label_lines = fit_or_raise(draw, item["label"], sans12, cell_w - 16, 2, "numbers label")
        ly = by0 + 34
        for line in label_lines:
            lw = draw.textlength(line, font=sans12)
            draw.text((cx0 + (cell_w - lw) / 2, ly), line, font=sans12, fill=WHITE)
            ly += 14

    # ---- briefs ------------------------------------------------------
    draw.text((MARGIN, 668), "THE DAY IN BRIEF", font=sans13, fill=NAVY)
    draw.line([MARGIN + 150, 678, 1024 - MARGIN, 678], fill=RULE, width=1)
    briefs = data["briefs"]
    col_w = (1024 - 2 * MARGIN - GUTTER) // 2
    row_h = 46
    for i, brief in enumerate(briefs):
        col = i % 2
        row = i // 2
        bx0 = MARGIN + col * (col_w + GUTTER)
        by = 690 + row * row_h
        head = "%s · %s" % (brief["region"], brief["event_date"])
        draw.text((bx0, by), head, font=sans12b, fill=NAVY)
        body_lines = fit_or_raise(draw, brief["text"], sans12, col_w, 2, "brief text")
        draw_lines(draw, (bx0, by + 16), body_lines, sans12, INK, 15)
        draw.text((bx0 + col_w - draw.textlength(brief["sources"], font=sans12), by),
                  brief["sources"], font=sans12, fill=MUTED)

    # ---- footer: DATE CHECK (left) + score block (right) -------------
    fy0 = 930
    draw.line([MARGIN, fy0, 1024 - MARGIN, fy0], fill=RULE, width=2)
    check = "DATE CHECK — " + data["date_check"]
    check_lines = fit_or_raise(draw, check, sans12, 620, 2, "date check")
    draw_lines(draw, (MARGIN, fy0 + 10), check_lines, sans12, INK, 15)
    draw.text((MARGIN, fy0 + 44), data["sources_line"], font=sans12, fill=MUTED)
    bar = data["live_dev_bar"]
    score_text = "SKOR JURI · RANK #%d — %s" % (bar["rank"], bar["judge"])
    score_w = max(draw.textlength(score_text, font=sans13) + 28,
                  draw.textlength("live dev bar · %s · dev, not final" % bar["pulled_wib"], font=sans12) + 28)
    sx0 = 1024 - MARGIN - score_w
    draw.rectangle([sx0, fy0 + 8, 1024 - MARGIN, fy0 + 62], fill=NAVY)
    draw.text((sx0 + 14, fy0 + 14), score_text, font=sans13, fill=HERO_KICKER)
    draw.text((sx0 + 14, fy0 + 36),
              "live dev bar · %s · dev, not final" % bar["pulled_wib"],
              font=sans12, fill=WHITE)

    canvas.save(OUT_PATH, format="PNG")
    blob = OUT_PATH.read_bytes()
    print("rendered entry.png len=%d sha256=%s" % (len(blob), hashlib.sha256(blob).hexdigest()))
    if len(blob) > 1048576:
        raise ValueError("entry.png exceeds 1 MiB: %d" % len(blob))
    if canvas.size != (1024, 1024):
        raise ValueError("canvas is not 1024x1024: %r" % (canvas.size,))


if __name__ == "__main__":
    main()
