"""Oddtown Studio — Subphase 1.1 Facial Design Experiments (F1, F2, F3).

Generates 3 genuinely distinct stylized face families (zero realistic irises, lips, or human teeth):
- F1_classic_minimal: Bold, close-set vertical pill eyes, zero brow clutter on calm states, generous deep U-smile.
- F2_expressive_cartoon: Playful asymmetrical brows, expressive cartoon eyes (white sclera + large pupils on high emotions), lively D-smile & smirk.
- F3_modern_avatar: Soft rounded eyes with single clean graphic shine + subtle warm cheek blush + tapered curved brows + charming grin.

Tests 4 minimal expressions: neutral, happy, surprised, angry.
"""
import math
import os
from PIL import Image, ImageDraw

FAMILIES_V11 = ("F1", "F2", "F3")
EXPRS_MIN = ("neutral", "happy", "surprised", "angry")

INK = (24, 20, 22, 255)
WHITE = (250, 250, 252, 255)
MOUTH_DARK = (56, 22, 26, 255)
TONGUE = (224, 106, 112, 255)
BLUSH_SOFT = (232, 118, 108, 95)


def _pill(d, cx, cy, rx, ry, fill=INK):
    d.rounded_rectangle((cx - rx, cy - ry, cx + rx, cy + ry), radius=min(rx, ry), fill=fill)


