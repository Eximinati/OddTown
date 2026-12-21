"""Style 02 facial states: emotion + intensity + gaze + blink + speech mouth + accent, composited from
registered layers into cached full-face PNGs (host Python, Pillow). The renderer only swaps images.

Ownership: emotion owns brows, eye shape and resting mouth. Gaze moves the eyes. Blink replaces eye opening only.
Speech (dialogue assigned to that actor, never narration) replaces the mouth only.
Directions are in picture space: "left" = toward the viewer's left.

    python bounce/core/face_state.py            # self-check
    python bounce/core/face_state.py --sheet D  # expression sheets (flat art) into folder D
"""
import hashlib
import json
import math
import os
import random
import sys
import threading

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import styles  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE = os.path.join(ROOT, "assets", "style02", "face_cache")
VERSION = "1a.3"          # bump when drawing code changes: it is part of every cache name

S = 2048                  # drawing canvas; saved at 1024
LX, RX, EY, MY = 839, 1208, 1013, 1341
INK = (24, 20, 22, 255)
WHITE = (250, 250, 252, 255)
MOUTH = (64, 24, 30, 255)
TONGUE = (222, 104, 112, 255)
SWEAT = (150, 212, 238, 255)
BLUSH = (232, 96, 96, 105)

GAZES = {"center": (0, 0), "left": (-54, 0), "right": (54, 0), "up": (0, -40), "down": (0, 40)}
BLINKS = ("open", "half", "closed")
MOUTHS = ("rest", "small", "wide", "round", "closed")      # "rest" = the emotion's own mouth
ACCENTS = ("none", "sweat", "blush", "tear")
SNAP = {"surprised", "shocked", "scared", "furious", "excited"}   # no in-between: the reaction is the point


def _e(w=56, h=108, dy=0, top=0.0, ang=0.0, bot=0.0, kind="pill", pr=0):
    return dict(w=w, h=h, dy=dy, top=top, ang=ang, bot=bot, kind=kind, pr=pr)


def _b(dy=-185, tilt=0.0, curve=14, w=152, th=28):
    """dy from eye centre; tilt > 0 lowers the INNER end (anger), < 0 raises it (worry)."""
    return dict(dy=dy, tilt=tilt, curve=curve, w=w, th=th)


# name: eyes (L, R), brows (L, R or None), mouth, default accent
def _x(eyes=None, brows=None, mouth=("arc", 471, 78, -4, 0, 26), accent="none"):
    eyes = eyes or _e()
    el, er = eyes if isinstance(eyes, tuple) else (eyes, eyes)
    bl, br = brows if isinstance(brows, tuple) else (brows, brows)
    return dict(eyes=(el, er), brows=(bl, br), mouth=mouth, accent=accent)


