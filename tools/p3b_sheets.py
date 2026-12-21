"""Phase 3B: assemble character approval sheets and frame contact sheets from rendered PNGs (Pillow only).

    python tools/p3b_sheets.py characters [--dir renders/phase_3b/characters]
    python tools/p3b_sheets.py frames <frames_dir> <out.png> [--every 6] [--cols 8] [--label text]
"""
import argparse
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _font(px):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"):
        if os.path.isfile(f):
            return ImageFont.truetype(f, px)
    return ImageFont.load_default()


def characters(d):
    views = ("front", "q34", "side", "rear", "pose")
    out = []
    for cid in ("elio", "iris"):
        rows = [o for o in ("casual", "date", "fantasy") if os.path.isfile(os.path.join(d, "%s_%s_front.png" % (cid, o)))]
        if not rows:
            continue
        tw, th = 300, 400
        faces = sorted(glob.glob(os.path.join(d, "%s_face_*.png" % cid)))
        fw = 150
        W = tw * len(views)
        H = 70 + th * len(rows) + (fw + 30 if faces else 0) * ((len(faces) + 9) // 10)
        sheet = Image.new("RGB", (W, H), (236, 233, 226))
        dr = ImageDraw.Draw(sheet)
        rec = __import__("json").load(open(os.path.join(ROOT, "assets", "style02", "cast", cid + ".json"), encoding="utf-8"))
        dr.text((16, 14), "%s, %s, %s (adult). DESIGN DRAFT, iteration 2, for owner approval: not approved" % (
            rec.get("name", cid), rec.get("age"), rec.get("role")), fill=(30, 30, 30), font=_font(26))
        dr.text((16, 44), "views: front, three-quarter, side, back, and a pose with bent elbows and knees",
                fill=(80, 80, 80), font=_font(16))
        for r, o in enumerate(rows):
            for c, v in enumerate(views):
                p = os.path.join(d, "%s_%s_%s.png" % (cid, o, v))
                if os.path.isfile(p):
                    im = Image.open(p).convert("RGB")
                    im = im.resize((tw, int(im.height * tw / im.width)))
                    sheet.paste(im.crop((0, 0, tw, th)), (c * tw, 70 + r * th))
            dr.text((8, 70 + r * th + 6), o, fill=(20, 20, 20), font=_font(22))
        y = 70 + th * len(rows)
        for i, f in enumerate(faces):
            im = Image.open(f).convert("RGB").resize((fw, fw))
            x, yy = (i % 10) * fw, y + (i // 10) * (fw + 30)
            sheet.paste(im, (x, yy))
            dr.text((x + 4, yy + fw + 4), os.path.basename(f)[len(cid) + 6:-4], fill=(30, 30, 30), font=_font(15))
        path = os.path.join(d, "%s_approval_sheet.png" % cid)
        sheet.save(path)
        out.append(path)
    return out


def frames(src, dst, every=6, cols=8, label=""):
    files = sorted(glob.glob(os.path.join(src, "*.png")))[::every]
    if not files:
        sys.exit("no frames in %s" % src)
    first = Image.open(files[0])
    w = 220
    h = int(first.height * w / first.width)
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, 40 + (h + 22) * rows), (20, 20, 24))
    dr = ImageDraw.Draw(sheet)
    dr.text((10, 10), label, fill=(240, 240, 240), font=_font(18))
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB").resize((w, h))
        x, y = (i % cols) * w, 40 + (i // cols) * (h + 22)
        sheet.paste(im, (x, y))
        dr.text((x + 4, y + h + 2), os.path.basename(f)[:-4], fill=(200, 200, 200), font=_font(14))
    sheet.save(dst)
    return dst


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("characters", "frames"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--dir", default=os.path.join(ROOT, "renders", "phase_3b", "characters"))
    ap.add_argument("--every", type=int, default=6)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--label", default="")
    a = ap.parse_args()
    if a.what == "characters":
        print("\n".join(characters(a.dir)))
    else:
        print(frames(a.args[0], a.args[1], a.every, a.cols, a.label))
