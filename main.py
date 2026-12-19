#!/usr/bin/env python3
"""Night Shift Operator - retro-futuristic mission patch (final round).

Three original candidates were drafted in-session; only the sharpest is built:

A. CHOSEN - "One Eye on the Dark": a single cream operator head with one huge
   amber eye, embraced by a fat crescent moon, inside a stitched circular
   patch. One silhouette, three colours plus cream, two lines of huge type.
   It reads at sleeve size because nothing in it is smaller than the eye.
B. REJECTED - a control-room switchboard of dials, toggles and a wall clock
   reading 03:47. Specific, but every detail dies at patch size and the
   focal point dissolves into clutter - the failure mode to avoid.
C. REJECTED - a rocket on an orbit ring over a striped planet. Instantly
   "space agency", but the operator (the actual subject) vanishes and the
   image could badge any mission at all.

Stdlib only: the PNG is encoded by hand (zlib + struct) so the program runs
anywhere python3 does, with no imaging library to be missing in a sandbox.
Deterministic: no clock, no randomness, no network. Writes entry.png into
$MAKEFUN_OUTPUT_DIR (falling back to /output, then the current directory).
"""

import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor, box-downsampled for clean edges

# --- palette: deliberate, high contrast, mid-century screen print ---------
INK = (7, 11, 31)        # near-black blue, the ground outside the patch
NAVY = (16, 27, 61)      # patch field
CREAM = (246, 231, 199)  # moon, head, banner
AMBER = (255, 176, 32)   # the one eye, antenna star
EMBER = (232, 84, 40)    # rings, collar, ribbon tails
TEAL = (32, 178, 170)    # one accent only: chest light + two stars

CX = CY = SIZE // 2

# --- chunky 5x7 bitmap type, drawn as solid blocks so it stays crisp -----
GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    " ": ("00000",) * 7,
}


def text_mask(text, scale, tracking=1):
    """Return (width, height, set of filled (x, y) cells) for one line."""
    cells = set()
    advance = (5 + tracking) * scale
    for index, char in enumerate(text):
        glyph = GLYPHS[char]
        origin_x = index * advance
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            cells.add((origin_x + col * scale + dx,
                                       row * scale + dy))
    width = len(text) * advance - tracking * scale
    return width, 7 * scale, cells


def placed_mask(text, scale, centre_x, top_y, tracking=1):
    width, _height, cells = text_mask(text, scale, tracking)
    left = centre_x - width // 2
    return {(left + x, top_y + y) for x, y in cells}


# Banner line and sub-line, huge on purpose: legibility is a scored criterion.
TITLE_MASK = placed_mask("NIGHT SHIFT", 9, CX, 740)
SUB_MASK = placed_mask("OPERATOR", 7, CX, 848, tracking=2)

# Four-point sparkle stars: (x, y, arm length, colour). Few, and big.
STARS = (
    (238, 300, 34, CREAM),
    (796, 262, 40, AMBER),
    (828, 470, 26, TEAL),
    (206, 540, 24, AMBER),
    (716, 612, 22, CREAM),
)


def in_rounded_rect(x, y, x0, y0, x1, y1, radius):
    if x < x0 or x > x1 or y < y0 or y > y1:
        return False
    near_x = x0 + radius if x < x0 + radius else (
        x1 - radius if x > x1 - radius else x)
    near_y = y0 + radius if y < y0 + radius else (
        y1 - radius if y > y1 - radius else y)
    return (x - near_x) ** 2 + (y - near_y) ** 2 <= radius * radius


def _near_segment(x, y, x0, y0, x1, y1, half_width):
    vx, vy = x1 - x0, y1 - y0
    t = ((x - x0) * vx + (y - y0) * vy) / (vx * vx + vy * vy)
    t = max(0.0, min(1.0, t))
    return (x - (x0 + t * vx)) ** 2 + (y - (y0 + t * vy)) ** 2 <= half_width ** 2


def in_sparkle(x, y, sx, sy, arm):
    dx, dy = abs(x - sx), abs(y - sy)
    return dx + dy * 3 <= arm or dy + dx * 3 <= arm


