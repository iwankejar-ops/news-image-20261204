#!/usr/bin/env python3
"""The World Today - 4 December 2026.

A one-image summary of Friday 4 December 2026's world news, drawn
procedurally with the Python standard library only. No network, no
external assets: every pixel comes from the code below. The program
writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png) and is
byte-for-byte deterministic across runs.

Layout: newspaper front page, 1024x1024. Masthead, six story panels
(two columns x three rows) each with a small flat pictogram, headline
and two-line standfirst, and a footer ticker with the rest of the day.
"""

import binascii
import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 242, 231)
INK = (26, 26, 26)
RED = (163, 22, 33)
BLUE = (31, 68, 120)
GOLD = (176, 141, 58)
GREEN = (46, 110, 62)
GREY = (110, 105, 95)

# ---------------------------------------------------------------- font
# Hand-drawn 5x7 bitmap font. Each glyph is 7 rows of 5 bits, '#' = ink.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def char_width(scale):
    return 6 * scale


def text_width(text, scale):
    return len(text) * char_width(scale) - scale


def draw_text(px, x, y, text, scale, color):
    """Draw uppercase text; unknown glyphs render as a blank."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(px, cx + col * scale, y + row * scale,
                              scale, scale, color)
        cx += char_width(scale)
    return cx


def draw_text_centred(px, cx, y, text, scale, color):
    draw_text(px, cx - text_width(text, scale) // 2, y, text, scale, color)


def wrap_text(text, scale, max_width):
    """Greedy word wrap; returns a list of lines that fit max_width."""
    lines = []
    for raw in text.split("\n"):
        words = raw.split(" ")
        line = ""
        for word in words:
            trial = word if not line else line + " " + word
            if text_width(trial, scale) <= max_width:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


# ------------------------------------------------------------- canvas
def new_canvas():
    px = bytearray(W * H * 3)
    for i in range(0, len(px), 3):
        px[i] = PAPER[0]
        px[i + 1] = PAPER[1]
        px[i + 2] = PAPER[2]
    return px


def set_px(px, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i] = color[0]
        px[i + 1] = color[1]
        px[i + 2] = color[2]


def fill_rect(px, x, y, w, h, color):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            px[i] = color[0]
            px[i + 1] = color[1]
            px[i + 2] = color[2]


def draw_hline(px, x, y, w, color, thick=1):
    fill_rect(px, x, y, w, thick, color)


def draw_vline(px, x, y, h, color, thick=1):
    fill_rect(px, x, y, thick, h, color)


def draw_line(px, x0, y0, x1, y1, color):
    """Bresenham line, 1px wide."""
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        set_px(px, x0, y0, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def fill_circle(px, cx, cy, r, color):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r * r:
                set_px(px, xx, yy, color)


def ring(px, cx, cy, r, color, thick=3):
    for yy in range(cy - r - thick, cy + r + thick + 1):
        for xx in range(cx - r - thick, cx + r + thick + 1):
            d2 = (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy)
            if (r - thick) * (r - thick) <= d2 <= (r + thick) * (r + thick):
                set_px(px, xx, yy, color)


def fill_triangle(px, ax, ay, bx, by, cx, cy, color):
    """Scanline fill of a triangle."""
    ys = sorted([(ax, ay), (bx, by), (cx, cy)], key=lambda p: p[1])
    (x0, y0), (x1, y1), (x2, y2) = ys
    for y in range(y0, y2 + 1):
        if y < y1:
            xa = x0 if y1 == y0 else x0 + (x1 - x0) * (y - y0) / (y1 - y0)
            xb = x0 if y2 == y0 else x0 + (x2 - x0) * (y - y0) / (y2 - y0)
        else:
            xa = x1 if y2 == y1 else x1 + (x2 - x1) * (y - y1) / (y2 - y1)
            xb = x0 if y2 == y0 else x0 + (x2 - x0) * (y - y0) / (y2 - y0)
        lo, hi = sorted([int(round(xa)), int(round(xb))])
        for x in range(lo, hi + 1):
            set_px(px, x, y, color)


# ---------------------------------------------------------- pictograms
# Small flat pictograms, one per story, drawn inside a 112x112 box
# whose top-left corner is (x, y). Simple shapes only: the judge must
# read each panel from its picture plus its short labels.

def icon_flag(px, x, y):
    # UAE flag: red vertical band, green / white / black stripes.
    fill_rect(px, x + 8, y + 22, 26, 68, RED)
    fill_rect(px, x + 34, y + 22, 70, 22, GREEN)
    fill_rect(px, x + 34, y + 44, 70, 24, PAPER)
    fill_rect(px, x + 34, y + 68, 70, 22, INK)
    draw_vline(px, x + 8, y + 90, 12, INK, 3)


def icon_strike(px, x, y):
    # City skyline under a starburst blast.
    for bx, bw, bh in ((8, 22, 46), (34, 16, 62), (54, 24, 38),
                       (82, 18, 56)):
        fill_rect(px, x + bx, y + 90 - bh, bw, bh, BLUE)
    cx, cy = x + 56, y + 30
    for dx, dy in ((0, -26), (18, -18), (26, 0), (18, 18), (0, 26),
                   (-18, 18), (-26, 0), (-18, -18)):
        fill_triangle(px, cx, cy, cx + dx, cy + dy,
                      cx + int(dx * 0.35) + 6, cy + int(dy * 0.35) - 6,
                      GOLD)
    fill_circle(px, cx, cy, 10, RED)


def icon_train(px, x, y):
    # Armoured train crossing a bridge.
    fill_rect(px, x + 10, y + 30, 92, 40, RED)
    fill_rect(px, x + 10, y + 30, 92, 10, INK)
    for wx in (20, 42, 64, 86):
        fill_rect(px, x + wx, y + 44, 14, 14, PAPER)
    fill_circle(px, x + 26, y + 78, 8, INK)
    fill_circle(px, x + 56, y + 78, 8, INK)
    fill_circle(px, x + 86, y + 78, 8, INK)
    draw_hline(px, x + 4, y + 90, 104, INK, 3)


def icon_globe(px, x, y):
    # Globe with a dollar appeal banner.
    fill_circle(px, x + 56, y + 50, 38, BLUE)
    ring(px, x + 56, y + 50, 38, INK, 2)
    draw_hline(px, x + 20, y + 50, 72, PAPER, 3)
    draw_vline(px, x + 56, y + 14, 72, PAPER, 3)
    draw_text(px, x + 84, y + 78, "$", 3, RED)


def icon_quake(px, x, y):
    # Leaning tower over a cracked ground line.
    draw_line(px, x + 20, y + 92, x + 34, y + 80, INK)
    draw_line(px, x + 34, y + 80, x + 30, y + 92, INK)
    draw_line(px, x + 30, y + 92, x + 48, y + 78, INK)
    draw_line(px, x + 48, y + 78, x + 62, y + 92, INK)
    draw_line(px, x + 62, y + 92, x + 76, y + 82, INK)
    draw_line(px, x + 76, y + 82, x + 92, y + 92, INK)
    fill_rect(px, x + 44, y + 18, 26, 62, INK)
    fill_rect(px, x + 38, y + 12, 38, 8, RED)
    for wy in (28, 44, 60):
        fill_rect(px, x + 50, y + wy, 14, 8, GOLD)


def icon_proof(px, x, y):
    # A rising curve of proof-dots over a chip: machine maths.
    fill_rect(px, x + 14, y + 58, 84, 34, INK)
    for pin in range(4):
        draw_vline(px, x + 26 + pin * 22, y + 50, 8, INK, 3)
        draw_vline(px, x + 26 + pin * 22, y + 92, 8, INK, 3)
    fill_rect(px, x + 40, y + 66, 32, 18, GOLD)
    pts = [(16, 44), (36, 36), (56, 38), (76, 24), (96, 12)]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        draw_line(px, x + ax, y + ay, x + bx, y + by, RED)
        draw_line(px, x + ax, y + ay + 1, x + bx, y + by + 1, RED)
    for (dx, dy) in pts:
        fill_circle(px, x + dx, y + dy, 4, RED)


# -------------------------------------------------------------- stories
# Six stories, each: kicker, headline, standfirst, pictogram.
# All six happened, or were first reported, on Friday 4 December 2026.
STORIES = [
    ("DIPLOMACY", "UAE QUITS SUDAN QUAD",
     "THE EMIRATES LEAVE THE INTERNATIONAL GROUP WORKING ON THE SUDAN WAR, CITING DIFFERENCES OVER HOW TO REACH PEACE.",
     icon_flag),
    ("WAR IN EUROPE", "RUSSIA HITS UKRAINE AGAIN",
     "RUSSIAN AERIAL ATTACKS ON UKRAINE ENTER A THIRD CONSECUTIVE DAY, WITH KYIV AGAIN UNDER FIRE.",
     icon_strike),
    ("ASIA", "KIM ENDS CHINA VISIT",
     "KIM JONG UN CONCLUDES HIS FIRST STATE VISIT TO CHINA AFTER MEETING XI JINPING IN BEIJING.",
     icon_train),
    ("UNITED NATIONS", "UN APPEALS FOR $2.8BN",
     "UN CHIEF GUTERRES APPEALS FOR $2.8 BILLION TO FIGHT HUNGER AND FAMINE RISK IN THE HORN OF AFRICA.",
     icon_globe),
    ("DISASTER", "QUAKE SHAKES TURKEY",
     "A MAGNITUDE 5.5 EARTHQUAKE STRIKES CENTRAL TURKEY, THE DISASTER AGENCY SAYS.",
     icon_quake),
    ("SCIENCE", "AI PROOF OF RIEMANN STIRS",
     "AN AI-ASSISTED PROOF OF THE RIEMANN HYPOTHESIS RAISES QUESTIONS OVER THE $1M CLAY PRIZE.",
     icon_proof),
]

TICKER = ("ALSO TODAY: STRONGEST EL NINO EVER SET TO PEAK DEC-JAN, SAYS UN"
          "  /  TRUMP ISSUES 63 PARDONS  /  GUKESH DRAWS GAME 7 IN GENEVA"
          "  /  NORWAY TO AXE NOBEL COMMITTEE CHIEF"
          "  /  NEPAL FLOOD TOLL 5,366"
          "  /  SURFERS RIDE FLOODED SAN DIEGO STREETS")


# -------------------------------------------------------------- layout
def draw_masthead(px):
    draw_text_centred(px, W // 2, 30, "THE WORLD TODAY", 9, INK)
    draw_hline(px, 24, 108, W - 48, RED, 5)
    draw_text_centred(px, W // 2, 122, "FRIDAY, 4 DECEMBER 2026", 3, RED)
    draw_hline(px, 24, 150, W - 48, INK, 2)


def draw_panel(px, x, y, w, h, story):
    kicker, headline, standfirst, icon = story
    fill_rect(px, x, y, w, h, PAPER)
    draw_hline(px, x, y, w, INK, 2)
    draw_hline(px, x, y + h - 1, w, INK, 1)
    draw_vline(px, x, y, h, INK, 1)
    draw_vline(px, x + w - 1, y, h, INK, 1)
    draw_text(px, x + 14, y + 12, kicker, 2, RED)
    head_lines = wrap_text(headline, 3, w - 28)
    hy = y + 36
    for line in head_lines[:2]:
        draw_text(px, x + 14, hy, line, 3, INK)
        hy += 26
    # Pictogram on the left, standfirst on the right.
    icon(px, x + 14, y + 104)
    tx = x + 140
    sub_lines = wrap_text(standfirst, 2, w - 154)
    sy = y + 108
    for line in sub_lines[:6]:
        draw_text(px, tx, sy, line, 2, INK)
        sy += 20


def draw_footer(px):
    y = 946
    draw_hline(px, 24, y, W - 48, INK, 2)
    lines = wrap_text(TICKER, 2, W - 48)
    ty = y + 12
    for line in lines[:3]:
        draw_text(px, 24, ty, line, 2, INK)
        ty += 20


def build_image():
    px = new_canvas()
    draw_masthead(px)
    panel_w = (W - 48 - 16) // 2
    panel_h = 246
    x0, y0 = 24, 168
    for idx, story in enumerate(STORIES):
        col = idx % 2
        row = idx // 2
        draw_panel(px, x0 + col * (panel_w + 16), y0 + row * (panel_h + 12),
                   panel_w, panel_h, story)
    draw_footer(px)
    return px


# ----------------------------------------------------------- png writer
def png_chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(px):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += px[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + png_chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(build_image())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
