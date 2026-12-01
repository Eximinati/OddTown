"""Generate original procedural classroom graphics & top-down Floor Plan diagram (CC0/Original)."""
import math
import os
from PIL import Image, ImageDraw


def make_posters(out_dir):
    os.makedirs(out_dir, exist_ok=True)

    # 1. Solar System / Science Poster (1024x1400)
    im = Image.new("RGB", (1024, 1400), (28, 42, 62))
    d = ImageDraw.Draw(im)
    d.rectangle((24, 24, 1000, 1376), outline=(228, 198, 128), width=10)
    d.text((280, 68), "SCIENCE & ORBITS", fill=(242, 236, 220))
    # Sun + concentric orbits + stylized planets
    cx, cy = 512, 740
    for r in (140, 235, 330, 425):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(105, 138, 175), width=4)
    d.ellipse((cx - 72, cy - 72, cx + 72, cy + 72), fill=(246, 186, 64))
    planets = [
        (140, 0.8, 18, (214, 118, 84)),
        (235, 2.3, 28, (88, 168, 224)),
        (330, 4.1, 34, (228, 162, 92)),
        (425, 5.4, 24, (132, 198, 178)),
    ]
    for rad, ang, pr, col in planets:
        px, py = cx + rad * math.cos(ang), cy + rad * math.sin(ang)
        d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=col)
    im.save(os.path.join(out_dir, "poster_science.png"))

    # 2. Class Rules & Daily Schedule Poster (1024x1280)
    im2 = Image.new("RGB", (1024, 1280), (244, 239, 226))
    d2 = ImageDraw.Draw(im2)
    d2.rectangle((0, 0, 1024, 180), fill=(62, 108, 114))
    d2.rectangle((18, 18, 1006, 1262), outline=(62, 108, 114), width=8)
    for idx, col in enumerate(((224, 152, 62), (76, 148, 156), (206, 92, 84), (108, 158, 102))):
        yy = 250 + idx * 230
        d2.rounded_rectangle((78, yy, 188, yy + 110), radius=18, fill=col)
        d2.rounded_rectangle((225, yy + 14, 920, yy + 44), radius=12, fill=(58, 66, 76))
        d2.rounded_rectangle((225, yy + 68, 760, yy + 94), radius=10, fill=(148, 154, 162))
    im2.save(os.path.join(out_dir, "poster_schedule.png"))

    # 3. Analog Clock Dial (1024x1024)
    clk = Image.new("RGB", (1024, 1024), (248, 246, 240))
    dc = ImageDraw.Draw(clk)
    dc.ellipse((28, 28, 996, 996), outline=(42, 46, 54), width=20)
    for h in range(12):
        a = math.radians(h * 30 - 90)
        r0, r1 = (385 if h % 3 == 0 else 415), 455
        w = 18 if h % 3 == 0 else 9
        dc.line([(512 + r0 * math.cos(a), 512 + r0 * math.sin(a)),
                 (512 + r1 * math.cos(a), 512 + r1 * math.sin(a))], fill=(36, 40, 48), width=w)
    clk.save(os.path.join(out_dir, "clock_dial.png"))


def make_floor_plan(out_path):
    """Draw readable top-down classroom architectural floor plan (22 x 20 studs)."""
    W, H = 1200, 1100
    im = Image.new("RGB", (W, H), (248, 246, 242))
    d = ImageDraw.Draw(im)

    def to_px(x, y):
        # Room x: -11..+11, y: -10..+10 -> image center
        return int(W * 0.5 + x * 44), int(H * 0.52 - y * 44)

    def rect(x, y, sx, sy, fill, outline=(50, 56, 66), label=None, text_col=(30, 34, 40)):
        x0, y0 = to_px(x - sx / 2, y + sy / 2)
        x1, y1 = to_px(x + sx / 2, y - sy / 2)
        d.rectangle((x0, y0, x1, y1), fill=fill, outline=outline, width=3)
        if label:
            d.text((x0 + 8, (y0 + y1) // 2 - 7), label, fill=text_col)

    d.text((40, 22), "ODDTOWN STUDIO — CLASSROOM FLOOR PLAN (22 x 20 STUDS | STYLE 02 SCALE)", fill=(32, 38, 46))
    # Floor boundary
    rect(0, 0, 22.0, 20.0, (242, 232, 214), outline=(42, 48, 56))
    # Teaching Wall (North y=+10)
    rect(0, 9.7, 9.6, 0.4, (36, 74, 58), label="BLACKBOARD + CHALK TRAY + CLOCK", text_col=(245, 245, 245))
    rect(-7.8, 9.7, 3.8, 0.3, (186, 138, 86), label="NOTICEBOARD")
    rect(7.6, 9.7, 3.2, 0.3, (88, 126, 162), label="SCIENCE POSTER", text_col=(245, 245, 245))
    # Teacher Desk Zone
    rect(6.8, 6.4, 3.8, 1.9, (156, 112, 72), label="TEACHER DESK + MUG")
    # Doorway (East x=+11) & Storage
    rect(10.8, 4.2, 0.5, 3.2, (142, 92, 54), label="DOOR", text_col=(245, 245, 245))
    rect(10.1, -2.5, 1.4, 4.2, (168, 128, 84), label="SHELF")
    rect(10.1, -7.2, 1.4, 3.6, (168, 128, 84), label="CABINET")
    # Windows & Exterior (West x=-11)
    for wy in (3.5, -1.5, -6.5):
        rect(-11.0, wy, 0.5, 3.8, (168, 214, 242), label="WIN")
    # 9 Student Desks (3 columns x 3 rows) with walking aisles
    for rx, ry in [(cx, cy) for cy in (2.2, -1.8, -5.8) for cx in (-5.8, 0.0, 5.8)]:
        rect(rx, ry, 2.5, 1.6, (206, 158, 102), label="DESK")
        rect(rx, ry - 1.25, 1.3, 0.9, (92, 132, 166), label="CH", text_col=(245, 245, 245))
    # Rear Wall Cubbies & Art
    rect(-4.5, -9.4, 8.0, 0.9, (168, 128, 84), label="WALL HOOKS & BACKPACKS")
    rect(4.0, -9.4, 6.2, 0.4, (224, 186, 120), label="STUDENT ART BOARD")
    # Clear front-teaching performance corridor
    rect(-1.8, 5.8, 5.2, 2.8, (226, 242, 232), outline=(88, 148, 112), label="PERFORMANCE ZONE (OPEN)")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    im.save(out_path)
    return out_path


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    make_posters(os.path.join(root, "assets", "style02", "posters"))
    fp = make_floor_plan(os.path.join(root, "renders", "phase_1", "classroom_v2", "floor_plan.png"))
    print("Generated posters & floor plan ->", fp)