EXPRESSIONS = {
    "neutral": _x(),
    "happy": _x(_e(58, 114, -8), None, ("arc", 655, 174, -26, 0, 28)),
    "happy+": _x(_e(kind="smile", w=84), _b(-190, -4, 26), ("open", 500, 200, -14)),
    "excited": _x(_e(70, 132, -10), _b(-232, -8, 30), ("open", 470, 215, -22)),
    "excited+": _x(_e(80, 142, -14), _b(-250, -10, 36), ("open", 540, 265, -34)),
    "laughing": _x(_e(kind="smile", w=96), _b(-178, -6, 30), ("open", 580, 270, -30)),
    "confident": _x(_e(56, 100, 0, top=0.16), (_b(-182, 8, 8), _b(-188, 4, 12)), ("arc", 430, 78, 6, -40)),
    "smirking": _x((_e(56, 90, 2, top=0.3), _e(56, 104, -4)), (_b(-160, 8, 4), _b(-215, -12, 28)),
                   ("arc", 400, 52, 8, -96)),
    "curious": _x((_e(56, 108), _e(66, 126, -8)), (_b(-176, 2, 10), _b(-244, -12, 32)), ("oval", 50, 46, 16)),
    "confused": _x((_e(56, 84, 8, top=0.18, ang=10), _e(62, 118, -8)), (_b(-150, 16, -4), _b(-238, -14, 28)),
                   ("wave", 300, 24, 20)),
    "suspicious": _x(_e(64, 108, 4, top=0.44), (_b(-124, 10, -2), _b(-192, -4, 18)),
                     ("flat", 300, 26, -14)),
    "surprised": _x(_e(62, 126, -4), _b(-236, -8, 32), ("oval", 82, 88, 30)),
    "surprised+": _x(_e(106, 138, -8, kind="wide", pr=48), _b(-262, -8, 40), ("oval", 100, 128, 40)),
    "shocked": _x(_e(122, 156, -8, kind="wide", pr=32), _b(-278, -12, 40), ("oval", 128, 168, 62)),
    "nervous": _x(_e(54, 96, 4), _b(-170, -14, 4), ("grit", 320, 118, 30), "sweat"),
    "scared": _x(_e(56, 104, 0), _b(-186, -24, -8), ("wave", 330, 36, 30)),
    "scared+": _x(_e(104, 132, -4, kind="wide", pr=30), _b(-224, -30, -10), ("grit", 400, 150, 44), "sweat"),
    "angry": _x(_e(56, 94, 14, top=0.22, ang=18), _b(-128, 22, -4, 170, 30), ("arc", 512, -76, 56, 0, 28)),
    "angry+": _x(_e(60, 92, 16, top=0.34, ang=24), _b(-108, 28, -8, 186, 40), ("grit", 430, 120, 40)),
    "furious": _x(_e(104, 108, 12, top=0.34, ang=22, kind="wide", pr=36), _b(-112, 30, -10, 204, 48),
                  ("shout", 450, 220, 24)),
    "annoyed": _x(_e(58, 100, 8, top=0.46), (_b(-128, 8, 0), _b(-150, 4, 4)), ("flat", 330, 40, 8)),
    "sad": _x(_e(54, 96, 16, top=0.14, ang=-14), _b(-160, -22, 4), ("arc", 330, -80, 56)),
    "sad+": _x(_e(54, 88, 20, top=0.2, ang=-14), _b(-162, -26, 4), ("arc", 360, -104, 62), "tear"),
    "worried": _x(_e(58, 110, 2), _b(-192, -22, -2), ("arc", 270, -38, 36, 22)),
    "embarrassed": _x(_e(52, 86, 18, top=0.2), _b(-166, -12, 8), ("wave", 280, 20, 22), "blush"),
    "disgusted": _x((_e(58, 74, 10, top=0.38, ang=14), _e(56, 100, 0, top=0.12, ang=-6)), (_b(-122, 18, -2), _b(-190, 6, 18)),
                    ("yuck", 350, 70, 24)),
    "determined": _x(_e(58, 104, 6, top=0.2, ang=12), _b(-142, 16, 2, 170, 34), ("flat", 360, 20, 0)),
    "relieved": _x(_e(kind="rest", w=82), _b(-182, -10, 18), ("arc", 380, 88, -2)),
    "tired": _x(_e(58, 102, 12, top=0.58), _b(-130, -6, 6), ("oval", 54, 40, 34)),
    # Phase 3B romance set (shyness, jealousy, heartbreak, affection); every other feeling reuses the list above
    "shy": _x(_e(52, 92, 16, top=0.16), _b(-176, -10, 12), ("arc", 250, 40, 10, 40), "blush"),
    "shy+": _x(_e(kind="smile", w=70), _b(-170, -14, 14), ("arc", 220, 46, 12, 56), "blush"),
    "jealous": _x((_e(58, 84, 8, top=0.42, ang=8), _e(58, 92, 6, top=0.36, ang=6)), (_b(-140, 14, 0), _b(-150, 10, 4)),
                  ("arc", 260, -18, 26, 60)),
    "jealous+": _x(_e(60, 80, 10, top=0.48, ang=12), _b(-122, 20, -4, 170, 32), ("arc", 300, -46, 30, 70)),
    "heartbroken": _x(_e(54, 92, 18, top=0.18, ang=-18), _b(-150, -28, 2), ("wave", 300, 30, 40), "tear"),
    "heartbroken+": _x(_e(kind="rest", w=74), _b(-148, -32, 0), ("arc", 360, -120, 70), "tear"),
    "affectionate": _x(_e(56, 92, 6, top=0.28), _b(-190, -6, 20), ("arc", 400, 96, -8), "blush"),
    "affectionate+": _x(_e(kind="smile", w=78), _b(-196, -8, 22), ("arc", 470, 130, -16), "blush"),
}
EMOTIONS = tuple(k for k in EXPRESSIONS if not k.endswith("+"))

# plan.json / move-library names -> (emotion, intensity)
ALIASES = {
    "joy": ("excited", 0.5), "grin": ("happy", 1.0), "shock": ("shocked", 1.0), "scream": ("shocked", 1.0),
    "terror": ("scared", 1.0), "smug": ("smirking", 1.0), "sus": ("suspicious", 1.0), "love": ("happy", 1.0),
    "blushing": ("embarrassed", 1.0), "sob": ("sad", 1.0), "cry": ("sad", 1.0), "teary": ("sad", 1.0),
    "evil": ("smirking", 1.0), "pain": ("sad", 0.5), "dizzy": ("confused", 1.0), "sleep": ("tired", 1.0),
    "blank": ("neutral", 0.5), "talk": ("neutral", 0.5),
}


def resolve(name, baseline=("neutral", 0.5)):
    """'terror' / 'happy' / 'happy@0.5' / None -> (emotion, intensity). Unknown names raise."""
    if name is None:
        return tuple(baseline)
    base, _, level = str(name).partition("@")
    emotion, intensity = ALIASES.get(base, (base, 0.5))
    if emotion not in EXPRESSIONS or emotion.endswith("+"):
        raise ValueError("unknown face %r (known: %s)" % (name, ", ".join(sorted(set(EMOTIONS) | set(ALIASES)))))
    if level:
        intensity = float(level)
        if not 0.0 <= intensity <= 1.0:
            raise ValueError("face intensity out of range in %r" % name)
    return emotion, intensity


def load_record(cast_id):
    path = styles.find_record(cast_id)
    if path is None:
        raise ValueError("no studio identity record for %r (assets/style*/cast/)" % cast_id)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ drawing

def _curve(x0, y0, cx, cy, x1, y1, n=28):
    return [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1,
             (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1) for t in (i / n for i in range(n + 1))]


