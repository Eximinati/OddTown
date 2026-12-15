"""Paint the panorama scenery behind the storybook sets (original, procedural: numpy + Pillow, no outside art).

    python tools/paint_backdrops.py [name ...] [--sheet]     -> assets/textures/backdrops/<name>.png

Each picture wraps a full circle round a stage (blender/backdrop.py), so it tiles left to right. The bottom edge is
ELEV_LO degrees below eye level and the top edge ELEV_HI above it: layers are placed by those degrees, far to near,
with mist between them.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "textures" / "backdrops"
W, H = 6144, 2048
ELEV_LO, ELEV_HI = -16.0, 44.0


def row(elev):
    """Picture row (float) of an elevation in degrees."""
    return (ELEV_HI - elev) / (ELEV_HI - ELEV_LO) * H


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0


def noise(rng, w, h, cell_x, cell_y):
    """Smooth value noise, periodic left to right, in 0..1."""
    nx, ny = max(2, w // cell_x), max(2, h // cell_y + 2)
    g = rng.random((ny, nx)).astype(np.float32)
    x = np.arange(w, dtype=np.float32) * nx / w
    y = np.arange(h, dtype=np.float32) / cell_y
    x0, y0 = x.astype(int), np.minimum(y.astype(int), ny - 2)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    x1 = (x0 + 1) % nx
    top = g[y0][:, x0] * (1 - fx) + g[y0][:, x1] * fx
    bot = g[y0 + 1][:, x0] * (1 - fx) + g[y0 + 1][:, x1] * fx
    return top * (1 - fy[:, None]) + bot * fy[:, None]


def fbm(rng, w, h, cell_x, cell_y, octaves=5):
    out, amp, total = np.zeros((h, w), np.float32), 1.0, 0.0
    for o in range(octaves):
        out += amp * noise(rng, w, h, max(2, cell_x >> o), max(2, cell_y >> o))
        total += amp
        amp *= 0.55
    return out / total


def line_noise(rng, cell, octaves=4):
    return fbm(rng, W, 2, cell, 2, octaves)[0]


def over(img, colour, alpha):
    img += (colour - img) * np.clip(alpha, 0, 1)[..., None]


def sky(stops):
    """stops: [(elevation, colour)] bottom to top."""
    elev = ELEV_HI - (np.arange(H) + 0.5) / H * (ELEV_HI - ELEV_LO)
    cols = np.stack([np.interp(elev, [s[0] for s in stops], [rgb(s[1])[c] for s in stops]) for c in range(3)], 1)
    return np.repeat(cols[:, None, :], W, 1).astype(np.float32)


def disc(img, az, elev, radius_deg, colour, halo, halo_strength=0.7, craters=None, rng=None):
    px_per_deg = H / (ELEV_HI - ELEV_LO)
    cx, cy, r = (az % 360) / 360 * W, row(elev), radius_deg * px_per_deg
    x = np.arange(W, dtype=np.float32)
    dx = (x - cx + W / 2) % W - W / 2
    y = np.arange(H, dtype=np.float32) - cy
    d = np.sqrt(dx[None, :] ** 2 + y[:, None] ** 2)
    over(img, rgb(halo), halo_strength * np.exp(-np.clip(d - r, 0, None) / (r * 1.4)))
    body = np.clip(r - d, 0, 1)
    face = rgb(colour)[None, None, :] * np.ones((H, W, 3), np.float32)
    if craters:
        n = fbm(rng, W, H, 90, 90)
        face *= (0.86 + 0.28 * np.clip((n - 0.35) * 2.2, 0, 1))[..., None]
    img += (np.clip(face, 0, 1) - img) * body[..., None]


def clouds(img, rng, elev_lo, elev_hi, colour, shade, cover=0.55, soft=0.22, cell=(620, 130), opacity=0.95):
    """A band of puffy clouds: lit on top, shaded underneath."""
    y0, y1 = int(row(elev_hi)), int(min(H, row(elev_lo)))
    h = y1 - y0
    n = fbm(rng, W, h + 40, cell[0], cell[1], 6)
    env = np.sin(np.linspace(0, math.pi, h)).astype(np.float32)[:, None] ** 0.6
    a = np.clip((n[:h] * env - (1 - cover) * 0.62) / soft, 0, 1) * opacity
    lit = np.clip((n[:h] - n[26:h + 26]) * 5.0 + 0.55, 0, 1)
    col = rgb(shade) + (rgb(colour) - rgb(shade)) * lit[..., None]
    band = img[y0:y1]
    band += (col - band) * a[..., None]


def ridge(img, rng, base_elev, top_elev, colour, mist, pillars=14, rough=0.6, mist_to=None, snow=None, trees=0, temples=0):
    """One mountain layer of the tall karst kind: steep rounded pillars on a low ridge, mist pooled at its foot.
    Returns the top row of every column (for things standing on it)."""
    base, top = row(base_elev), row(top_elev)
    x = np.arange(W, dtype=np.float32)
    low = base - (base - top) * 0.28 * line_noise(rng, 900)
    crest = low.copy()
    for _ in range(pillars):
        cx = rng.uniform(0, W)
        half = rng.uniform(70, 240)
        tall = rng.uniform(0.35, 1.0)
        d = np.abs((x - cx + W / 2) % W - W / 2) / half
        shape = np.clip(1 - np.clip(d, 0, 1) ** 3.2, 0, 1) ** 0.55
        crest = np.minimum(crest, base - (base - top) * tall * shape - (1 - shape) * 0)
    crest += (line_noise(rng, 70, 5) - 0.5) * 70 * rough
    yy = np.arange(H, dtype=np.float32)[:, None]
    body = np.clip(yy - crest[None, :] + 0.5, 0, 1)
    body[yy[:, 0] > row(ELEV_LO)] = 0
    tex = fbm(rng, W, H, 46, 220, 4)                                        # streaks down the cliffs
    lit = np.clip((np.roll(crest, 9) - crest) / 26.0, -1, 1)                # one side of each pillar catches the light
    shade = (0.84 + 0.32 * tex + 0.10 * lit[None, :])[..., None]
    col = np.clip(rgb(colour) * shade, 0, 1)
    img += (col - img) * body[..., None]
    if snow:
        cap = body * np.clip(1 - (yy - crest[None, :]) / 60.0, 0, 1) * np.clip((tex - 0.42) * 4, 0, 1)
        over(img, rgb(snow), cap * np.clip((base - crest[None, :]) / (base - top + 1) * 2 - 0.6, 0, 1))
    if trees or temples:
        layer = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(layer)
        for _ in range(trees):
            cx = int(rng.uniform(0, W))
            s = rng.uniform(12, 30)
            y = crest[cx] + rng.uniform(2, 36)
            d.line((cx, y, cx, y - s * 1.1), fill=255, width=3)
            for k in range(3):
                yk = y - s * (0.45 + 0.33 * k)
                d.polygon([(cx - s * (0.62 - 0.14 * k), yk + s * 0.18), (cx + s * (0.62 - 0.14 * k), yk + s * 0.18), (cx, yk - s * 0.34)], fill=255)
        over(img, rgb(colour) * 0.62, np.asarray(layer, np.float32) / 255.0)
        layer = Image.new("L", (W, H), 0)
        lamps = Image.new("L", (W, H), 0)
        d, g = ImageDraw.Draw(layer), ImageDraw.Draw(lamps)
        tops = [c for c in range(0, W, 8) if crest[c] < base - (base - top) * 0.45]
        for k in range(temples if tops else 0):
            cx = tops[int((k + rng.uniform(0.1, 0.9)) * len(tops) / temples) % len(tops)]
            pagoda(d, g, cx, crest[cx] + 14, rng.uniform(26, 44), int(rng.integers(3, 6)))
        over(img, rgb(colour) * 0.5, np.asarray(layer, np.float32) / 255.0)
        over(img, rgb("#ffd48a"), np.asarray(lamps, np.float32) / 255.0)
    foot = np.clip((yy - (base - (base - top) * 0.34)) / ((base - top) * 0.34 + 1), 0, 1)
    wisp = fbm(rng, W, H, 520, 70, 4)
    over(img, rgb(mist), foot * (0.55 + 0.9 * wisp) * (mist_to if mist_to is not None else 1.0))
    return crest


def pagoda(d, g, cx, foot, size, tiers):
    """A tiered temple with upturned eaves, drawn into two masks (walls/roofs, lit windows)."""
    y = foot
    for t in range(tiers):
        w, h = size * (1.0 - 0.13 * t), size * 0.52 * (1.0 - 0.07 * t)
        d.rectangle((cx - w * 0.52, y - h, cx + w * 0.52, y), fill=255)
        eave = y - h
        d.polygon([(cx - w * 1.15, eave - h * 0.02), (cx - w * 0.72, eave + h * 0.16), (cx + w * 0.72, eave + h * 0.16),
                   (cx + w * 1.15, eave - h * 0.02), (cx + w * 0.55, eave - h * 0.34), (cx - w * 0.55, eave - h * 0.34)], fill=255)
        for dx in (-0.24, 0.24):
            g.rectangle((cx + w * dx - w * 0.07, y - h * 0.72, cx + w * dx + w * 0.07, y - h * 0.28), fill=215)
        y = eave - h * 0.30
    d.line((cx, y, cx, y - size * 0.55), fill=255, width=max(2, int(size * 0.07)))


def falls(img, rng, crest, base_elev, n, colour):
    """Thin waterfalls down some cliffs."""
    layer = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(layer)
    base = row(base_elev)
    tall = [c for c in range(0, W, 16) if crest[c] < base - 190]
    for k in range(n if tall else 0):
        cx = tall[int(rng.integers(0, len(tall)))] + int(rng.integers(-20, 20))
        y = crest[cx % W] + rng.uniform(40, 90)
        w = rng.uniform(5, 13)
        d.polygon([(cx - w * 0.4, y), (cx + w * 0.4, y), (cx + w, base), (cx - w, base)], fill=225)
    soft = np.asarray(layer.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255.0
    over(img, rgb(colour), soft * (0.55 + 0.45 * fbm(rng, W, H, 6, 160, 3)))


def islands(img, rng, n, elev_lo, elev_hi, rock, grass, mist, blossom=None, temples=True):
    """Floating islands: a flat crown, a ragged rock root, sometimes a temple or a blossom tree on top."""
    for k in range(n):
        layer, top_l, glow = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
        d, t, g = ImageDraw.Draw(layer), ImageDraw.Draw(top_l), ImageDraw.Draw(glow)
        cx = (k + rng.uniform(0.2, 0.8)) * W / n
        cy = row(rng.uniform(elev_lo, elev_hi))
        half = rng.uniform(70, 190)
        pts = [(cx - half, cy)]
        for i in range(1, 12):
            u = i / 12
            pts.append((cx - half + 2 * half * u + rng.uniform(-14, 14), cy + half * 0.95 * math.sin(math.pi * u) * rng.uniform(0.55, 1.15)))
        pts.append((cx + half, cy))
        d.polygon(pts, fill=255)
        t.ellipse((cx - half * 1.05, cy - half * 0.12, cx + half * 1.05, cy + half * 0.13), fill=255)
        if temples and k % 2 == 0:
            pagoda(d, g, cx - half * 0.2, cy - half * 0.05, half * 0.24, 3)
        over(img, rgb(rock) * 1.0, np.asarray(layer, np.float32) / 255.0 * (0.9 + 0.2 * fbm(rng, W, H, 30, 90, 3)))
        over(img, rgb(grass), np.asarray(top_l, np.float32) / 255.0)
        over(img, rgb("#ffd48a"), np.asarray(glow, np.float32) / 255.0)
        if blossom:
            puff = Image.new("L", (W, H), 0)
            p = ImageDraw.Draw(puff)
            for _ in range(70):
                bx, by, br = cx + half * 0.45 + rng.normal(0, half * 0.17), cy - half * 0.36 + rng.normal(0, half * 0.11), rng.uniform(6, 15)
                p.ellipse((bx - br, by - br, bx + br, by + br), fill=255)
            over(img, rgb(blossom), np.asarray(puff, np.float32) / 255.0 * (0.75 + 0.4 * fbm(rng, W, H, 14, 14, 2)))


def cloud_sea(img, rng, top_elev, colour, shade, rows=5):
    """Rows of rolling cloud tops from the horizon down."""
    yy = np.arange(H, dtype=np.float32)[:, None]
    lo = row(ELEV_LO)
    for k in range(rows):
        u = k / max(1, rows - 1)
        base = row(top_elev) + (lo - row(top_elev)) * u * 0.92
        crest = base - (line_noise(rng, 300 + 120 * k) - 0.45) * (70 + 90 * u) - (line_noise(rng, 90) - 0.5) * 30
        a = np.clip((yy - crest[None, :]) / 10.0, 0, 1)
        depth = np.clip((yy - crest[None, :]) / (90 + 120 * u), 0, 1)[..., None]
        col = rgb(colour) + (rgb(shade) - rgb(colour)) * depth
        col = col * (0.94 + 0.12 * fbm(rng, W, H, 260, 60, 4))[..., None]
        img += (np.clip(col, 0, 1) - img) * a[..., None]


def stars(img, rng, n, elev_lo):
    for _ in range(n):
        x, y = int(rng.uniform(1, W - 2)), int(rng.uniform(2, row(elev_lo)))
        v = rng.uniform(0.35, 1.0)
        img[y:y + 2, x:x + 2] = img[y:y + 2, x:x + 2] * (1 - v) + v
        if v > 0.93:
            img[y, x - 2:x + 4] = img[y, x - 2:x + 4] * 0.4 + 0.6
            img[y - 2:y + 4, x] = img[y - 2:y + 4, x] * 0.4 + 0.6


def birds(img, rng, n, elev_lo, elev_hi, colour):
    layer = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y, s = rng.uniform(0, W), row(rng.uniform(elev_lo, elev_hi)), rng.uniform(8, 18)
        d.line((x - s, y - s * 0.4, x, y, x + s, y - s * 0.4), fill=255, width=3, joint="curve")
    over(img, rgb(colour), np.asarray(layer, np.float32) / 255.0)


# ------------------------------------------------------------------ the pictures


def dawn(rng):
    """Spring sunrise over the sect's mountains: gold and rose, waterfalls, temples, a sea of cloud."""
    img = sky([(-16, "#ffe0c2"), (0, "#ffd3ae"), (6, "#ffb4a6"), (15, "#d9a4cf"), (26, "#8f9ee0"), (44, "#4b63b4")])
    disc(img, 140, 8, 2.6, "#fff6d8", "#ffd58a", 0.9)
    clouds(img, rng, 14, 34, "#ffe6dc", "#b98fc4", cover=0.52)
    ridge(img, rng, -2, 17, "#a99ac4", "#ffd9c8", pillars=16, rough=0.5, snow="#fff2ea")
    c = ridge(img, rng, -4, 14, "#7f79aa", "#f7cfd0", pillars=11, temples=7, trees=260)
    falls(img, rng, c, -4, 8, "#fff4ee")
    islands(img, rng, 5, 12, 24, "#6c6390", "#7f9a78", "#f7cfd0", blossom="#ffb3cf")
    c = ridge(img, rng, -7, 7, "#565a86", "#f2c6c4", pillars=9, temples=5, trees=520)
    falls(img, rng, c, -7, 6, "#f4ecff")
    cloud_sea(img, rng, -5.5, "#ffe6da", "#b7a0cc")
    birds(img, rng, 36, 6, 22, "#5a4a70")
    return img


