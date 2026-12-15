"""Generate crisp 1024x1024 stylized cartoon face decals (CC0 / Oddtown original).

Produces 7 expressions: neutral, happy, surprised, angry, fearful, confused, suspicious.
Supersampled at 2048x2048 and downsampled with LANCZOS for clean anti-aliased edges.
"""
import os
from PIL import Image, ImageDraw

FACES = ("neutral", "happy", "surprised", "angry", "fearful", "confused", "suspicious")


def _draw_brow(draw, cx, cy, w, h, tilt_deg, curve=0, color=(38, 28, 24, 255)):
    # Approximate thick stylized eyebrow with rounded polygon
    import math
    a = math.radians(tilt_deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    steps = 12
    for i in range(steps + 1):
        t = (i / steps) * 2 - 1  # -1..1
        lx = t * (w / 2)
        ly = -curve * (1 - t * t) - h / 2
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    for i in range(steps, -1, -1):
        t = (i / steps) * 2 - 1
        lx = t * (w / 2)
        ly = -curve * (1 - t * t) + h / 2
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    draw.polygon(pts, fill=color)


def _draw_eye(draw, cx, cy, rx, ry, look_dx=0, look_dy=0, lid_top=0.0, lid_bot=0.0,
              pupil_scale=0.62, iris_color=(52, 92, 138, 255), skin_bg=(218, 168, 128, 0)):
    # Outer soft lash ring + white sclera
    draw.ellipse((cx - rx - 6, cy - ry - 6, cx + rx + 6, cy + ry + 6), fill=(30, 24, 22, 255))
    draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(248, 248, 252, 255))

    # Iris + pupil
    irx, iry = rx * pupil_scale, ry * pupil_scale
    ix, iy = cx + look_dx, cy + look_dy
    draw.ellipse((ix - irx, iy - iry, ix + irx, iy + iry), fill=iris_color)
    prx, pry = irx * 0.56, iry * 0.56
    draw.ellipse((ix - prx, iy - pry, ix + prx, iy + pry), fill=(20, 22, 28, 255))

    # Specular catchlights
    hr = max(8, int(rx * 0.22))
    draw.ellipse((ix - irx * 0.45 - hr, iy - iry * 0.45 - hr,
                  ix - irx * 0.45 + hr, iy - iry * 0.45 + hr), fill=(255, 255, 255, 245))
    hr2 = max(4, int(hr * 0.45))
    draw.ellipse((ix + irx * 0.35 - hr2, iy + iry * 0.35 - hr2,
                  ix + irx * 0.35 + hr2, iy + iry * 0.35 + hr2), fill=(255, 255, 255, 190))

    # Eyelid masks (drawn in transparent? No, alpha-zero erase via separate mask or dark upper lid line)
    if lid_top > 0:
        cut_y = cy - ry + (2 * ry * lid_top)
        draw.rectangle((cx - rx - 10, cy - ry - 12, cx + rx + 10, cut_y), fill=(0, 0, 0, 0))
        draw.line((cx - rx - 4, cut_y, cx + rx + 4, cut_y), fill=(30, 24, 22, 255), width=14)
    if lid_bot > 0:
        cut_y = cy + ry - (2 * ry * lid_bot)
        draw.rectangle((cx - rx - 10, cut_y, cx + rx + 10, cy + ry + 12), fill=(0, 0, 0, 0))
        draw.line((cx - rx - 4, cut_y, cx + rx + 4, cut_y), fill=(30, 24, 22, 255), width=10)