def _stroke(d, pts, width, fill=INK):
    r = width / 2
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for i in range(n + 1):
            x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
            d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def _brow(d, cx, cy, b, side, weight):
    a = math.radians(b["tilt"] * (1 if side < 0 else -1))
    ca, sa = math.cos(a), math.sin(a)
    top, bot = [], []
    for i in range(19):
        t = i / 9.0 - 1.0
        th = b["th"] * weight * (1.0 - 0.55 * t * t)
        lx, ly = t * b["w"] / 2, -b["curve"] * (1 - t * t)
        top.append((cx + lx * ca - (ly - th / 2) * sa, cy + lx * sa + (ly - th / 2) * ca))
        bot.append((cx + lx * ca - (ly + th / 2) * sa, cy + lx * sa + (ly + th / 2) * ca))
    d.polygon(top + bot[::-1], fill=INK)


def _eye(img, cx, cy, e, side, traits, blink, gaze):
    """side -1 = picture left, +1 = right."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    gx, gy = GAZES[gaze]
    w, h = e["w"] * traits.get("eye_w", 1.0), e["h"] * traits.get("eye_h", 1.0)
    cy += e["dy"]
    kind = e["kind"]
    if kind in ("smile", "rest") or blink == "closed":
        cx, cy = cx + gx * 0.5, cy + gy * 0.5
        half = w if kind in ("smile", "rest") else max(72, w * 1.2)
        bend = -82 if kind == "smile" else 56 if kind == "rest" else 30     # ^ ^ happy, u u resting/blink
        _stroke(d, _curve(cx - half, cy - bend * 0.25, cx, cy + bend, cx + half, cy - bend * 0.25), 38)
        lash_y = cy - bend * 0.25
        w, h = half, 0
    else:
        top = max(e["top"], 0.55 if blink == "half" else 0.0)
        if kind == "wide":
            d.ellipse((cx - w, cy - h, cx + w, cy + h), fill=WHITE, outline=INK, width=26)
            pr = e["pr"]
            px, py = cx + gx * 1.15, cy + gy * 1.15
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=INK)
        else:
            cx, cy = cx + gx, cy + gy
            d.rounded_rectangle((cx - w, cy - h, cx + w, cy + h), radius=min(w, h), fill=INK)
            if traits.get("iris"):                              # Phase 3B leads: a coloured iris and two catchlights
                col = tuple(int(traits["iris"].lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
                iw, ih = w * 0.70, h * 0.66
                d.ellipse((cx - iw, cy - ih + h * 0.12, cx + iw, cy + ih + h * 0.12), fill=col)
                pw, ph = w * 0.36, h * 0.34
                d.ellipse((cx - pw, cy - ph + h * 0.14, cx + pw, cy + ph + h * 0.14), fill=INK)
                g1, g2 = max(10, w * 0.30), max(6, w * 0.14)
                d.ellipse((cx - w * 0.42 - g1, cy - h * 0.40 - g1, cx - w * 0.42 + g1, cy - h * 0.40 + g1), fill=WHITE)
                d.ellipse((cx + w * 0.30 - g2, cy + h * 0.30 - g2, cx + w * 0.30 + g2, cy + h * 0.30 + g2), fill=WHITE)
        lash_y = cy - h * 0.62
        if top > 0 or e["bot"] > 0:
            # lid line: inner side lower when ang > 0
            slope = math.tan(math.radians(e["ang"])) * (-side)
            yt = cy - h + 2 * h * top
            yb = cy + h - 2 * h * e["bot"]
            x0, x1 = cx - w - 30, cx + w + 30
            mask = layer.split()[3]
            md = ImageDraw.Draw(mask)
            if top > 0:
                md.polygon([(x0, 0), (x1, 0), (x1, yt + slope * (x1 - cx)), (x0, yt + slope * (x0 - cx))], fill=0)
            if e["bot"] > 0:
                md.polygon([(x0, S), (x1, S), (x1, yb), (x0, yb)], fill=0)
            layer.putalpha(mask)
            d = ImageDraw.Draw(layer)
            if top > 0:
                lid = [(x, yt + slope * (x - cx)) for x in (cx - w * 1.04, cx + w * 1.04)]
                _stroke(d, [(x, yt + slope * (x - cx)) for x in (cx - w * 1.22, cx + w * 1.22)],
                        30 if kind == "wide" else 24)
                lash_y = lid[0 if side < 0 else 1][1]
    if traits.get("glint") and h and blink == "open":          # one light square in a block eye
        gr = 36
        d.rectangle((cx - w * 0.45 - gr, cy - h * 0.42 - gr, cx - w * 0.45 + gr, cy - h * 0.42 + gr), fill=WHITE)
    if traits.get("lashes"):
        ox = cx + side * w * (0.92 if h else 0.98)
        for k, (dx, dy) in enumerate(((58, -34), (62, 6))):
            _stroke(d, [(ox - side * 6, lash_y + 8 + k * 30), (ox + side * dx, lash_y + dy + k * 30)], 20)
    img.alpha_composite(layer)


def _anime_eye(img, cx, cy, e, side, traits, blink, gaze):
    """Style 07: a tall glassy eye (white, coloured iris, pupil, two light spots, thick upper lid)."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    gx, gy = GAZES[gaze]
    iris = traits["anime"]["iris"].lstrip("#")
    iris = tuple(int(iris[i:i + 2], 16) for i in (0, 2, 4))
    dark = tuple(int(c * 0.45) for c in iris) + (255,)
    light = tuple(min(255, int(c * 1.25 + 45)) for c in iris) + (255,)
    w, h = e["w"] * traits.get("eye_w", 1.0) * 2.0, e["h"] * traits.get("eye_h", 1.0) * 1.6
    cy += e["dy"]
    kind = e["kind"]
    if kind in ("smile", "rest") or blink == "closed":
        half = 125
        bend = -84 if kind == "smile" else 58 if kind == "rest" else 34
        _stroke(d, _curve(cx - half, cy - bend * 0.25, cx, cy + bend, cx + half, cy - bend * 0.25), 46)
        img.alpha_composite(layer)
        return
    top = max(e["top"], 0.55 if blink == "half" else 0.0)
    wide = kind == "wide"
    if wide:
        w, h = e["w"] * 1.25, e["h"] * 1.25
    d.ellipse((cx - w, cy - h, cx + w, cy + h), fill=WHITE)
    ix, iy = cx + gx * 0.8, cy + gy * 0.8 + h * 0.06
    rw, rh = (w * 0.42, h * 0.40) if wide else (w * 0.86, h * 0.90)
    d.ellipse((ix - rw, iy - rh, ix + rw, iy + rh), fill=dark)
    d.ellipse((ix - rw * 0.86, iy - rh * 0.30, ix + rw * 0.86, iy + rh * 0.86), fill=iris + (255,))
    d.chord((ix - rw * 0.66, iy + rh * 0.05, ix + rw * 0.66, iy + rh * 0.78), 0, 180, fill=light)
    d.ellipse((ix - rw * 0.36, iy - rh * 0.40, ix + rw * 0.36, iy + rh * 0.36), fill=INK)
    r = w * (0.14 if wide else 0.27)
    d.ellipse((ix - rw * 0.42 - r, iy - rh * 0.46 - r, ix - rw * 0.42 + r, iy - rh * 0.46 + r), fill=WHITE)
    r *= 0.5
    d.ellipse((ix + rw * 0.40 - r, iy + rh * 0.34 - r, ix + rw * 0.40 + r, iy + rh * 0.34 + r), fill=WHITE)
    slope = math.tan(math.radians(e["ang"])) * (-side)
    yt = cy - h + 2 * h * top
    yb = cy + h - 2 * h * e["bot"]
    mask = layer.split()[3]
    md = ImageDraw.Draw(mask)
    if top > 0:
        md.polygon([(cx - w - 40, 0), (cx + w + 40, 0), (cx + w + 40, yt + slope * (w + 40)), (cx - w - 40, yt - slope * (w + 40))], fill=0)
    if e["bot"] > 0:
        md.polygon([(cx - w - 40, S), (cx + w + 40, S), (cx + w + 40, yb), (cx - w - 40, yb)], fill=0)
    layer.putalpha(mask)
    d = ImageDraw.Draw(layer)
    if top > 0:
        _stroke(d, [(x, yt + slope * (x - cx)) for x in (cx - w * 1.16, cx + w * 1.16)], 52)
        lash_y = yt + slope * (side * w)
    else:
        _stroke(d, _curve(cx - w * 1.06, cy - h * 0.46, cx, cy - h * 1.34, cx + w * 1.06, cy - h * 0.46), 52)
        lash_y = cy - h * 0.50
    ox = cx + side * w * 1.02
    _stroke(d, [(ox - side * 24, lash_y + 6), (ox + side * 62, lash_y - 44)], 34)
    if traits.get("lashes"):
        _stroke(d, [(ox - side * 8, lash_y + 34), (ox + side * 66, lash_y + 8)], 22)
    img.alpha_composite(layer)