def noon(rng):
    """Clear blue day above the clouds."""
    img = sky([(-16, "#dff1ff"), (0, "#d2ecff"), (8, "#a9d6fb"), (20, "#6fb0f2"), (44, "#2f6fcf")])
    disc(img, 210, 30, 1.8, "#ffffff", "#e6f4ff", 0.8)
    clouds(img, rng, 4, 30, "#ffffff", "#a9c4e8", cover=0.55, cell=(560, 150))
    ridge(img, rng, -2, 15, "#8fb0cf", "#dcefff", pillars=16, rough=0.5, snow="#ffffff")
    c = ridge(img, rng, -4, 12, "#5f8f9c", "#d5ebfa", pillars=11, temples=7, trees=300)
    falls(img, rng, c, -4, 9, "#ffffff")
    islands(img, rng, 6, 10, 26, "#7a7486", "#6fae63", "#d5ebfa", blossom="#ffc0d8")
    ridge(img, rng, -7, 6, "#3f7268", "#c9e4f2", pillars=9, temples=4, trees=640)
    cloud_sea(img, rng, -6, "#ffffff", "#b4cbe8")
    birds(img, rng, 26, 8, 24, "#3b5070")
    return img


def doom(rng):
    """The Demon Lord's sky: black-violet storm, a red sun, burning ridge line."""
    img = sky([(-16, "#ff8a4c"), (0, "#e2503f"), (7, "#9c2b4a"), (18, "#4a1c4c"), (44, "#140c26")])
    disc(img, 180, 17, 5.4, "#ff5340", "#ff2f55", 0.85)
    disc(img, 180, 17, 4.5, "#2a0712", "#2a0712", 0.0)                     # an eclipse: black heart, burning rim
    clouds(img, rng, 16, 44, "#8a3a66", "#150b22", cover=0.66, soft=0.18, cell=(760, 170))
    clouds(img, rng, 6, 20, "#ff6a5c", "#3a1236", cover=0.46, cell=(520, 90), opacity=0.85)
    ridge(img, rng, -2, 15, "#4a2140", "#c2485a", pillars=18, rough=1.1)
    c = ridge(img, rng, -4, 12, "#321632", "#a8364c", pillars=12, rough=1.2, temples=6, trees=120)
    falls(img, rng, c, -4, 7, "#ff8f4a")
    islands(img, rng, 4, 10, 22, "#1d0d24", "#3a1c36", "#a8364c", temples=False)
    ridge(img, rng, -7, 5, "#1a0b1e", "#8f2c3e", pillars=10, rough=1.3, trees=260)
    cloud_sea(img, rng, -6, "#c0495a", "#2a0e2a")
    return img