def colour_at(x, y):
    """Colour of one point in 1024-space. Layers, back to front."""
    dx, dy = x - CX, y - CY
    dist2 = dx * dx + dy * dy

    # Outside the patch: plain ink ground.
    if dist2 > 484 * 484:
        return INK
    # Patch rings: cream edge, ember ring, then the navy field.
    if dist2 > 458 * 458:
        return CREAM
    if dist2 > 436 * 436:
        return EMBER
    colour = NAVY
    # Stitched seam just inside the field: dashed cream circle, kept clear
    # of the lettering zone at the bottom so no dash crosses a glyph.
    if 416 * 416 < dist2 <= 428 * 428 and y < 700:
        segment = int((dx + 1024) // 64) + int((dy + 1024) // 64)
        if segment % 2 == 0:
            return CREAM

    # Fat crescent moon embracing the head from the upper left, with two
    # navy craters so the cream mass is not a blank cut-out.
    if (x - 392) ** 2 + (y - 428) ** 2 <= 272 * 272:
        if (x - 492) ** 2 + (y - 372) ** 2 > 248 * 248:
            colour = CREAM
            if (x - 188) ** 2 + (y - 428) ** 2 <= 17 * 17:
                colour = NAVY
            if (x - 232) ** 2 + (y - 562) ** 2 <= 12 * 12:
                colour = NAVY

    for sx, sy, arm, star_colour in STARS:
        if in_sparkle(x, y, sx, sy, arm):
            colour = star_colour

    # Antenna: stem, then an amber diamond star on top.
    if 505 <= x <= 519 and 232 <= y <= 316:
        colour = CREAM
    if abs(x - CX) + abs(y - 196) <= 42:
        colour = AMBER
    if abs(x - CX) + abs(y - 196) <= 18:
        colour = EMBER

    # Ear caps, then the head itself: one bold cream silhouette.
    if (x - 366) ** 2 + (y - 452) ** 2 <= 44 * 44:
        colour = EMBER
    if (x - 658) ** 2 + (y - 452) ** 2 <= 44 * 44:
        colour = EMBER
    if in_rounded_rect(x, y, 376, 308, 648, 592, 84):
        colour = CREAM
        # Navy visor band.
        if in_rounded_rect(x, y, 412, 386, 612, 486, 50):
            colour = NAVY
            # The one huge amber eye, with a cream glint.
            if (x - CX) ** 2 + (y - 436) ** 2 <= 44 * 44:
                colour = AMBER
            if (x - 496) ** 2 + (y - 420) ** 2 <= 13 * 13:
                colour = CREAM
            if (x - CX) ** 2 + (y - 436) ** 2 <= 15 * 15:
                colour = NAVY
            # The eye is also the shift clock, stopped at 03:47: a short
            # hour hand toward four, a long minute hand toward the 47.
            if (x - CX) ** 2 + (y - 436) ** 2 <= 44 * 44:
                if _near_segment(x, y, CX, 436, CX + 25, 436 + 19, 4.5):
                    colour = NAVY
                if _near_segment(x, y, CX, 436, CX - 31, 436 - 27, 4.5):
                    colour = NAVY
        # Mouth grille: three short navy slits.
        if 468 <= x <= 556 and 522 <= y < 534:
            colour = NAVY
        if 468 <= x <= 556 and 544 <= y < 556:
            colour = NAVY

    # Collar / shoulders: ember trapezoid with a teal chest light.
    if 584 <= y <= 724:
        half = 108 + (y - 584) * 9 // 10
        if abs(dx) <= half:
            colour = EMBER
    if (x - CX) ** 2 + (y - 648) ** 2 <= 30 * 30:
        colour = NAVY
    if abs(x - CX) + abs(y - 648) <= 19:
        colour = TEAL

    # Banner ribbon across the lower patch, clipped to the field circle so
    # its corners never spill over the rings; ember tails at both ends.
    if 716 <= y <= 828 and dist2 <= 436 * 436:
        if 150 <= x <= 874:
            colour = EMBER if (x < 196 or x > 828) else CREAM
    cell = (int(x), int(y))
    if cell in TITLE_MASK:
        colour = NAVY
    if cell in SUB_MASK:
        colour = AMBER
    return colour


def render():
    """Render at SS x SIZE and box-downsample to SIZE x SIZE RGB rows."""
    rows = []
    for out_y in range(SIZE):
        row = bytearray()
        for out_x in range(SIZE):
            r = g = b = 0
            for sy in range(SS):
                y = out_y + (sy + 0.5) / SS
                for sx in range(SS):
                    x = out_x + (sx + 0.5) / SS
                    pr, pg, pb = colour_at(x, y)
                    r += pr
                    g += pg
                    b += pb
            n = SS * SS
            row += bytes((r // n, g // n, b // n))
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or (
        "/output" if os.path.isdir("/output") else ".")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as handle:
        handle.write(png_bytes(render()))
    print("wrote", path)


if __name__ == "__main__":
    main()