def _mouth(d, m, speak):
    kind, args = m[0], m[1:]
    cx = S / 2
    if speak != "rest":
        frown = (kind == "arc" and args[1] < 0) or kind in ("shout", "grit", "yuck", "wave")
        smile = kind == "open" or (kind == "arc" and args[1] >= 100)
        y = MY + 14
        if speak == "closed":
            _stroke(d, _curve(cx - 150, y, cx, y + (-22 if frown else 34 if smile else 10), cx + 150, y), 30)
        elif speak == "round":
            d.ellipse((cx - 62, y - 62, cx + 62, y + 70), fill=MOUTH, outline=INK, width=24)
        else:
            wide = speak == "wide"
            w, h = (170, 112) if wide else (116, 72)
            if smile:
                d.chord((cx - w, y - h, cx + w, y + h), 0, 180, fill=MOUTH, outline=INK, width=24)
            elif frown:
                d.rounded_rectangle((cx - w * 0.92, y - h * 0.55, cx + w * 0.92, y + h * 0.75), radius=int(h * 0.5),
                                    fill=MOUTH, outline=INK, width=24)
            else:
                d.ellipse((cx - w * 0.82, y - h * 0.62, cx + w * 0.82, y + h * 0.78), fill=MOUTH, outline=INK,
                          width=24)
        return
    if kind == "arc":
        width, curve, dy = args[0], args[1], args[2]
        skew = args[3] if len(args) > 3 else 0                # negative skew lifts the right corner
        stroke = args[4] if len(args) > 4 else 30
        y = MY + dy
        _stroke(d, _curve(cx - width / 2, y - skew * 0.15, cx, y + curve, cx + width / 2, y + skew), stroke)
    elif kind == "open":
        width, height, dy = args
        y = MY + dy
        top = _curve(cx - width / 2, y, cx, y + 34, cx + width / 2, y)
        low = _curve(cx + width / 2, y, cx, y + height * 2 - 20, cx - width / 2, y)
        d.polygon(top + low, fill=MOUTH)
        d.chord((cx - width * 0.24, y + height * 0.56, cx + width * 0.24, y + height * 1.12), 180, 360, fill=TONGUE)
        _stroke(d, top + low + [top[0], top[1]], 28)
    elif kind == "oval":
        rx, ry, dy = args
        d.ellipse((cx - rx, MY + dy - ry, cx + rx, MY + dy + ry), fill=MOUTH, outline=INK, width=26)
    elif kind == "wave":
        width, amp, dy = args
        pts = [(cx - width / 2 + width * i / 36, MY + dy + amp * math.sin(i / 36 * math.pi * 3)) for i in range(37)]
        _stroke(d, pts, 28)
    elif kind == "flat":
        width, dy, rise = args
        _stroke(d, [(cx - width / 2, MY + dy + rise / 2), (cx + width / 2, MY + dy - rise / 2)], 32)
    elif kind == "grit":
        width, height, dy = args
        box = (cx - width / 2, MY + dy - height / 2, cx + width / 2, MY + dy + height / 2)
        d.rounded_rectangle(box, radius=int(height * 0.42), fill=WHITE, outline=INK, width=26)
        teeth = [(box[0] + 20 + (width - 40) * i / 6, MY + dy + (height * 0.12 if i % 2 else -height * 0.12))
                 for i in range(7)]
        _stroke(d, teeth, 14)
    elif kind == "shout":
        width, height, dy = args
        y = MY + dy
        pts = _curve(cx - width / 2, y + height * 0.7, cx, y - height * 0.75, cx + width / 2, y + height * 0.7)
        pts += _curve(cx + width / 2, y + height * 0.7, cx, y + height * 0.42, cx - width / 2, y + height * 0.7)
        d.polygon(pts, fill=MOUTH)
        _stroke(d, pts + [pts[0], pts[1]], 30)
    elif kind == "yuck":
        width, amp, dy = args
        y = MY + dy
        d.chord((cx - 20, y - 20, cx + 120, y + 130), 0, 180, fill=TONGUE, outline=INK, width=20)
        _stroke(d, _curve(cx - width / 2, y + 40, cx - 30, y - amp, cx + width / 2, y + 18), 32)