def starless(rng):
    """Deep blue night with far too many stars and no moon at all (where the moon was: a ring of scattered dust)."""
    img = sky([(-16, "#3a4a86"), (0, "#33437e"), (8, "#24306a"), (22, "#151c4c"), (44, "#070a24")])
    stars(img, rng, 2600, -1)
    clouds(img, rng, 4, 20, "#7486c8", "#202a5c", cover=0.38, cell=(700, 110), opacity=0.7)
    px = H / (ELEV_HI - ELEV_LO)                                            # the hole the moon left
    for _ in range(900):
        a, r = rng.uniform(0, math.tau), rng.normal(4.2, 0.35) * px
        x = int((140 / 360 * W + math.cos(a) * r) % (W - 3))
        y = int(np.clip(row(17) + math.sin(a) * r, 1, H - 4))
        s = int(rng.integers(2, 4))
        img[y:y + s, x:x + s] = rgb("#dfe8ff")
    ridge(img, rng, -2, 16, "#2b3670", "#5767a8", pillars=16, rough=0.5, snow="#8fa2dc")
    ridge(img, rng, -4, 12, "#1c2556", "#465494", pillars=11, temples=9, trees=280)
    islands(img, rng, 5, 11, 23, "#141a3e", "#24346a", "#465494")
    ridge(img, rng, -7, 6, "#0f1638", "#39457e", pillars=9, temples=6, trees=520)
    cloud_sea(img, rng, -6, "#6c7cc0", "#141c46")
    return img


