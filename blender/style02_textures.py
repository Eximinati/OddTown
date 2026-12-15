"""Oddtown Studio — Style 02 Hybrid Clothing Texture Generator (v2 Garment Creases).

100% original procedural Pillow outfit atlas (2048 -> 1024 Lanczos).
Includes directional diagonal garment tension folds, seam drop-shadows,
inner white crew-neck tee, knit ribbing, indigo denim thigh wash, and sneaker canvas.
"""
import os
import random
from PIL import Image, ImageDraw, ImageFilter


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _shade(rgb, f):
    return tuple(max(0, min(255, int(c * f))) for c in rgb)


def _paint_garment_folds(base_img, rect, base_rgb, mode="torso"):
    """Paint smooth directional garment folds (never rectangular horizontal bands)."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    shadow = (*_shade(base_rgb, 0.78), 65)
    highlight = (*_shade(base_rgb, 1.14), 48)

    # Edge ambient occlusion darkening around torso/limb silhouette
    od.rectangle((0, 0, w, h), outline=(*_shade(base_rgb, 0.78), 70), width=28)

    if mode == "torso":
        # Two smooth diagonal tension creases pulling gently from armpits toward center waist
        for k in range(2):
            y_start = int(h * (0.24 + k * 0.20))
            od.line([(0, y_start), (int(w * 0.36), y_start + 55), (int(w * 0.47), y_start + 74)],
                    fill=shadow, width=22)
            od.line([(w, y_start + 8), (int(w * 0.64), y_start + 58), (int(w * 0.53), y_start + 74)],
                    fill=shadow, width=22)
        for kx in (0.26, 0.42, 0.58, 0.74):
            cx = int(w * kx)
            od.line([(cx - 18, int(h * 0.88)), (cx, int(h * 0.78)), (cx + 18, int(h * 0.88))], fill=shadow, width=16)
    elif mode == "sleeve":
        # Smooth vertical cylinder highlight + 2 gentle curved inner-elbow creases (zero stripes)
        od.line([(int(w * 0.48), int(h * 0.08)), (int(w * 0.52), int(h * 0.86))], fill=highlight, width=56)
        od.line([(int(w * 0.16), int(h * 0.44)), (int(w * 0.52), int(h * 0.40)), (int(w * 0.84), int(h * 0.46))], fill=shadow, width=18)
        od.line([(int(w * 0.22), int(h * 0.62)), (int(w * 0.50), int(h * 0.58)), (int(w * 0.78), int(h * 0.64))], fill=shadow, width=14)
    elif mode == "denim":
        # Cylindrical thigh highlight wash down leg center + gentle knee fold
        od.rounded_rectangle((int(w * 0.24), int(h * 0.14), int(w * 0.76), int(h * 0.82)),
                             radius=90, fill=(*_shade(base_rgb, 1.18), 55))
        od.line([(int(w * 0.22), int(h * 0.48)), (int(w * 0.50), int(h * 0.44)), (int(w * 0.78), int(h * 0.48))], fill=shadow, width=16)

    ov = ov.filter(ImageFilter.GaussianBlur(radius=28))
    base_img.alpha_composite(ov, (x0, y0))


def _draw_ribbing(draw, rect, base_rgb):
    x0, y0, x1, y1 = rect
    draw.rectangle(rect, fill=(*_shade(base_rgb, 0.88), 255))
    step = max(8, (x1 - x0) // 32)
    for x in range(x0, x1, step):
        draw.line([(x, y0), (x, y1)], fill=(*_shade(base_rgb, 0.74), 255), width=3)


def _draw_woven_noise(img, rect, base_rgb, strength=5, seed=7):
    rng = random.Random(seed)
    x0, y0, x1, y1 = rect
    px = img.load()
    for y in range(y0, y1, 2):
        for x in range(x0, x1, 2):
            d = rng.randint(-strength, strength) + (2 if (x // 2 + y // 2) % 2 == 0 else -1)
            col = (
                max(0, min(255, base_rgb[0] + d)),
                max(0, min(255, base_rgb[1] + d)),
                max(0, min(255, base_rgb[2] + d)),
                255,
            )
            px[x, y] = col
            if x + 1 < x1:
                px[x + 1, y] = col
            if y + 1 < y1:
                px[x, y + 1] = col
                if x + 1 < x1:
                    px[x + 1, y + 1] = col


def generate_outfit_atlas(out_path, palette=None):
    pal = palette or {}
    hoodie = _hex(pal.get("hoodie", "#E0A426"))
    denim = _hex(pal.get("pants", "#2F425E"))
    skin = _hex(pal.get("skin", "#C98C66"))
    shoe = _hex(pal.get("shoe", "#262C36"))
    sole = _hex(pal.get("sole", "#F0ECE4"))
    tee = (244, 242, 238)
    stitch = (*_shade(hoodie, 0.56), 255)

    S = 2048
    img = Image.new("RGBA", (S, S), (*hoodie, 255))

    # Quadrant 1: Torso Front (0..1024, 0..1024)
    _draw_woven_noise(img, (0, 0, 1024, 912), hoodie, strength=4, seed=1)
    _paint_garment_folds(img, (0, 0, 1024, 912), hoodie, mode="torso")
    d = ImageDraw.Draw(img)

    # White crew-neck undershirt peeking cleanly under hoodie lapel
    d.polygon([(340, 0), (684, 0), (594, 210), (512, 268), (430, 210)], fill=(*tee, 255))
    d.arc((372, -52, 652, 168), start=15, end=165, fill=(210, 206, 200, 255), width=12)
    # Soft lapel shadow under hoodie edges + zipper
    d.line([(336, 0), (512, 276), (512, 912)], fill=(*_shade(hoodie, 0.48), 255), width=12)
    d.line([(688, 0), (512, 276)], fill=(*_shade(hoodie, 0.48), 255), width=12)
    for zy in range(286, 906, 16):
        d.rectangle((505, zy, 519, zy + 8), fill=(198, 204, 214, 255))
    # Pocket topstitching + slight pocket shadow
    for pts in (
        [(188, 910), (188, 742), (314, 594), (492, 594), (492, 910)],
        [(836, 910), (836, 742), (710, 594), (532, 594), (532, 910)],
    ):
        d.line(pts, fill=stitch, width=8, joint="curve")
    # Curved drawstring shadows + drawstrings
    for curve in ([(412, 160), (428, 305), (414, 430)], [(612, 160), (596, 305), (610, 430)]):
        d.line(curve, fill=(*_shade(hoodie, 0.42), 255), width=12, joint="curve")
        d.ellipse((curve[-1][0] - 9, curve[-1][1] - 5, curve[-1][0] + 9, curve[-1][1] + 15), fill=(220, 224, 230, 255))
    _draw_ribbing(d, (0, 912, 1024, 1024), hoodie)
    d.line([(0, 910), (1024, 910)], fill=stitch, width=6)

    # Quadrant 2: Torso Back & Sides (1024..2048, 0..1024)
    _draw_woven_noise(img, (1024, 0, 2048, 912), hoodie, strength=4, seed=2)
    _paint_garment_folds(img, (1024, 0, 2048, 912), hoodie, mode="torso")
    d = ImageDraw.Draw(img)
    _draw_ribbing(d, (1024, 912, 2048, 1024), hoodie)
    d.line([(1024, 910), (2048, 910)], fill=stitch, width=6)
    d.line([(1024, 160), (2048, 160)], fill=stitch, width=5)

    # Quadrant 3: Arm Sleeve + Hand (0..1024, 1024..2048)
    _draw_woven_noise(img, (0, 1024, 1024, 1672), hoodie, strength=4, seed=3)
    _paint_garment_folds(img, (0, 1024, 1024, 1672), hoodie, mode="sleeve")
    d = ImageDraw.Draw(img)
    _draw_ribbing(d, (0, 1672, 1024, 1756), hoodie)
    d.line([(0, 1670), (1024, 1670)], fill=stitch, width=6)
    d.rectangle((0, 1756, 1024, 2048), fill=(*skin, 255))
    d.rectangle((0, 1756, 1024, 1776), fill=(*_shade(skin, 0.84), 255))

    # Quadrant 4: Denim + Sneakers (1024..2048, 1024..2048)
    _draw_woven_noise(img, (1024, 1024, 2048, 1815), denim, strength=9, seed=4)
    _paint_garment_folds(img, (1024, 1024, 2048, 1815), denim, mode="denim")
    d = ImageDraw.Draw(img)
    denim_seam = (188, 138, 70, 255)
    d.rectangle((1024, 1024, 2048, 1102), fill=(*_shade(denim, 0.84), 255))
    d.line([(1024, 1104), (2048, 1104)], fill=denim_seam, width=6)
    d.arc((1060, 1104, 1380, 1335), start=0, end=95, fill=denim_seam, width=6)
    d.arc((1692, 1104, 2012, 1335), start=85, end=180, fill=denim_seam, width=6)
    d.rectangle((1024, 1766, 2048, 1818), fill=(*_shade(denim, 1.16), 255))
    d.line([(1024, 1766), (2048, 1766)], fill=(*_shade(denim, 0.68), 255), width=6)
    # Sneaker upper + laces + crisp rubber outsole
    d.rectangle((1024, 1818, 2048, 1978), fill=(*shoe, 255))
    for ly in (1846, 1884, 1922):
        d.line([(1390, ly), (1682, ly)], fill=(*sole, 255), width=12)
    d.rectangle((1024, 1978, 2048, 2048), fill=(*sole, 255))
    d.line([(1024, 1976), (2048, 1976)], fill=(45, 48, 54, 255), width=6)

    out = img.resize((1024, 1024), Image.LANCZOS)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    out.save(out_path)
    return out_path


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(root, "assets", "style02", "outfits", "kai_hoodie.png")
    generate_outfit_atlas(out)
    print("Generated", out)
