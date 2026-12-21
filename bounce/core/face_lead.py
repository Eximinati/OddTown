"""Lead-character faces (Phase 3B, iteration 2): bigger, bolder features drawn for a phone screen.

Used by face_state.draw for identity records whose face traits say "style": "lead". Same states as every Style 02
face (emotion + intensity, gaze, blink, speech mouth, accent), so the bake, the cache and both renderers are unchanged;
only the drawing differs:
    eyes      large rounded (Iris) or almond (Elio) eyes: a thick upper lid line, coloured iris, big pupil and two
              catchlights; lids lower for sadness and jealousy, open wide (white showing, small pupil) for fear and
              surprise, close to arcs for happiness
    brows     thick tapered strokes whose height and tilt carry most of each feeling
    mouth     closed curves, an open smile with teeth, a trembling open mouth, a pout, a small "o"
    accents   soft gradient blush, tear streams, a sweat drop; cheek blush is part of affection and embarrassment
Per-character traits: iris (hex), eye ("round" | "almond"), lashes (bool), brow (thickness factor), freckles (bool),
brow_slit (bool: a small gap in the left brow), lip (hex tint inside open mouths).
"""
import math

from PIL import Image, ImageDraw, ImageFilter

REVISION = 2                   # part of the face cache key for lead faces: bump when the drawing changes
S = 2048
CX, EY, MY = 1024, 1000, 1390
SEP = 222                      # eye centre distance from the face centre
ZOOM = 1.32                    # features are drawn, then enlarged about FOCUS so they read on a phone-sized head
FOCUS = (1024, 1170)
INK = (28, 22, 26, 255)
WHITE = (252, 251, 250, 255)
MOUTH = (92, 30, 40, 255)
TEETH = (250, 247, 240, 255)
TONGUE = (226, 112, 120, 255)
TEAR = (150, 205, 240, 235)