def moonlit(rng):
    """The same kind of night with the moon still out: the moon itself is a 3D thing on the set (the story takes it)."""
    img = sky([(-16, "#6277b8"), (0, "#4d63a8"), (8, "#35488c"), (22, "#1e2a66"), (44, "#0a1034")])
    stars(img, rng, 1500, 0)
    clouds(img, rng, 8, 30, "#c4d2f4", "#2c3a78", cover=0.48, cell=(640, 120), opacity=0.85)
    ridge(img, rng, -2, 16, "#48589a", "#8fa4dc", pillars=16, rough=0.5, snow="#dbe6ff")
    c = ridge(img, rng, -4, 13, "#2f3c74", "#7c92cc", pillars=11, temples=9, trees=280)
    falls(img, rng, c, -4, 8, "#e6efff")
    islands(img, rng, 5, 11, 24, "#222c5c", "#3a5488", "#7c92cc", blossom="#c9a8e8")
    ridge(img, rng, -7, 7, "#18224e", "#647ab6", pillars=9, temples=6, trees=520)
    cloud_sea(img, rng, -5.5, "#b9c9f2", "#2b3870")
    birds(img, rng, 14, 8, 22, "#dbe4ff")
    return img


def storm(rng):
    """The night turning on them: violet storm clouds, lightning, an ember glow low in the east."""
    img = sky([(-16, "#b8567a"), (0, "#8c3f78"), (8, "#54307a"), (20, "#342468"), (44, "#2a1f5a")])
    clouds(img, rng, 16, 44, "#7a5ab4", "#22184a", cover=0.68, soft=0.18, cell=(760, 170))
    bolts, glow_ = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(bolts)
    for k in range(9):
        x, y = (k + rng.uniform(0.2, 0.8)) * W / 9, row(rng.uniform(24, 34))
        pts = [(x, y)]
        while y < row(3):
            x += rng.uniform(-48, 48)
            y += rng.uniform(34, 70)
            pts.append((x, y))
        d.line(pts, fill=255, width=5)
        i = len(pts) // 2
        d.line([pts[i], (pts[i][0] + rng.uniform(40, 110), pts[i][1] + rng.uniform(40, 130))], fill=190, width=3)
    glow_ = bolts.filter(ImageFilter.GaussianBlur(22))
    over(img, rgb("#b98cff"), np.asarray(glow_, np.float32) / 255.0 * 3.0)
    over(img, rgb("#f4ecff"), np.asarray(bolts, np.float32) / 255.0)
    clouds(img, rng, 6, 20, "#e08a96", "#2c1850", cover=0.46, cell=(520, 90), opacity=0.85)
    ridge(img, rng, -2, 14, "#43306c", "#9c5a92", pillars=18, rough=1.0)
    c = ridge(img, rng, -4, 11, "#2c2152", "#7c4684", pillars=12, rough=1.1, temples=5, trees=160)
    falls(img, rng, c, -4, 6, "#d8c4ff")
    islands(img, rng, 4, 10, 22, "#191232", "#3a2c66", "#7c4684", temples=False)
    ridge(img, rng, -7, 5, "#171030", "#64386e", pillars=10, rough=1.2, trees=260)
    cloud_sea(img, rng, -6, "#8f5c9c", "#1d1240")
    birds(img, rng, 24, 6, 18, "#e8dcff")
    return img


PICTURES = {"dawn": (dawn, 11), "noon": (noon, 23), "doom": (doom, 37), "starless": (starless, 41), "moonlit": (moonlit, 53), "storm": (storm, 67)}


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    names = [a for a in argv if not a.startswith("--")] or list(PICTURES)
    for name in names:
        fn, seed = PICTURES[name]
        img = fn(np.random.default_rng(seed))
        Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(OUT / (name + ".png"), optimize=True)
        print("painted", name)
    if "--sheet" in argv:
        sheet = Image.new("RGB", (1536, 512 * len(names)), "white")
        for i, n in enumerate(names):
            sheet.paste(Image.open(OUT / (n + ".png")).resize((1536, 512), Image.LANCZOS), (0, 512 * i))
        sheet.save(ROOT / "renders" / "styles" / "backdrops.png")
        print("sheet renders/styles/backdrops.png")


if __name__ == "__main__":
    main(sys.argv[1:])