def generate_face(expr, out_path):
    S = 2048
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Face region sits centered on the front UV quad (u=0..1, v=0..1)
    lx, rx_pos = int(S * 0.36), int(S * 0.64)
    ey = int(S * 0.49)
    by = int(S * 0.35)
    my = int(S * 0.65)
    line_col = (34, 24, 22, 255)

    if expr == "neutral":
        _draw_brow(d, lx, by, 190, 32, -4, curve=12)
        _draw_brow(d, rx_pos, by, 190, 32, 4, curve=12)
        _draw_eye(d, lx, ey, 84, 108, look_dx=4, look_dy=0)
        _draw_eye(d, rx_pos, ey, 84, 108, look_dx=-4, look_dy=0)
        d.arc((S * 0.42, my - 40, S * 0.58, my + 34), start=15, end=165, fill=line_col, width=18)

    elif expr == "happy":
        _draw_brow(d, lx, by - 26, 195, 32, -10, curve=24)
        _draw_brow(d, rx_pos, by - 26, 195, 32, 10, curve=24)
        _draw_eye(d, lx, ey, 88, 110, lid_bot=0.18)
        _draw_eye(d, rx_pos, ey, 88, 110, lid_bot=0.18)
        # Open joyful smile with upper teeth & tongue
        box = (int(S * 0.36), my - 48, int(S * 0.64), my + 120)
        d.chord(box, start=0, end=180, fill=(145, 42, 48, 255), outline=line_col, width=16)
        d.chord((box[0] + 18, box[1] + 2, box[2] - 18, box[1] + 54), start=0, end=180, fill=(248, 248, 250, 255))
        d.chord((int(S * 0.43), my + 48, int(S * 0.57), my + 114), start=0, end=180, fill=(224, 105, 110, 255))

    elif expr == "surprised":
        _draw_brow(d, lx, by - 54, 185, 30, -14, curve=30)
        _draw_brow(d, rx_pos, by - 54, 185, 30, 14, curve=30)
        _draw_eye(d, lx, ey, 98, 134, pupil_scale=0.45)
        _draw_eye(d, rx_pos, ey, 98, 134, pupil_scale=0.45)
        d.ellipse((int(S * 0.43), my - 22, int(S * 0.57), my + 118),
                  fill=(110, 32, 38, 255), outline=line_col, width=16)

    elif expr == "angry":
        _draw_brow(d, lx + 12, by + 34, 210, 38, 22, curve=-6)
        _draw_brow(d, rx_pos - 12, by + 34, 210, 38, -22, curve=-6)
        _draw_eye(d, lx, ey + 10, 82, 96, lid_top=0.25, pupil_scale=0.52)
        _draw_eye(d, rx_pos, ey + 10, 82, 96, lid_top=0.25, pupil_scale=0.52)
        # Gritted/tense scowl
        d.rounded_rectangle((int(S * 0.37), my - 10, int(S * 0.63), my + 74),
                            radius=28, fill=(245, 245, 248, 255), outline=line_col, width=16)
        d.line((int(S * 0.38), my + 32, int(S * 0.62), my + 32), fill=line_col, width=10)

    elif expr == "fearful":
        _draw_brow(d, lx, by - 18, 190, 30, -24, curve=22)
        _draw_brow(d, rx_pos, by - 18, 190, 30, 24, curve=22)
        _draw_eye(d, lx, ey + 6, 96, 128, pupil_scale=0.38)
        _draw_eye(d, rx_pos, ey + 6, 96, 128, pupil_scale=0.38)
        # Wavy trembling open mouth
        d.rounded_rectangle((int(S * 0.39), my, int(S * 0.61), my + 92),
                            radius=38, fill=(95, 28, 34, 255), outline=line_col, width=16)
        d.rectangle((int(S * 0.42), my + 8, int(S * 0.58), my + 28), fill=(248, 248, 250, 255))

    elif expr == "confused":
        _draw_brow(d, lx, by - 36, 185, 32, -14, curve=24)
        _draw_brow(d, rx_pos, by + 20, 185, 32, -8, curve=-6)
        _draw_eye(d, lx, ey, 90, 114, look_dx=14, look_dy=-10)
        _draw_eye(d, rx_pos, ey + 10, 76, 86, look_dx=14, look_dy=-10, lid_top=0.22)
        # Asymmetrical crooked mouth
        d.line((int(S * 0.40), my + 34, int(S * 0.50), my + 12, int(S * 0.60), my + 30),
               fill=line_col, width=18, joint="curve")

    elif expr == "suspicious":
        _draw_brow(d, lx, by + 24, 200, 34, 12, curve=-4)
        _draw_brow(d, rx_pos, by - 10, 200, 34, -8, curve=14)
        _draw_eye(d, lx, ey + 6, 84, 92, look_dx=22, lid_top=0.38, lid_bot=0.22)
        _draw_eye(d, rx_pos, ey + 6, 84, 92, look_dx=22, lid_top=0.38, lid_bot=0.22)
        d.line((int(S * 0.40), my + 24, int(S * 0.58), my + 14), fill=line_col, width=18)

    out = img.resize((1024, 1024), Image.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out.save(out_path)
    return out_path


def generate_all(out_dir):
    return {e: generate_face(e, os.path.join(out_dir, f"{e}.png")) for e in FACES}


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(root, "assets", "stylized", "faces")
    res = generate_all(out)
    print(f"Generated {len(res)} expressions in {out}")