def _accent(img, name):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if name == "sweat":
        x, y = RX + 190, EY - 190
        d.polygon([(x, y - 78), (x - 38, y + 8), (x + 38, y + 8)], fill=SWEAT)
        d.ellipse((x - 40, y - 28, x + 40, y + 52), fill=SWEAT, outline=INK, width=10)
        d.polygon([(x, y - 62), (x - 28, y + 2), (x + 28, y + 2)], fill=SWEAT)
    elif name == "blush":
        for x in (LX - 70, RX + 70):
            d.ellipse((x - 108, EY + 108, x + 108, EY + 206), fill=BLUSH)
            for k in (-48, 0, 48):
                _stroke(d, [(x + k - 14, EY + 180), (x + k + 18, EY + 130)], 12, (196, 62, 70, 200))
    elif name == "tear":
        x, y = LX - 36, EY + 176
        d.polygon([(x, y - 66), (x - 32, y + 4), (x + 32, y + 4)], fill=SWEAT)
        d.ellipse((x - 34, y - 26, x + 34, y + 42), fill=SWEAT)
    img.alpha_composite(layer)


def draw(traits, emotion, intensity=0.5, gaze="center", blink="open", mouth="rest", accent=None):
    """-> 2048 px RGBA image of one composed face."""
    if gaze not in GAZES or blink not in BLINKS or mouth not in MOUTHS:
        raise ValueError("bad face state gaze=%r blink=%r mouth=%r" % (gaze, blink, mouth))
    if traits.get("style") == "lead":                     # Phase 3B leads: bolder features for a phone (face_lead.py)
        import face_lead
        return face_lead.draw(traits, emotion, intensity, gaze, blink, mouth, accent)
    key = emotion + "+" if intensity >= 0.75 and emotion + "+" in EXPRESSIONS else emotion
    x = EXPRESSIONS[key]
    accent = x["accent"] if accent is None else accent
    if accent not in ACCENTS:
        raise ValueError("unknown accent %r" % accent)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    if traits.get("blank"):                                 # Style 06 faceless: nothing is ever painted
        return img
    d = ImageDraw.Draw(img)
    if traits.get("freckles"):
        for fx, fy in ((-96, 150), (-46, 178), (-112, 200)):
            for sx, cx in ((1, LX), (-1, RX)):
                d.ellipse((cx + sx * fx - 11, EY + fy - 11, cx + sx * fx + 11, EY + fy + 11), fill=(112, 62, 44, 120))
    if traits.get("mature_lines"):
        for sx, cx in ((-1, LX), (1, RX)):
            _stroke(d, _curve(cx - 54, EY + 152, cx, EY + 176, cx + 54, EY + 150), 11, (96, 56, 46, 150))
            _stroke(d, _curve(S / 2 + sx * 262, MY - 70, S / 2 + sx * 306, MY - 6, S / 2 + sx * 300, MY + 60), 12,
                    (96, 56, 46, 140))
    if accent == "blush":
        _accent(img, accent)
    anime = traits.get("anime")                             # Style 07: wider-set glassy eyes, blush, a small mouth
    if anime and anime.get("blush", True):
        blush = Image.new("RGBA", img.size, (0, 0, 0, 0))
        bd = ImageDraw.Draw(blush)
        for cx in (LX - 160, RX + 160):
            bd.ellipse((cx - 118, EY + 196, cx + 118, EY + 276), fill=(255, 110, 130, 96))
        img.alpha_composite(blush)
    brows_only = traits.get("brows_only")                    # a smooth doll face: two painted brows carry every feeling
    for side, cx, e in ((-1, LX, x["eyes"][0]), (1, RX, x["eyes"][1])):
        if brows_only:
            continue
        if anime:
            _anime_eye(img, cx + side * 90, EY + 20, e, side, traits, blink, gaze)
        else:
            _eye(img, cx, EY, e, side, traits, blink, gaze)
    d = ImageDraw.Draw(img)
    weight = traits.get("brow_weight", 1.0)
    brows = x["brows"]
    if brows[0] is None and weight >= 1.25:                 # heavy-browed characters keep them at rest
        brows = (_b(-170, 6, 6), _b(-170, 6, 6))
    gx, gy = GAZES[gaze]
    for side, cx, b in ((-1, LX, brows[0]), (1, RX, brows[1])):
        if b and not traits.get("screen"):
            _brow(d, cx + gx * 0.35 + (side * 90 if anime else 0), EY + b["dy"] + gy * 0.35 - (96 if anime else 0), b,
                  side, weight)
    if anime:                                               # the same mouth, smaller and a little higher
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        _mouth(ImageDraw.Draw(layer), x["mouth"], mouth)
        small = layer.resize((int(S * 0.72),) * 2, Image.LANCZOS)
        img.alpha_composite(small, (int(S / 2 * 0.28), int(MY * 0.28) - 6))
    elif not (brows_only or (traits.get("screen") and mouth == "rest")):   # a screen face has a mouth only while it talks
        _mouth(d, x["mouth"], mouth)
    if accent != "blush" and accent != "none":
        _accent(img, accent)
    screen = traits.get("screen")
    if screen:                                              # Style 04: the same face as glowing marks on a screen
        dark = img.convert("L").point(lambda v: 255 if v < 200 else 0)
        lit = Image.new("RGBA", img.size, tuple(int(screen.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)) + (0,))
        lit.putalpha(ImageChops.multiply(img.getchannel("A"), dark))
        img = lit
    n = traits.get("pixel")
    if n:                                                   # Style 05 voxel: the same face as hard square pixels
        small = img.resize((n, n), Image.BOX)
        small.putalpha(small.getchannel("A").point(lambda a: 255 if a >= 72 else 0))
        img = small.resize((S, S), Image.NEAREST)
    return img


