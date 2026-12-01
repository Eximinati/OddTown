"""Oddtown Studio — Style 02 (Roblox-like) Stylized Expression Generator.

100% original procedural Pillow artwork (supersampled 2048 -> 1024).
Zero realistic irises, zero detailed teeth lines, zero human lips.
Supports 3 face families (face_a, face_b, face_c) and 18 cohesive expressions.
"""
import math
import os
from PIL import Image, ImageDraw

EXPRESSIONS = (
    "neutral", "happy", "excited", "laughing", "smirking", "confused",
    "suspicious", "surprised", "shocked", "scared", "angry", "annoyed",
    "sad", "worried", "determined", "embarrassed", "disgusted", "tired",
)

INK = (26, 22, 24, 255)
WHITE = (248, 248, 252, 255)
MOUTH_DARK = (58, 24, 28, 255)
TONGUE = (222, 108, 114, 255)
BLUSH = (232, 128, 118, 115)


def _pill(draw, cx, cy, rx, ry, fill=INK):
    draw.rounded_rectangle((cx - rx, cy - ry, cx + rx, cy + ry), radius=min(rx, ry), fill=fill)


def _brow(draw, cx, cy, w, h, tilt_deg, curve=0.0, fill=INK):
    a = math.radians(tilt_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(13):
        t = (i / 12.0) * 2 - 1
        lx, ly = t * (w / 2), -curve * (1 - t * t) - h / 2
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    for i in range(12, -1, -1):
        t = (i / 12.0) * 2 - 1
        lx, ly = t * (w / 2), -curve * (1 - t * t) + h / 2
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    draw.polygon(pts, fill=fill)


def _cartoon_eye(draw, cx, cy, rx, ry, pdx=0, pdy=0, pr=22,
                 clip_top=0.0, clip_bot=0.0, stroke=18):
    """Bold cartoon eye: crisp dark outline + pure white sclera + simple dark dot pupil (zero iris)."""
    draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=WHITE, outline=INK, width=stroke)
    draw.ellipse((cx + pdx - pr, cy + pdy - pr, cx + pdx + pr, cy + pdy + pr), fill=INK)
    if clip_top > 0:
        yt = cy - ry + 2 * ry * clip_top
        draw.rectangle((cx - rx - 12, cy - ry - 12, cx + rx + 12, yt), fill=(0, 0, 0, 0))
        draw.line((cx - rx - 4, yt, cx + rx + 4, yt), fill=INK, width=stroke)
    if clip_bot > 0:
        yb = cy + ry - 2 * ry * clip_bot
        draw.rectangle((cx - rx - 12, yb, cx + rx + 12, cy + ry + 12), fill=(0, 0, 0, 0))
        draw.line((cx - rx - 4, yb, cx + rx + 4, yb), fill=INK, width=stroke)


def _curve_line(draw, pts, width=18, fill=INK):
    draw.line(pts, fill=fill, width=width, joint="curve")