# eye: (kind, open 0..1, lid tilt deg (+ = outer corner down), pupil scale); brow: (dy, tilt deg (+ inner end down),
# arch); mouth: (kind, width, curve); accent
L = {
    "neutral": dict(eye=("open", 1.0, 0, 1.0), brow=(-190, 0, 16), mouth=("line", 150, 14)),
    "happy": dict(eye=("open", 0.92, 0, 1.05), brow=(-205, -4, 22), mouth=("smile", 250, 70)),
    "happy+": dict(eye=("arc", 1.0, 0, 1.0), brow=(-215, -6, 26), mouth=("grin", 300, 150)),
    "excited": dict(eye=("open", 1.05, 0, 1.0), brow=(-225, -6, 26), mouth=("grin", 280, 140)),
    "excited+": dict(eye=("arc", 1.0, 0, 1.0), brow=(-235, -8, 28), mouth=("grin", 330, 180)),
    "laughing": dict(eye=("arc", 1.0, 0, 1.0), brow=(-215, -8, 24), mouth=("grin", 330, 190)),
    "affectionate": dict(eye=("open", 0.62, -6, 1.1), brow=(-200, -10, 20), mouth=("smile", 190, 46),
                         accent="blush"),
    "affectionate+": dict(eye=("arc", 0.8, 0, 1.0), brow=(-205, -12, 22), mouth=("smile", 220, 70), accent="blush"),
    "shy": dict(eye=("open", 0.72, -4, 1.0, "away"), brow=(-200, -14, 14), mouth=("wobble", 140, 10),
                accent="blush"),
    "shy+": dict(eye=("closed", 1.0, 0, 1.0), brow=(-196, -16, 12), mouth=("wobble", 150, 14), accent="blush"),
    "embarrassed": dict(eye=("open", 0.7, -4, 0.9, "away"), brow=(-196, -16, 10), mouth=("wobble", 170, 16),
                        accent="blush"),
    "jealous": dict(eye=("open", 0.48, 10, 0.9, "side"), brow=(-160, 16, 4), mouth=("pout", 120, -12)),
    "jealous+": dict(eye=("open", 0.4, 14, 0.85, "side"), brow=(-150, 22, 0), mouth=("pout", 130, -26)),
    "sad": dict(eye=("open", 0.68, -14, 0.95, "down"), brow=(-180, -24, 6), mouth=("frown", 170, -40)),
    "sad+": dict(eye=("tearful", 0.62, -16, 1.0, "down"), brow=(-176, -30, 4), mouth=("tremble", 170, -40),
                 accent="tears"),
    "heartbroken": dict(eye=("tearful", 0.7, -18, 1.1), brow=(-172, -32, 0), mouth=("tremble", 190, -30),
                        accent="tear"),
    "heartbroken+": dict(eye=("closed", 1.0, -10, 1.0), brow=(-166, -36, -4), mouth=("cry", 210, 120),
                         accent="tears"),
    "scared": dict(eye=("wide", 1.0, 0, 0.55), brow=(-232, -26, 6), mouth=("tremble", 170, 30)),
    "scared+": dict(eye=("wide", 1.08, 0, 0.45), brow=(-248, -30, 6), mouth=("cry", 210, 150), accent="sweat"),
    "surprised": dict(eye=("wide", 1.0, 0, 0.8), brow=(-255, -6, 34), mouth=("o", 70, 84)),
    "surprised+": dict(eye=("wide", 1.1, 0, 0.6), brow=(-270, -8, 40), mouth=("o", 100, 130)),
    "shocked": dict(eye=("wide", 1.12, 0, 0.5), brow=(-275, -10, 40), mouth=("o", 120, 160)),
    "nervous": dict(eye=("open", 0.9, -6, 0.8, "dart"), brow=(-205, -20, 4), mouth=("wobble", 190, 18),
                    accent="sweat"),
    "worried": dict(eye=("open", 0.9, -8, 0.95), brow=(-205, -22, 2), mouth=("frown", 140, -20)),
    "confused": dict(eye=("open", 0.85, 0, 0.95), brow=(-185, 14, 4), brow_r=(-245, -10, 30),
                     mouth=("wobble", 140, 12)),
    "curious": dict(eye=("open", 1.0, 0, 1.0), brow=(-195, 0, 14), brow_r=(-240, -8, 28), mouth=("o", 46, 40)),
    "relieved": dict(eye=("closed", 1.0, -4, 1.0), brow=(-205, -12, 18), mouth=("smile", 190, 40)),
    "tired": dict(eye=("open", 0.45, -6, 1.0), brow=(-180, -6, 8), mouth=("o", 50, 34)),
    "angry": dict(eye=("open", 0.7, 16, 0.8), brow=(-150, 26, -4), mouth=("frown", 200, -50)),
    "angry+": dict(eye=("open", 0.6, 20, 0.75), brow=(-140, 32, -6), mouth=("grit", 230, 60)),
    "furious": dict(eye=("wide", 1.0, 18, 0.5), brow=(-140, 34, -8), mouth=("cry", 250, 160)),
    "annoyed": dict(eye=("open", 0.5, 8, 0.9), brow=(-160, 12, 0), mouth=("line", 160, -6)),
    "determined": dict(eye=("open", 0.75, 12, 0.85), brow=(-160, 18, 0), mouth=("line", 170, -4)),
    "confident": dict(eye=("open", 0.8, 6, 1.0), brow=(-185, 6, 10), mouth=("smirk", 190, 40)),
    "smirking": dict(eye=("open", 0.7, 6, 1.0), brow=(-180, 6, 10), brow_r=(-215, -6, 24), mouth=("smirk", 200, 50)),
    "suspicious": dict(eye=("open", 0.45, 6, 0.9, "side"), brow=(-160, 12, 0), mouth=("line", 140, -10)),
    "disgusted": dict(eye=("open", 0.55, 12, 0.9), brow=(-160, 20, 0), mouth=("pout", 150, -30)),
}
GAZE = {"center": (0, 0), "left": (-46, 0), "right": (46, 0), "up": (0, -34), "down": (0, 30)}


def _curve(p0, c, p1, n=32):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0],
             (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]) for t in (i / n for i in range(n + 1))]