def compose(record, emotion, intensity=0.5, gaze="center", blink="open", mouth="rest", accent=None):
    """-> absolute path of the cached 1024 px PNG for this character and state (rendered once)."""
    traits = record["face"]["traits"]
    level = "hi" if intensity >= 0.75 and emotion + "+" in EXPRESSIONS else "lo"
    key = [VERSION, traits]
    if traits.get("style") == "lead":                 # lead faces carry their drawing's revision (face_lead.py)
        import face_lead
        key.append(face_lead.REVISION)
    tag = hashlib.sha1(json.dumps(key, sort_keys=True).encode()).hexdigest()[:8]
    name = "%s-%s-%s-%s-%s-%s-%s.png" % (emotion, level, gaze, blink, mouth, accent or "auto", tag)
    path = os.path.join(CACHE, record["id"], name)
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".%d.%d.tmp" % (os.getpid(), threading.get_ident())     # parallel segments
        draw(traits, emotion, intensity, gaze, blink, mouth, accent).resize((1024, 1024), Image.LANCZOS).save(
            tmp, "PNG")
        os.replace(tmp, path)
    return path


# ------------------------------------------------------------------ verification of cached pictures

_VERIFIED = os.path.join(CACHE, ".verified.json")


def verify_cached(path, tolerance=1.5):
    """A cached face picture is generated at render time, so no manifest hash can pin it. Instead: its file name says exactly how it
    was made (emotion, level, gaze, blink, mouth, accent, trait tag); redraw that face from the identity record and compare the
    pixels. -> None when the picture is what our code draws for that name, else a reason. Results are remembered by file hash
    + face_state.py hash (assets/style02/face_cache/.verified.json), so each picture is redrawn once."""
    import numpy as np
    path = os.path.abspath(path)
    name = os.path.basename(path)
    cast_id = os.path.basename(os.path.dirname(path))
    if os.path.dirname(os.path.dirname(path)) != os.path.abspath(CACHE) or not name.endswith(".png"):
        return "%s is not inside the face cache" % path
    parts = name[:-4].split("-")
    if len(parts) != 7:
        return "%s: not a name our face generator produces" % name
    emotion, level, gaze, blink, mouth, accent, tag = parts
    try:
        rec = load_record(cast_id)
    except ValueError as e:
        return "%s: %s" % (name, e)
    want = hashlib.sha1(json.dumps([VERSION, rec["face"]["traits"]], sort_keys=True).encode()).hexdigest()[:8]
    if tag != want:
        return "%s was made for different face traits than the identity record has now" % name
    try:
        with open(path, "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()
        with open(__file__, "rb") as f:
            code = hashlib.sha256(f.read()).hexdigest()
    except OSError as e:
        return "%s: %s" % (name, e)
    try:
        memo = json.load(open(_VERIFIED, encoding="utf-8"))
    except (OSError, ValueError):
        memo = {}
    key = "%s/%s" % (cast_id, name)
    if memo.get(key) == [digest, code]:
        return None
    try:
        intensity = 0.9 if level == "hi" else 0.5
        fresh = draw(rec["face"]["traits"], emotion, intensity, gaze, blink, mouth, None if accent == "auto" else accent)
        fresh = np.asarray(fresh.resize((1024, 1024), Image.LANCZOS).convert("RGBA"), dtype=np.int16)
        have = np.asarray(Image.open(path).convert("RGBA"), dtype=np.int16)
    except Exception as e:  # noqa: BLE001
        return "%s: could not be compared with a fresh drawing (%s)" % (name, e)
    if have.shape != fresh.shape or float(np.abs(have - fresh).mean()) > tolerance:
        return "%s does not match what the face generator draws for that name (substituted or edited picture)" % name
    memo[key] = [digest, code]
    tmp = _VERIFIED + ".%d.tmp" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(memo, f)
    os.replace(tmp, _VERIFIED)
    return None


# ------------------------------------------------------------------ timeline

def _at(keys, t, default):
    cur = default
    for k, v in keys:
        if k <= t + 1e-6:
            cur = v
    return cur


def blink_times(record, duration, offset=0.0):
    perf = record["performance"]
    rng = random.Random(perf["blink_seed"] * 1000 + int(offset * 10))
    lo, hi = perf["blink_every_s"]
    t, out = rng.uniform(0.5, lo), []
    while t < duration:
        out.append(t)
        t += rng.uniform(lo, hi)
    return out


def states(record, face_keys, gaze_keys, speech, duration, fps, offset=0.0, accent_keys=()):
    """Per-frame state tuples (emotion, intensity, gaze, blink, mouth, accent) for one actor."""
    base = (record["emotional_baseline"]["emotion"], record["emotional_baseline"]["intensity"])
    keys = [(t, resolve(n, base)) for t, n in sorted(face_keys)]
    gaze_keys, accent_keys = sorted(gaze_keys), sorted(accent_keys)
    blinks = blink_times(record, duration, offset)
    changes = [(t, v) for i, (t, v) in enumerate(keys) if t > 0.05 and v != (keys[i - 1][1] if i else base)]
    rng = random.Random(record["performance"]["blink_seed"] + int(offset * 100))
    mouths = []                                           # (t, shape) changes, only inside dialogue windows
    for t0, t1 in sorted(speech):
        t, last = t0, None
        while t < t1 - 1.5 / fps:
            shape = rng.choice([m for m in ("small", "wide", "round", "closed", "small") if m != last])
            mouths.append((t, shape))
            last, t = shape, t + rng.choice((2, 3, 3, 4)) / fps
        mouths.append((t1, "rest"))
    out = []
    for i in range(int(round(duration * fps))):
        t = i / fps
        emotion, level = _at(keys, t, base)
        blink = "open"
        # a held alarm face does not blink away its own beat
        locked = emotion in ("shocked", "surprised", "scared") and any(0 <= t - c < 1.2 for c, _ in changes)
        if not locked:
            for b in blinks:
                f = int(round((t - b) * fps))
                if f in (0, 3):
                    blink = "half"
                elif f in (1, 2):
                    blink = "closed"
        for c, v in changes:                              # quiet emotion changes pass through a closed-eye frame
            if v[0] not in SNAP:
                f = int(round((t - c) * fps))
                if f == 0:
                    blink = "closed"
                elif f == 1:
                    blink = "half"
        out.append((emotion, level, _at(gaze_keys, t, "center"), blink, _at(mouths, t, "rest"),
                    _at(accent_keys, t, None)))
    return out


def style02_actors(scene):
    return [a for a in scene.actors if styles.parse(a.avatar)]


def validate(scene):
    """Raise on an unknown cast id, face name, gaze direction or accent for any Style 02 actor."""
    for a in style02_actors(scene):
        rec = load_record(styles.parse(a.avatar)[1])
        for _, name in a.face_keys:
            resolve(name)
        for _, g in getattr(a, "gaze_keys", ()):
            if g not in GAZES:
                raise ValueError("%s: unknown gaze %r" % (a.name, g))
        for _, acc in getattr(a, "accent_keys", ()):
            if acc not in ACCENTS:
                raise ValueError("%s: unknown accent %r" % (a.name, acc))
        if "speech" not in rec["capabilities"] and getattr(a, "speech", None):
            raise ValueError("%s: %s cannot speak" % (a.name, rec["id"]))


def apply(data, scene, offset=0.0):
    """Replace each Style 02 actor's per-frame face name in bake `data` with a composed PNG path (in place).
    Also records data["face_states"] so renders stay auditable. Legacy actors are left alone."""
    validate(scene)
    fps, n = data["fps"], len(data["frames"])
    for a in style02_actors(scene):
        rec = load_record(styles.parse(a.avatar)[1])
        seq = states(rec, a.face_keys, getattr(a, "gaze_keys", ()), getattr(a, "speech", ()), n / fps, fps,
                     offset, getattr(a, "accent_keys", ()))
        for fr, st in zip(data["frames"], seq):
            fr["actors"][a.name]["face"] = compose(rec, *st)
        data.setdefault("face_states", {})[a.name] = ["|".join(str(v) for v in st) for st in seq]
    return data


# ------------------------------------------------------------------ evidence + self-check

def _tile(rec, state, label, px=300):
    skin = rec["skin"]["color"].lstrip("#")
    im = Image.new("RGBA", (S, S), tuple(int(skin[i:i + 2], 16) for i in (0, 2, 4)) + (255,))
    im.alpha_composite(draw(rec["face"]["traits"], *state))
    im = im.crop((520, 600, 1528, 1608)).resize((px, px), Image.LANCZOS).convert("RGB")
    ImageDraw.Draw(im).text((8, 6), label, fill=(20, 20, 20))
    return im


def sheet(rec, items, path, cols=6, px=300):
    rows = (len(items) + cols - 1) // cols
    out = Image.new("RGB", (cols * px, rows * px), (30, 30, 34))
    for i, (label, state) in enumerate(items):
        out.paste(_tile(rec, state, label, px - 4), (i % cols * px + 2, i // cols * px + 2))
    out.save(path)


def _selfcheck():
    kai = load_record("kai")
    assert resolve("terror") == ("scared", 1.0) and resolve("happy@0.3") == ("happy", 0.3)
    assert resolve(None, ("curious", 0.5)) == ("curious", 0.5)
    for bad in ("nope", "happy+", "happy@2"):
        try:
            resolve(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("accepted %r" % bad)
    seq = states(kai, [(0.0, "scared"), (2.0, "happy")], [(1.0, "left")], [(0.5, 1.5)], 6.0, 24)
    assert seq == states(kai, [(0.0, "scared"), (2.0, "happy")], [(1.0, "left")], [(0.5, 1.5)], 6.0, 24)
    assert all(s[4] == "rest" for i, s in enumerate(seq) if not 0.5 <= i / 24 < 1.5), "mouth moved without dialogue"
    assert any(s[4] != "rest" for s in seq[12:36]) and all(s[0] == "scared" for s in seq[:48])
    assert seq[30][2] == "left" and any(s[3] == "closed" for s in seq)
    silent = states(kai, [], [], [], 6.0, 24)
    assert all(s[4] == "rest" for s in silent)
    a = draw(kai["face"]["traits"], "happy")
    b = draw(kai["face"]["traits"], "happy", blink="closed")
    mouth_box = (700, 1260, 1350, 1700)
    assert a.crop(mouth_box).tobytes() == b.crop(mouth_box).tobytes(), "blink changed the mouth"
    s = draw(kai["face"]["traits"], "scared", mouth="wide")
    eyes_box = (600, 700, 1450, 1150)
    assert s.crop(eyes_box).tobytes() == draw(kai["face"]["traits"], "scared").crop(eyes_box).tobytes()
    p = compose(kai, "neutral")
    assert os.path.getsize(p) > 0 and compose(kai, "neutral") == p
    print("face_state ok: %d emotions, cache %s" % (len(EMOTIONS), CACHE))


if __name__ == "__main__":
    if "--sheet" in sys.argv:
        out = sys.argv[sys.argv.index("--sheet") + 1]
        os.makedirs(out, exist_ok=True)
        k = load_record("kai")
        sheet(k, [(e, (e, 0.5)) for e in EMOTIONS], os.path.join(out, "sheet_core_expressions.png"))
        sheet(k, [("%s %s" % (e, "low" if v < 0.75 else "high"), (e, v))
                  for e in ("happy", "surprised", "scared", "angry") for v in (0.5, 1.0)],
              os.path.join(out, "sheet_intensity.png"), cols=2)
        sheet(k, [(lbl, st) for lbl, st in (
            ("scared + speaking", ("scared", 0.5, "center", "open", "wide")),
            ("happy + speaking", ("happy", 0.5, "center", "open", "small")),
            ("angry + speaking", ("angry", 0.5, "center", "open", "wide")),
            ("sideways + blink", ("suspicious", 0.5, "left", "closed")),
            ("sideways open", ("suspicious", 0.5, "left")),
            ("half blink", ("worried", 0.5, "right", "half")),
            ("mouth rest", ("neutral", 0.5)), ("mouth small", ("neutral", 0.5, "center", "open", "small")),
            ("mouth wide", ("neutral", 0.5, "center", "open", "wide")),
            ("mouth round", ("neutral", 0.5, "center", "open", "round")),
            ("mouth closed", ("neutral", 0.5, "center", "open", "closed")),
            ("gaze up", ("curious", 0.5, "up")))], os.path.join(out, "sheet_composed_states.png"))
        for cid in ("nora", "vance"):
            r = load_record(cid)
            sheet(r, [(e, (e, 0.5)) for e in ("neutral", "happy", "curious", "surprised", "scared", "angry",
                                               "suspicious", "worried", "determined", "annoyed", "shocked",
                                               "relieved")], os.path.join(out, "sheet_%s.png" % cid))
        print("sheets ->", out)
    else:
        _selfcheck()