def draw_expression(family, expr, out_path):
    """Render 1024x1024 transparent decal for family in {face_a, face_b, face_c}."""
    S = 2048
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Balanced classic R6-avatar proportions (kept cleanly below forehead bangs so brows always read)
    lx, rx = int(S * 0.37), int(S * 0.63)
    ey = int(S * 0.50)
    by = int(S * 0.38)
    my = int(S * 0.67)

    if family == "face_c":
        # Warm soft blush cheeks for certain warm/emotional states
        if expr in ("happy", "excited", "laughing", "embarrassed", "neutral"):
            d.ellipse((lx - 135, ey + 95, lx + 25, ey + 175), fill=BLUSH)
            d.ellipse((rx - 25, ey + 95, rx + 135, ey + 175), fill=BLUSH)

    # Choose eye style:
    # - face_a: iconic pill dots/arcs for everything (classic Roblox-minimalist)
    # - face_b: hybrid pill dots on calm beats + crisp bold cartoon eyes on high-intensity beats (like upstream assets/generated/faces)
    # - face_c: pill dots with warm highlight glint + expressive cartoon eyes on shock/angry
    use_cartoon = (
        (family == "face_b" and expr in ("surprised", "shocked", "scared", "angry", "annoyed", "confused", "suspicious", "determined", "disgusted", "worried"))
        or (family == "face_c" and expr in ("surprised", "shocked", "scared", "angry", "suspicious"))
    )

    if expr == "neutral":
        if family != "face_a":
            _brow(d, lx, by + 20, 140, 26, -3, 6)
            _brow(d, rx, by + 20, 140, 26, 3, 6)
        _pill(d, lx, ey, 38, 84)
        _pill(d, rx, ey, 38, 84)
        _curve_line(d, [(int(S * 0.42), my - 4), (int(S * 0.50), my + 24), (int(S * 0.58), my - 4)], width=20)

    elif expr == "happy":
        if family != "face_a":
            _brow(d, lx, by + 2, 145, 26, -8, 14)
            _brow(d, rx, by + 2, 145, 26, 8, 14)
        _pill(d, lx, ey - 2, 40, 88)
        _pill(d, rx, ey - 2, 40, 88)
        if family == "face_c":
            d.ellipse((lx - 12, ey - 48, lx + 12, ey - 24), fill=WHITE)
            d.ellipse((rx - 12, ey - 48, rx + 12, ey - 24), fill=WHITE)
        d.arc((int(S * 0.39), my - 58, int(S * 0.61), my + 52), start=12, end=168, fill=INK, width=22)

    elif expr == "excited":
        _brow(d, lx, by - 28, 135, 22, -12, 18)
        _brow(d, rx, by - 28, 135, 22, 12, 18)
        _pill(d, lx, ey - 8, 38, 88)
        _pill(d, rx, ey - 8, 38, 88)
        d.ellipse((lx - 16, ey - 54, lx + 14, ey - 24), fill=WHITE)
        d.ellipse((rx - 16, ey - 54, rx + 14, ey - 24), fill=WHITE)
        # Clean cartoon open smile (simple solid dark mouth + warm tongue, zero detailed teeth)
        box = (int(S * 0.39), my - 26, int(S * 0.61), my + 98)
        d.chord(box, start=0, end=180, fill=MOUTH_DARK, outline=INK, width=18)
        d.chord((int(S * 0.44), my + 32, int(S * 0.56), my + 92), start=0, end=180, fill=TONGUE)

    elif expr == "laughing":
        _brow(d, lx, by - 20, 135, 22, -10, 16)
        _brow(d, rx, by - 20, 135, 22, 10, 16)
        # Happy closed arch eyes ^_^
        d.arc((lx - 68, ey - 44, lx + 68, ey + 56), start=195, end=345, fill=INK, width=24)
        d.arc((rx - 68, ey - 44, rx + 68, ey + 56), start=195, end=345, fill=INK, width=24)
        box = (int(S * 0.38), my - 24, int(S * 0.62), my + 106)
        d.chord(box, start=0, end=180, fill=MOUTH_DARK, outline=INK, width=18)
        d.chord((int(S * 0.44), my + 36, int(S * 0.56), my + 100), start=0, end=180, fill=TONGUE)

    elif expr == "smirking":
        _brow(d, lx, by + 16, 135, 22, 8, -4)
        _brow(d, rx, by - 12, 135, 22, -8, 12)
        _pill(d, lx, ey + 4, 34, 64)
        _pill(d, rx, ey - 4, 34, 68)
        d.line((int(S * 0.39), ey - 44, int(S * 0.45), ey - 32), fill=INK, width=18)
        _curve_line(d, [(int(S * 0.41), my + 14), (int(S * 0.52), my + 24), (int(S * 0.62), my - 18)], width=18)

    elif expr == "confused":
        _brow(d, lx, by - 16, 135, 22, -14, 14)
        _brow(d, rx, by + 22, 135, 22, -6, -8)
        if use_cartoon:
            _cartoon_eye(d, lx, ey, 92, 102, pdx=16, pdy=-10, pr=22)
            _cartoon_eye(d, rx, ey + 10, 74, 80, pdx=14, pdy=-8, pr=20, clip_top=0.20)
        else:
            _pill(d, lx, ey - 6, 34, 78)
            _pill(d, rx, ey + 12, 30, 56)
        _curve_line(d, [(int(S * 0.42), my + 18), (int(S * 0.50), my - 4), (int(S * 0.58), my + 16)], width=18)

    elif expr == "suspicious":
        _brow(d, lx, by + 28, 148, 22, 8, -4)
        _brow(d, rx, by + 8, 148, 22, -6, 6)
        if use_cartoon:
            _cartoon_eye(d, lx, ey + 8, 92, 84, pdx=26, pr=22, clip_top=0.45, clip_bot=0.10)
            _cartoon_eye(d, rx, ey + 8, 92, 84, pdx=26, pr=22, clip_top=0.45, clip_bot=0.10)
        else:
            _pill(d, lx, ey + 14, 46, 30)
            _pill(d, rx, ey + 14, 46, 30)
            d.line((lx - 58, ey - 10, lx + 58, ey - 10), fill=INK, width=20)
            d.line((rx - 58, ey - 10, rx + 58, ey - 10), fill=INK, width=20)
        _curve_line(d, [(int(S * 0.43), my + 16), (int(S * 0.58), my + 6)], width=18)

    elif expr == "surprised":
        _brow(d, lx, by - 42, 138, 22, -12, 22)
        _brow(d, rx, by - 42, 138, 22, 12, 22)
        if use_cartoon:
            _cartoon_eye(d, lx, ey, 102, 114, pr=20)
            _cartoon_eye(d, rx, ey, 102, 114, pr=20)
        else:
            _pill(d, lx, ey, 40, 92)
            _pill(d, rx, ey, 40, 92)
        d.ellipse((int(S * 0.445), my - 18, int(S * 0.555), my + 82), fill=MOUTH_DARK, outline=INK, width=18)

    elif expr == "shocked":
        _brow(d, lx, by - 64, 145, 22, -18, 26)
        _brow(d, rx, by - 64, 145, 22, 18, 26)
        _cartoon_eye(d, lx, ey, 114, 124, pr=15, stroke=20)
        _cartoon_eye(d, rx, ey, 114, 124, pr=15, stroke=20)
        d.ellipse((int(S * 0.43), my - 24, int(S * 0.57), my + 104), fill=MOUTH_DARK, outline=INK, width=20)

    elif expr == "scared":
        _brow(d, lx, by - 30, 142, 22, -26, 20)
        _brow(d, rx, by - 30, 142, 22, 26, 20)
        if use_cartoon:
            _cartoon_eye(d, lx, ey + 6, 106, 116, pdy=6, pr=14, stroke=18)
            _cartoon_eye(d, rx, ey + 6, 106, 116, pdy=6, pr=14, stroke=18)
        else:
            _pill(d, lx, ey, 44, 88)
            _pill(d, rx, ey, 44, 88)
        # Wavy anxious mouth
        _curve_line(d, [(int(S * 0.39), my + 24), (int(S * 0.45), my - 2), (int(S * 0.50), my + 22),
                        (int(S * 0.55), my - 2), (int(S * 0.61), my + 24)], width=20)

    elif expr == "angry":
        _brow(d, lx + 12, by + 14, 172, 28, 20, -4)
        _brow(d, rx - 12, by + 14, 172, 28, -20, -4)
        if use_cartoon:
            _cartoon_eye(d, lx, ey + 10, 114, 118, pr=26, clip_top=0.14)
            _cartoon_eye(d, rx, ey + 10, 114, 118, pr=26, clip_top=0.14)
        else:
            _pill(d, lx, ey + 10, 38, 76)
            _pill(d, rx, ey + 10, 38, 76)
        d.arc((int(S * 0.40), my + 4, int(S * 0.60), my + 78), start=198, end=342, fill=INK, width=22)

    elif expr == "annoyed":
        _brow(d, lx, by + 26, 150, 22, 12, 0)
        _brow(d, rx, by + 26, 150, 22, -12, 0)
        if use_cartoon:
            _cartoon_eye(d, lx, ey + 10, 88, 86, pdx=-14, pr=22, clip_top=0.48)
            _cartoon_eye(d, rx, ey + 10, 88, 86, pdx=-14, pr=22, clip_top=0.48)
        else:
            _pill(d, lx, ey + 12, 38, 42)
            _pill(d, rx, ey + 12, 38, 42)
        _curve_line(d, [(int(S * 0.42), my + 24), (int(S * 0.50), my + 12), (int(S * 0.58), my + 22)], width=18)

    elif expr == "sad":
        _brow(d, lx, by + 6, 138, 22, -22, 10)
        _brow(d, rx, by + 6, 138, 22, 22, 10)
        _pill(d, lx, ey + 12, 32, 66)
        _pill(d, rx, ey + 12, 32, 66)
        if family == "face_c":
            d.ellipse((lx - 10, ey - 24, lx + 12, ey - 2), fill=WHITE)
            d.ellipse((rx - 10, ey - 24, rx + 12, ey - 2), fill=WHITE)
        d.arc((int(S * 0.41), my + 6, int(S * 0.59), my + 76), start=196, end=344, fill=INK, width=18)

    elif expr == "worried":
        _brow(d, lx, by - 4, 140, 22, -24, 14)
        _brow(d, rx, by - 4, 140, 22, 24, 14)
        if use_cartoon:
            _cartoon_eye(d, lx, ey + 8, 90, 96, pdx=10, pdy=6, pr=20)
            _cartoon_eye(d, rx, ey + 8, 90, 96, pdx=10, pdy=6, pr=20)
        else:
            _pill(d, lx, ey + 6, 34, 72)
            _pill(d, rx, ey + 6, 34, 72)
        d.arc((int(S * 0.42), my + 10, int(S * 0.58), my + 68), start=195, end=345, fill=INK, width=18)

    elif expr == "determined":
        _brow(d, lx + 10, by + 16, 152, 24, 16, 4)
        _brow(d, rx - 10, by + 16, 152, 24, -16, 4)
        if use_cartoon:
            _cartoon_eye(d, lx, ey + 6, 90, 90, pdx=8, pr=24, clip_top=0.25)
            _cartoon_eye(d, rx, ey + 6, 90, 90, pdx=8, pr=24, clip_top=0.25)
        else:
            _pill(d, lx, ey + 4, 34, 70)
            _pill(d, rx, ey + 4, 34, 70)
        _curve_line(d, [(int(S * 0.41), my + 14), (int(S * 0.50), my + 24), (int(S * 0.60), my + 2)], width=18)

    elif expr == "embarrassed":
        _brow(d, lx, by - 6, 132, 20, -18, 14)
        _brow(d, rx, by - 6, 132, 20, 18, 14)
        d.ellipse((lx - 140, ey + 88, lx + 25, ey + 170), fill=(235, 112, 108, 155))
        d.ellipse((rx - 25, ey + 88, rx + 140, ey + 170), fill=(235, 112, 108, 155))
        _pill(d, lx + 12, ey + 4, 30, 62)
        _pill(d, rx + 12, ey + 4, 30, 62)
        _curve_line(d, [(int(S * 0.43), my + 14), (int(S * 0.48), my + 4), (int(S * 0.53), my + 16), (int(S * 0.57), my + 4)], width=16)

    elif expr == "disgusted":
        _brow(d, lx, by + 20, 142, 22, 18, -6)
        _brow(d, rx, by + 12, 142, 22, -10, 6)
        if use_cartoon:
            _cartoon_eye(d, lx, ey + 8, 86, 82, pdx=-12, pr=20, clip_top=0.45, clip_bot=0.18)
            _cartoon_eye(d, rx, ey + 8, 86, 82, pdx=-12, pr=20, clip_top=0.35, clip_bot=0.18)
        else:
            d.line((lx - 45, ey - 14, lx + 35, ey + 8), fill=INK, width=20)
            d.line((lx + 35, ey + 8, lx - 45, ey + 30), fill=INK, width=20)
            d.line((rx + 45, ey - 14, rx - 35, ey + 8), fill=INK, width=20)
            d.line((rx - 35, ey + 8, rx + 45, ey + 30), fill=INK, width=20)
        _curve_line(d, [(int(S * 0.40), my + 24), (int(S * 0.47), my + 4), (int(S * 0.53), my + 24), (int(S * 0.60), my + 8)], width=18)

    elif expr == "tired":
        _brow(d, lx, by + 26, 138, 20, -10, 8)
        _brow(d, rx, by + 26, 138, 20, 10, 8)
        # Half-lidded drooping eyes
        d.arc((lx - 52, ey - 18, lx + 52, ey + 44), start=5, end=175, fill=INK, width=20)
        d.arc((rx - 52, ey - 18, rx + 52, ey + 44), start=5, end=175, fill=INK, width=20)
        d.arc((lx - 42, ey + 48, lx + 42, ey + 84), start=10, end=170, fill=(90, 70, 75, 130), width=10)
        d.arc((rx - 42, ey + 48, rx + 42, ey + 84), start=10, end=170, fill=(90, 70, 75, 130), width=10)
        d.ellipse((int(S * 0.46), my + 4, int(S * 0.54), my + 52), fill=MOUTH_DARK, outline=INK, width=16)

    out = img.resize((1024, 1024), Image.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out.save(out_path)
    return out_path


def generate_library(base_dir):
    for fam in ("face_a", "face_b", "face_c"):
        for expr in EXPRESSIONS:
            draw_expression(fam, expr, os.path.join(base_dir, fam, f"{expr}.png"))


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(root, "assets", "style02", "faces")
    generate_library(out)
    print(f"Generated 3 families x {len(EXPRESSIONS)} expressions in {out}")