def _stroke(d, pts, width, fill=INK, taper=0.0):
    n = len(pts)
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
        u = i / max(1, n - 2)
        w = width * (1.0 - taper * abs(2 * u - 1) ** 1.5)
        r = w / 2
        m = max(1, int(math.hypot(x1 - x0, y1 - y0) / 3))
        for k in range(m + 1):
            x, y = x0 + (x1 - x0) * k / m, y0 + (y1 - y0) * k / m
            d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def _hex(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def _eye(img, cx, cy, side, spec, traits, blink, gaze):
    kind, opening, tilt, pupil = spec[:4]
    look = spec[4] if len(spec) > 4 else None
    almond = traits.get("eye") == "almond"
    w = 84 if not almond else 92
    h = 104 if not almond else 82
    gx, gy = GAZE[gaze]
    if look == "away":
        gx, gy = gx - 30, gy + 18
    elif look == "down":
        gy += 26
    elif look == "side":
        gx += 40
    elif look == "dart":
        gx += -20
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if blink == "closed" or kind in ("closed", "arc"):
        bend = -50 if kind == "arc" else 34
        _stroke(d, _curve((cx - w * 1.05, cy + 4), (cx, cy + bend * 1.5), (cx + w * 1.05, cy + 4)), 30, taper=0.5)
        if traits.get("lashes"):
            ox = cx + side * w * 1.02
            _stroke(d, [(ox, cy + 2), (ox + side * 44, cy - 14)], 16)
        img.alpha_composite(layer)
        return
    if blink == "half":
        opening = min(opening, 0.45)
    hh = h * (1.18 if kind == "wide" else 1.0)
    ww = w * (1.1 if kind == "wide" else 1.0)
    box = (cx - ww, cy - hh, cx + ww, cy + hh)
    if kind == "wide":
        d.ellipse(box, fill=WHITE, outline=INK, width=22)
    else:
        d.ellipse(box, fill=WHITE)
    iris = _hex(traits.get("iris", "#5A3A24"))
    ir = (w * 0.78 if kind != "wide" else w * 0.62) * (1.0 if kind != "wide" else pupil + 0.3)
    ix, iy = cx + gx * 0.9, cy + gy * 0.9 + (0 if kind == "wide" else hh * 0.06)
    d.ellipse((ix - ir * 0.92, iy - ir, ix + ir * 0.92, iy + ir), fill=iris)
    pr = ir * 0.55 * pupil
    d.ellipse((ix - pr, iy - pr * 1.08, ix + pr, iy + pr * 1.08), fill=INK)
    g1, g2 = ir * 0.34, ir * 0.16
    d.ellipse((ix - ir * 0.42 - g1, iy - ir * 0.42 - g1, ix - ir * 0.42 + g1, iy - ir * 0.42 + g1), fill=WHITE)
    d.ellipse((ix + ir * 0.36 - g2, iy + ir * 0.30 - g2, ix + ir * 0.36 + g2, iy + ir * 0.30 + g2), fill=WHITE)
    if kind == "tearful":                                       # a wet line along the lower lid, an extra glint
        d.chord((cx - ww * 0.95, cy + hh * 0.35, cx + ww * 0.95, cy + hh * 1.02), 0, 180, fill=(170, 215, 245, 220))
        g3 = ir * 0.12
        d.ellipse((ix + ir * 0.05 - g3, iy - ir * 0.55 - g3, ix + ir * 0.05 + g3, iy - ir * 0.55 + g3), fill=WHITE)
    # clip to the eye shape and lower the upper lid
    mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(mask)
    md.ellipse(box, fill=255)
    top = cy - hh + 2 * hh * (1.0 - opening)
    slope = math.tan(math.radians(tilt)) * side
    if opening < 0.999:
        md.polygon([(cx - ww - 40, 0), (cx + ww + 40, 0), (cx + ww + 40, top + slope * (ww + 40)),
                    (cx - ww - 40, top - slope * (ww + 40))], fill=0)
    if almond:                                                  # flatter lower lid
        md.rectangle((cx - ww - 10, cy + hh * 0.72, cx + ww + 10, cy + hh + 10), fill=0)
    layer.putalpha(Image.composite(layer.getchannel("A"), Image.new("L", img.size, 0), mask))
    d = ImageDraw.Draw(layer)
    lid_y = (lambda x: top + slope * (x - cx)) if opening < 0.999 else None
    if lid_y:
        _stroke(d, [(x, lid_y(x)) for x in (cx - ww * 1.02, cx, cx + ww * 1.02)], 30, taper=0.2)
    else:
        arc = _curve((cx - ww * 1.0, cy - hh * 0.15), (cx, cy - hh * 1.32), (cx + ww * 1.0, cy - hh * 0.15))
        _stroke(d, arc, 30, taper=0.3)
    edge_y = lid_y(cx + side * ww) if lid_y else cy - hh * 0.15
    flick = 40 if almond else 32
    _stroke(d, [(cx + side * ww * 0.9, edge_y + 2), (cx + side * (ww + flick), edge_y - 18)], 22, taper=0.4)
    if traits.get("lashes"):
        for k, (dx, dy) in enumerate(((30, -30), (40, -6))):
            ox = cx + side * (ww * 0.98)
            _stroke(d, [(ox, edge_y + 10 + k * 26), (ox + side * dx, edge_y + dy + k * 26)], 15, taper=0.5)
    img.alpha_composite(layer)


def _brow(d, cx, cy, side, spec, weight, slit=False):
    dy, tilt, arch = spec
    a = math.radians(tilt) * (1 if side < 0 else -1)
    pts = []
    for i in range(25):
        t = i / 12.0 - 1.0
        lx, ly = t * 105, -arch * (1 - t * t)
        pts.append((cx + lx * math.cos(a) - ly * math.sin(a), cy + dy + lx * math.sin(a) + ly * math.cos(a)))
    inner_first = pts if side > 0 else pts[::-1]
    th = 34 * weight
    for i in range(len(inner_first) - 1):
        u = i / (len(inner_first) - 2)
        if slit and 0.55 < u < 0.66:
            continue
        w = th * (1.0 - 0.55 * u)
        _stroke(d, inner_first[i:i + 2], w)


def _mouth(d, spec, speak, lip=None):
    kind, w, c = spec
    w, c = w * 1.45, c * 1.3                                    # sized for a phone screen
    y = MY
    fill = MOUTH if lip is None else _hex(lip)
    if speak != "rest":
        ww, hh = {"small": (120, 60), "wide": (190, 110), "round": (84, 92), "closed": (160, 8)}[speak]
        if speak == "closed":
            _stroke(d, _curve((CX - ww, y), (CX, y + 18), (CX + ww, y)), 24)
        else:
            d.ellipse((CX - ww, y - hh * 0.5, CX + ww, y + hh), fill=fill, outline=INK, width=20)
            if speak == "wide":
                d.chord((CX - ww * 0.7, y - hh * 0.45, CX + ww * 0.7, y + hh * 0.2), 180, 360, fill=TEETH)
        return
    if kind == "line":
        _stroke(d, _curve((CX - w / 2, y), (CX, y + c), (CX + w / 2, y)), 32, taper=0.4)
    elif kind in ("smile", "frown"):
        _stroke(d, _curve((CX - w / 2, y - c * 0.25), (CX, y + c), (CX + w / 2, y - c * 0.25)), 34, taper=0.35)
    elif kind == "grin":
        top = _curve((CX - w / 2, y - 20), (CX, y + 10), (CX + w / 2, y - 20))
        low = _curve((CX + w / 2, y - 20), (CX, y + c), (CX - w / 2, y - 20))
        d.polygon(top + low, fill=fill)
        d.polygon(top + _curve((CX + w / 2, y - 20), (CX, y + 40), (CX - w / 2, y - 20)), fill=TEETH)
        d.chord((CX - w * 0.22, y + c * 0.45, CX + w * 0.22, y + c * 0.95), 180, 360, fill=TONGUE)
        _stroke(d, top + low, 22)
    elif kind == "smirk":
        _stroke(d, _curve((CX - w / 2, y + 6), (CX + w * 0.1, y + c * 0.5), (CX + w / 2, y - c * 0.6)), 24, taper=0.4)
    elif kind == "wobble":
        pts = [(CX - w / 2 + w * i / 30, y + c * math.sin(i / 30 * math.pi * 3)) for i in range(31)]
        _stroke(d, pts, 30)
    elif kind == "pout":
        _stroke(d, _curve((CX - w / 2, y + 10), (CX - w * 0.1, y + c - 6), (CX + w / 2, y - 4)), 26, taper=0.3)
        _stroke(d, [(CX + w / 2 - 6, y - 4), (CX + w / 2 + 14, y - 16)], 16)
    elif kind == "o":
        d.ellipse((CX - w / 2, y - c * 0.4, CX + w / 2, y + c * 0.6), fill=fill, outline=INK, width=24)
    elif kind in ("tremble", "cry"):
        opened = kind == "cry"
        pts = [(CX - w / 2 + w * i / 30, y - (c if opened else 0) * 0.3 + 10 * math.sin(i / 30 * math.pi * 5))
               for i in range(31)]
        if opened:
            low = _curve((CX + w / 2, y), (CX, y + c), (CX - w / 2, y))
            d.polygon(pts + low, fill=fill)
            _stroke(d, pts + low + [pts[0]], 20)
        else:
            _stroke(d, _curve((CX - w / 2, y + 8), (CX, y + c), (CX + w / 2, y + 8)), 22)
            _stroke(d, [(p[0], p[1] + 8) for p in pts[8:23]], 14)
    elif kind == "grit":
        d.rounded_rectangle((CX - w / 2, y - c / 2, CX + w / 2, y + c / 2), radius=int(c * 0.4), fill=TEETH, outline=INK,
                            width=20)
        _stroke(d, [(CX - w / 2 + 20, y), (CX + w / 2 - 20, y)], 10)


def _accents(img, accent, traits):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if accent in ("blush",) or traits.get("_blush"):
        for x in (CX - SEP - 60, CX + SEP + 60):
            d.ellipse((x - 120, EY + 150, x + 120, EY + 250), fill=(240, 104, 112, 150))
        layer = layer.filter(ImageFilter.GaussianBlur(26))
        d = ImageDraw.Draw(layer)
        for x in (CX - SEP - 60, CX + SEP + 60):
            for k in (-40, 0, 40):
                _stroke(d, [(x + k - 12, EY + 222), (x + k + 14, EY + 178)], 10, (205, 70, 80, 210))
    if accent in ("tear", "tears"):
        streams = ((-1, CX - SEP + 30),) if accent == "tear" else ((-1, CX - SEP + 30), (1, CX + SEP - 30))
        for side, x in streams:
            y0 = EY + 96
            pts = [(x + 6 * math.sin(i / 3.0), y0 + i * 14) for i in range(14 if accent == "tears" else 7)]
            _stroke(d, pts, 28, TEAR, taper=0.3)
            ex, ey = pts[-1]
            d.ellipse((ex - 26, ey - 8, ex + 26, ey + 40), fill=TEAR)
    if accent == "sweat":
        x, y = CX + SEP + 190, EY - 200
        d.polygon([(x, y - 80), (x - 40, y + 10), (x + 40, y + 10)], fill=(150, 212, 238, 255))
        d.ellipse((x - 42, y - 28, x + 42, y + 56), fill=(150, 212, 238, 255), outline=INK, width=10)
    img.alpha_composite(layer)


def draw(traits, emotion, intensity=0.5, gaze="center", blink="open", mouth="rest", accent=None):
    key = emotion + "+" if intensity >= 0.75 and emotion + "+" in L else emotion
    x = L.get(key) or L.get(emotion) or L["neutral"]
    acc = x.get("accent", "none") if accent is None else accent
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if traits.get("freckles"):
        for fx, fy in ((-70, 150), (-30, 182), (-110, 196), (-150, 160)):
            for sx in (-1, 1):
                d.ellipse((CX + sx * (SEP + fx * -1) - 12, EY + fy - 12, CX + sx * (SEP + fx * -1) + 12, EY + fy + 12),
                          fill=(150, 84, 60, 150))
    if acc == "blush":
        _accents(img, "blush", traits)
        acc_after = "none"
    else:
        acc_after = acc
    for side in (-1, 1):
        _eye(img, CX + side * SEP, EY, side, x["eye"], traits, blink, gaze)
    d = ImageDraw.Draw(img)
    gx, gy = GAZE[gaze]
    weight = traits.get("brow", 1.0)
    for side in (-1, 1):
        spec = x.get("brow_r", x["brow"]) if side > 0 else x["brow"]
        _brow(d, CX + side * SEP + gx * 0.3, EY + gy * 0.3, side, spec, weight,
              slit=traits.get("brow_slit") and side < 0)
    _mouth(d, x["mouth"], mouth, traits.get("lip"))
    if acc_after not in ("none", None):
        _accents(img, acc_after, traits)
    return zoom(img)


def zoom(img, k=ZOOM, focus=FOCUS):
    """Enlarge the drawn features about the face centre (the canvas keeps its size and mapping)."""
    half = S / (2 * k)
    box = (int(focus[0] - half), int(focus[1] - half), int(focus[0] + half), int(focus[1] + half))
    return img.crop(box).resize((S, S), Image.LANCZOS)