def _taper_brow(d, cx, cy, w, h_mid, tilt_deg, curve=12.0, fill=INK):
    """Curved tapered eyebrow (wider in inner/middle, softly tapered ends)."""
    a = math.radians(tilt_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(17):
        t = (i / 16.0) * 2 - 1
        th = h_mid * (1.0 - 0.55 * (t * t))
        lx, ly = t * (w / 2), -curve * (1 - t * t) - th / 2
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    for i in range(16, -1, -1):
        t = (i / 16.0) * 2 - 1
        th = h_mid * (1.0 - 0.55 * (t * t))
        lx, ly = t * (w / 2), -curve * (1 - t * t) + th / 2
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    d.polygon(pts, fill=fill)


def _bezier_arc(d, pts, width=22, fill=INK):
    """Smooth quadratic/multi-segment polyline with rounded endcaps."""
    d.line(pts, fill=fill, width=width, joint="curve")
    r = width // 2
    for x, y in (pts[0], pts[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def _smooth_arc_pts(x0, y0, cx, cy, x1, y1, steps=20):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        pts.append((mt * mt * x0 + 2 * mt * t * cx + t * t * x1,
                    mt * mt * y0 + 2 * mt * t * cy + t * t * y1))
    return pts


def _cartoon_eye_bold(d, cx, cy, rx, ry, pdx=0, pdy=0, pr=34, clip_top=0.0, stroke=20):
    """Clean stylized cartoon eye: white fill, bold dark outline, large dark dot pupil (zero iris)."""
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=WHITE, outline=INK, width=stroke)
    d.ellipse((cx + pdx - pr, cy + pdy - pr, cx + pdx + pr, cy + pdy + pr), fill=INK)
    if clip_top > 0:
        yt = cy - ry + 2 * ry * clip_top
        d.rectangle((cx - rx - 14, cy - ry - 14, cx + rx + 14, yt), fill=(0, 0, 0, 0))
        d.line((cx - rx - 6, yt, cx + rx + 6, yt), fill=INK, width=stroke)


def generate_v11(family, expr, out_path):
    S = 2048
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    if family == "F1":
        # Classic Minimalist: bold closer-set pill eyes, confident deep curved mouth, no clutter
        lx, rx = int(S * 0.41), int(S * 0.59)
        ey = int(S * 0.495)
        my = int(S * 0.655)
        if expr == "neutral":
            _pill(d, lx, ey, 56, 108)
            _pill(d, rx, ey, 56, 108)
            _bezier_arc(d, _smooth_arc_pts(S * 0.385, my - 4, S * 0.50, my + 74, S * 0.615, my - 4), width=26)
        elif expr == "happy":
            _pill(d, lx, ey - 8, 58, 114)
            _pill(d, rx, ey - 8, 58, 114)
            _bezier_arc(d, _smooth_arc_pts(S * 0.34, my - 26, S * 0.50, my + 148, S * 0.66, my - 26), width=28)
        elif expr == "surprised":
            _taper_brow(d, lx, ey - 175, 146, 26, -10, 18)
            _taper_brow(d, rx, ey - 175, 146, 26, 10, 18)
            _pill(d, lx, ey, 60, 124)
            _pill(d, rx, ey, 60, 124)
            d.ellipse((int(S * 0.435), my - 12, int(S * 0.565), my + 114), fill=MOUTH_DARK, outline=INK, width=24)
        elif expr == "angry":
            _taper_brow(d, lx + 12, ey - 126, 170, 30, 22, -4)
            _taper_brow(d, rx - 12, ey - 126, 170, 30, -22, -4)
            _pill(d, lx, ey + 14, 56, 94)
            _pill(d, rx, ey + 14, 56, 94)
            _bezier_arc(d, _smooth_arc_pts(S * 0.375, my + 56, S * 0.50, my - 20, S * 0.625, my + 56), width=26)

    elif family == "F2":
        # Expressive Cartoon: playful asymmetric brows, bold eyes, dynamic D-smile & smirk
        lx, rx = int(S * 0.398), int(S * 0.602)
        ey = int(S * 0.495)
        by = int(S * 0.34)
        my = int(S * 0.665)
        if expr == "neutral":
            _taper_brow(d, lx, by + 10, 158, 25, -4, 14)
            _taper_brow(d, rx, by - 14, 158, 25, 11, 20)  # lively slight brow asymmetry
            _pill(d, lx, ey, 58, 102)
            _pill(d, rx, ey - 5, 58, 106)
            _bezier_arc(d, _smooth_arc_pts(S * 0.375, my + 8, S * 0.525, my + 82, S * 0.635, my - 20), width=26)
        elif expr == "happy":
            _taper_brow(d, lx, by - 24, 162, 26, -11, 22)
            _taper_brow(d, rx, by - 24, 162, 26, 11, 22)
            _pill(d, lx, ey - 6, 60, 110)
            _pill(d, rx, ey - 6, 60, 110)
            # Crisp D-shaped joyful cartoon mouth with warm tongue
            box = (int(S * 0.355), my - 30, int(S * 0.645), my + 140)
            d.chord(box, start=0, end=180, fill=MOUTH_DARK, outline=INK, width=24)
            d.chord((int(S * 0.43), my + 50, int(S * 0.57), my + 132), start=0, end=180, fill=TONGUE)
        elif expr == "surprised":
            _taper_brow(d, lx, by - 56, 158, 26, -16, 26)
            _taper_brow(d, rx, by - 56, 158, 26, 16, 26)
            _cartoon_eye_bold(d, lx, ey, 118, 130, pr=36, stroke=24)
            _cartoon_eye_bold(d, rx, ey, 118, 130, pr=36, stroke=24)
            d.ellipse((int(S * 0.43), my - 14, int(S * 0.57), my + 120), fill=MOUTH_DARK, outline=INK, width=24)
        elif expr == "angry":
            _taper_brow(d, lx + 16, by + 18, 180, 32, 22, -6)
            _taper_brow(d, rx - 16, by + 18, 180, 32, -22, -6)
            _cartoon_eye_bold(d, lx, ey + 10, 114, 118, pdx=8, pr=36, clip_top=0.22, stroke=24)
            _cartoon_eye_bold(d, rx, ey + 10, 114, 118, pdx=-8, pr=36, clip_top=0.22, stroke=24)
            _bezier_arc(d, _smooth_arc_pts(S * 0.37, my + 60, S * 0.50, my - 24, S * 0.63, my + 60), width=26)

    elif family == "F3":
        # Charming Modern Avatar: soft wide ovals + crisp single shine highlight + warm blush + curved grin
        lx, rx = int(S * 0.405), int(S * 0.595)
        ey = int(S * 0.495)
        by = int(S * 0.355)
        my = int(S * 0.665)
        d.ellipse((lx - 145, ey + 78, lx + 30, ey + 158), fill=BLUSH_SOFT)
        d.ellipse((rx - 30, ey + 78, rx + 145, ey + 158), fill=BLUSH_SOFT)
        if expr == "neutral":
            _taper_brow(d, lx, by + 6, 138, 22, -5, 14)
            _taper_brow(d, rx, by + 2, 138, 22, 5, 14)
            _pill(d, lx, ey, 56, 88)
            _pill(d, rx, ey, 56, 88)
            d.ellipse((lx - 22, ey - 52, lx + 10, ey - 20), fill=WHITE)
            d.ellipse((rx - 22, ey - 52, rx + 10, ey - 20), fill=WHITE)
            _bezier_arc(d, _smooth_arc_pts(S * 0.405, my - 4, S * 0.51, my + 58, S * 0.605, my - 10), width=24)
        elif expr == "happy":
            _taper_brow(d, lx, by - 16, 142, 22, -10, 20)
            _taper_brow(d, rx, by - 16, 142, 22, 10, 20)
            _pill(d, lx, ey - 6, 60, 96)
            _pill(d, rx, ey - 6, 60, 96)
            d.ellipse((lx - 24, ey - 58, lx + 12, ey - 22), fill=WHITE)
            d.ellipse((rx - 24, ey - 58, rx + 12, ey - 22), fill=WHITE)
            _bezier_arc(d, _smooth_arc_pts(S * 0.37, my - 18, S * 0.50, my + 108, S * 0.63, my - 22), width=26)
            # Subtle corner dimples
            d.line([(int(S * 0.355), my - 4), (int(S * 0.382), my - 32)], fill=INK, width=14)
            d.line([(int(S * 0.645), my - 8), (int(S * 0.618), my - 36)], fill=INK, width=14)
        elif expr == "surprised":
            _taper_brow(d, lx, by - 46, 142, 22, -14, 24)
            _taper_brow(d, rx, by - 46, 142, 22, 14, 24)
            _cartoon_eye_bold(d, lx, ey, 108, 120, pr=36, stroke=22)
            _cartoon_eye_bold(d, rx, ey, 108, 120, pr=36, stroke=22)
            d.ellipse((lx - 10, ey - 28, lx + 14, ey - 4), fill=WHITE)
            d.ellipse((rx - 10, ey - 28, rx + 14, ey - 4), fill=WHITE)
            d.ellipse((int(S * 0.44), my - 12, int(S * 0.56), my + 102), fill=MOUTH_DARK, outline=INK, width=22)
        elif expr == "angry":
            _taper_brow(d, lx + 14, by + 18, 165, 28, 20, -4)
            _taper_brow(d, rx - 14, by + 18, 165, 28, -20, -4)
            _pill(d, lx, ey + 12, 56, 76)
            _pill(d, rx, ey + 12, 56, 76)
            d.line([(lx - 66, ey - 38), (lx + 62, ey - 10)], fill=INK, width=22)
            d.line([(rx + 66, ey - 38), (rx - 62, ey - 10)], fill=INK, width=22)
            d.ellipse((lx - 18, ey - 20, lx + 6, ey + 4), fill=WHITE)
            d.ellipse((rx - 18, ey - 20, rx + 6, ey + 4), fill=WHITE)
            _bezier_arc(d, _smooth_arc_pts(S * 0.39, my + 48, S * 0.50, my - 16, S * 0.61, my + 48), width=24)

    out = img.resize((1024, 1024), Image.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out.save(out_path)
    return out_path


def generate_all(base_dir):
    for fam in FAMILIES_V11:
        for expr in EXPRS_MIN:
            generate_v11(fam, expr, os.path.join(base_dir, fam, f"{expr}.png"))


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(root, "assets", "style02", "faces_v11")
    generate_all(out)
    print(f"Generated {len(FAMILIES_V11)}x{len(EXPRS_MIN)} Subphase 1.1 faces in {out}")
