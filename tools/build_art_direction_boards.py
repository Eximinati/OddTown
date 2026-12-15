"""Build the 1.1B reference boards with the existing Pillow dependency."""

from PIL import Image, ImageDraw, ImageFont, ImageOps

from validate_art_direction import ROOT, TOKENS, read_json

OUT = ROOT / "renders/phase_1_1b"
EXISTING = ROOT / "renders"
INK = "#242D2C"
MUTED = "#51645D"
PAPER = "#F3F0E6"
LINE = "#C8CCBD"
TEAL = "#436C70"
GOLD = "#D3A53F"


def font(size, bold=False):
    filename = "Montserrat-800.ttf" if bold else "Fredoka-var.ttf"
    return ImageFont.truetype(str(ROOT / "assets/fonts" / filename), size)


def label(draw, point, value, size=24, fill=INK, bold=False):
    draw.text(point, value, font=font(size, bold), fill=fill, spacing=5)


def board(title, note, height):
    canvas = Image.new("RGB", (1440, height), PAPER)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, 1440, 10), fill=TEAL)
    label(draw, (50, 30), "ODDTOWN STUDIO   /   ART DIRECTION 1.1B", 19, TEAL, True)
    label(draw, (48, 62), title, 46, INK, True)
    label(draw, (51, 126), note, 22, MUTED)
    draw.line((50, 169, 1390, 169), fill=LINE, width=2)
    return canvas, draw


def save(canvas, name):
    canvas.save(OUT / f"{name}.png", optimize=True)


def photo(canvas, relative, xy, size, crop=None, contain=False):
    with Image.open(EXISTING / relative) as source:
        source = source.convert("RGB")
        if crop:
            source = source.crop(crop)
        if contain:
            panel = Image.new("RGB", size, "#DCE0D7")
            preview = ImageOps.contain(source, size)
            panel.paste(preview, ((size[0] - preview.width) // 2, (size[1] - preview.height) // 2))
        else:
            panel = ImageOps.fit(source, size)
        canvas.paste(panel, xy)


def framed(draw, xy, w, h):
    x, y = xy
    draw.rounded_rectangle((x, y, x + w, y + h), radius=14, fill="#E8E9DC")


def figure(draw, x, y, kind, tone, scale=1, ink_only=False):
    """Draw flat silhouette concepts, in positive Y down."""
    base = INK if ink_only else tone
    dark = INK
    pale = base if ink_only else "#E6B282"
    light = base if ink_only else "#EFDAAC"

    def box(coords, fill=base, radius=0):
        x1, y1, x2, y2 = coords
        bounds = (x + x1 * scale, y + y1 * scale, x + x2 * scale, y + y2 * scale)
        if radius:
            draw.rounded_rectangle(bounds, radius=int(radius * scale), fill=fill)
        else:
            draw.rectangle(bounds, fill=fill)

    def poly(points, fill=base):
        draw.polygon([(x + a * scale, y + b * scale) for a, b in points], fill=fill)

    if kind == "blocky":
        box((32, 0, 93, 48))
        box((10, 53, 122, 91))
        box((28, 86, 108, 132))
        box((28, 128, 63, 177))
        box((72, 128, 108, 177))
        return
    if kind == "style02":
        box((44, 17, 86, 62), pale, 10)
        poly([(38, 39), (40, 14), (56, 4), (79, 5), (91, 20), (83, 38),
              (73, 22), (61, 30), (57, 24), (48, 40)], dark)
        box((29, 63, 101, 122), base, 5)
        box((5, 66, 24, 120), base, 3)
        box((106, 67, 127, 123), base, 3)
        box((32, 124, 63, 177), dark, 2)
        box((68, 124, 99, 177), dark, 2)
        if not ink_only:
            box((56, 39, 58, 46), dark, 1)
            box((70, 39, 72, 46), dark, 1)
            poly([(59, 52), (65, 55), (72, 52), (65, 57)], dark)
        return
    if kind == "fantasy":
        poly([(43, 2), (58, 17), (78, 17), (93, 2), (87, 38), (77, 47), (56, 47), (47, 34)])
        poly([(67, 53), (23, 61), (4, 146), (45, 162), (52, 175),
              (65, 134), (81, 175), (98, 161), (130, 150), (108, 63)])
        poly([(68, 57), (50, 73), (67, 120), (83, 74)], light)
        return
    if kind == "robot":
        box((36, 12, 100, 49), dark, 6)
        box((45, 23, 90, 38), "#B9DFD0", 5)
        box((61, 2, 67, 12), dark)
        poly([(24, 65), (109, 65), (95, 125), (38, 125)])
        for left in (7, 106):
            box((left, 71, left + 17, 126), dark, 5)
        for left in (40, 76):
            box((left, 129, left + 19, 167))
            box((left - 6, 166, left + 24, 177), dark)
        return
    if kind == "voxel":
        poly([(35, 4), (89, 4), (89, 16), (103, 16), (103, 56), (91, 56), (91, 67),
              (105, 67), (105, 82), (119, 82), (119, 123), (94, 123), (94, 174),
              (73, 174), (73, 139), (60, 139), (60, 174), (36, 174), (36, 124),
              (14, 124), (14, 84), (26, 84), (26, 68), (39, 68), (39, 55), (28, 55), (28, 18), (35, 18)])
        box((42, 24, 53, 35), light)
        box((67, 24, 78, 35), light)
        box((36, 57, 85, 65), dark)
        return
    if kind == "faceless":
        box((49, 3, 94, 56), dark, 21)
        box((55, 11, 89, 52), pale, 16)
        poly([(43, 57), (96, 57), (119, 85), (97, 94), (92, 144),
              (76, 143), (74, 175), (61, 175), (56, 148), (40, 146), (39, 105), (17, 111), (16, 88)])
        poly([(42, 53), (94, 52), (103, 65), (72, 76), (44, 65)], light)
        return
    # A uniform massing control with compressed gaps.
    box((36, 9, 100, 72), dark, 2)
    box((36, 71, 100, 125), dark, 2)
    box((5, 72, 36, 126), dark, 2)
    box((100, 72, 131, 126), dark, 2)
    box((36, 123, 99, 177), dark, 2)


def studio():
    canvas, draw = board("Story first, at a glance", "Existing Oddtown renders with proposed visual principles and external study cues.", 790)
    entries = [
        ("Silhouette carries identity", "Large torso, soft head, swept fringe.\nCheck recognition in neutral and pose.",
         "phase_1_1/sheet_C_final_candidates.png", (882, 96, 1302, 726)),
        ("Set layout supports action", "Aisles and the teaching wall make\nthe action geography legible.",
         "phase_1/classroom_v2/01_entrance_establishing.png", None),
        ("Light points to story", "Quiet room values let the board reveal\nbecome the brightest story element.",
         "phase_1/classroom_v2/08_mystery_hero.png", None),
    ]
    for i, (title, note, source, crop) in enumerate(entries):
        x = 50 + i * 450
        photo(canvas, source, (x, 202), (420, 360), crop, contain=i == 0)
        label(draw, (x, 581), title, 25, INK, True)
        label(draw, (x, 622), note, 23, MUTED)
    draw.line((50, 700, 1390, 700), fill=LINE, width=2)
    label(draw, (50, 721), "EXTERNAL STUDIES   Jaeger · consistent landmarks     Casita · construction and use     Up · sequence color keys", 21, TEAL)
    save(canvas, "00_studio")


def styles():
    canvas, draw = board("Six silhouette languages", "Concept diagrams · original shapes to communicate direction for future design reviews.", 910)
    entries = [
        ("01  Blocky", "blocky", "#71877D", "Planar blocks and purposeful breaks.\nFirm pose rhythm; graphic joints."),
        ("02  Roblox-like", "style02", GOLD, "Soft head, broad avatar shoulders.\nGraphic acting; matte contemporary set."),
        ("03  Fantasy", "fantasy", "#6C7199", "Species silhouette and crafted layers.\nArcs and cloth follow-through."),
        ("04  Robotic", "robot", "#597786", "Panel gaps and engineered range.\nSignal face; deliberate timing."),
        ("05  Voxel", "voxel", "#697C53", "Grid-stepped massing and pixels.\nSnapped poses and local effects."),
        ("06  Faceless", "faceless", "#63567A", "Blank contour with strong costume.\nAct with head line, shoulders and hands."),
    ]
    for index, (title, kind, hue, note) in enumerate(entries):
        x, y = 50 + index % 3 * 450, 195 + index // 3 * 340
        framed(draw, (x, y), 420, 310)
        figure(draw, x + 139, y + 22, kind, hue)
        label(draw, (x + 16, y + 208), title, 26, INK, True)
        label(draw, (x + 16, y + 253), note, 22, MUTED)
    save(canvas, "01_styles")


def style02():
    canvas, draw = board("Style 02 · graphic avatar acting", "Existing Subphase 1.1 Blender study with proposed character, wardrobe and scene cues.", 888)
    pose = "phase_1_1/sheet_C_final_candidates.png"
    photo(canvas, pose, (50, 197), (267, 416), (882, 96, 1302, 726))
    photo(canvas, pose, (332, 197), (267, 416), (882, 775, 1302, 1404))
    photo(canvas, pose, (634, 197), (363, 359), (447, 190, 868, 631))
    photo(canvas, pose, (1027, 197), (363, 359), (447, 873, 868, 1310))
    label(draw, (50, 626), "C1  H1 + F1", 25, INK, True)
    label(draw, (332, 626), "C2  H2 + F2", 25, INK, True)
    label(draw, (634, 575), "C1 · graphic minimalism", 23, INK, True)
    label(draw, (1027, 575), "C2 · expressive cartoon", 23, INK, True)
    label(draw, (634, 616), "Evaluate both at phone scale and ¾.\nProtect brow space under the fringe.", 25, MUTED)
    draw.line((50, 702, 1390, 702), fill=LINE, width=2)
    for i, (title, detail) in enumerate([
        ("Hair", "Swept cap with uneven clumps.\nReview temple and nape in 1.3."),
        ("Wardrobe", "Mustard hoodie over dark denim.\nUse seams and hardware selectively."),
        ("Staging", "Plant feet, separate hands and face.\nUse motivated light with soft fill."),
    ]):
        x = 50 + i * 450
        label(draw, (x, 726), title, 25, INK, True)
        label(draw, (x, 774), detail, 24, MUTED)
    save(canvas, "02_style_02")


def shape(config):
    canvas, draw = board("Proportion and shape hierarchy", "Schematics at rest · compare silhouette rhythm, measured anchors and negative space.", 710)
    xs, top = (179, 660, 1100), 233
    for x, kind, fill, ink_only in zip(xs, ("style02", "style02", "equal"),
                                       (GOLD, GOLD, INK), (False, True, True)):
        figure(draw, x - 96, top, kind, fill, 1.45, ink_only)
    style = config["styles"]["style_02_roblox_like"]
    rig = style["rig"]
    for y, caption in [(top + 85, f"Head seat ≈ z {rig['head_seat_z']:g}"),
                       (top + 179, f"Hip z {rig['leg'][2]:g}"), (top + 258, f"Sole z {rig['sole_z']:g}")]:
        draw.line((260, y, 450, y), fill=TEAL, width=2)
        label(draw, (270, y + 4), caption, 20, TEAL)
    head_height = style["candidates"]["C1"]["bounds"][2]
    dimensions = f"H1 height {head_height:.2f} studs; torso height {rig['torso'][2]:.1f}.\nArtwork is schematic."
    for x, title, note in [(51, "Measured landmarks", dimensions),
                           (517, "Acceptable relationship", "Swept fringe creates a direction.\nAir gaps articulate the pose."),
                           (980, "Unacceptable relationship", "Equal box radius and fused gaps.\nNo secondary silhouette.")]:
        label(draw, (x, 538), title, 25, INK, True)
        label(draw, (x, 586), note, 24, MUTED)
    save(canvas, "03_shape")


def palettes(config):
    canvas, draw = board("Palette families and rendered color", "Display sRGB chips at left · matched Blender 5.3 AgX illumination at right.", 660)
    names = ("Primary", "Support", "Accent", "Neutral", "BG", "FG", "Cast", "Object", "Magic",
             "Warn", "Danger", "Light")
    label(draw, (200, 192), "DISPLAY PALETTE", 19, TEAL, True)
    label(draw, (845, 192), "CYCLES CPU PALETTE", 19, TEAL, True)
    with Image.open(OUT / "palette_render.png") as render:
        for row, (family, roles) in enumerate(config["palettes"].items()):
            y = 246 + row * 41
            label(draw, (50, y + 3), family.replace("_", " ").title(), 20, INK)
            for col, color in enumerate(roles.values()):
                x = 213 + 46 * col
                xr = 836 + 46 * col
                draw.rectangle((x, y, x + 38, y + 34), fill=color)
                cx, cy = round(480 + (col - 5.5) * .93 * 80), round(360 - (4 - row) * .89 * 80)
                canvas.paste(render.crop((cx - 19, cy - 17, cx + 20, cy + 18)), (xr, y))
                if row == 0:
                    label(draw, (x - 1, 222), names[col], 13, MUTED)
                    label(draw, (xr - 1, 222), names[col], 13, MUTED)
    save(canvas, "04_palettes")


def materials():
    canvas, draw = board("Matched material response", "Blender 5.3 Cycles CPU · same camera, geometry, exposure and renderer settings.", 730)
    positions = (50, 735)
    for x, title, file in zip(positions, ("Neutral key + fill", "Warm key + cool fill"),
                              ("swatches_neutral.png", "swatches_window.png")):
        label(draw, (x, 192), title, 27, INK, True)
        photo(canvas, f"phase_1_1b/{file}", (x, 236), (650, 339))
    order = ("Skin", "Hair", "Cotton", "Denim", "Wood", "Chalkboard", "Metal", "Glass", "Concrete", "Magic")
    for x in positions:
        for index, name in enumerate(order):
            col, row = index % 5, index // 5
            label(draw, (x + 44 + col * 117, 236 + (128 if row == 0 else 282)), name, 17, INK, True)
    label(draw, (50, 612), "Review: metal and glass respond strongly to the softbox. Warm light shifts skin and cloth.", 24, INK)
    label(draw, (50, 652), "Spheres test response. Hair form, brushed tangent, wood grain and glass thickness need real-asset tests.", 23, MUTED)
    save(canvas, "05_materials")


def environment():
    canvas, draw = board("Detail follows camera and use", "Existing classroom renders with a concept inset for the future hero prop tier.", 827)
    entries = [
        ("Background", "Quiet exterior bands.\nKeep window, landscape and\nmidground silhouettes distinct.", "01_entrance_establishing.png"),
        ("Interactive", "Seat and desk affordances.\nVisible knees, hand contact\nand clear walking paths.", "03_reverse_student_desks.png"),
        ("Close-up", "Book edges and joinery.\nTighter surface control where\nexisting slabs dominate.", "06_student_desk_detail.png"),
        ("Hero prop", "Readable chalk affordance.\nOne worn edge plus repeatable\nrest, grip and mark states.", None),
    ]
    for i, (title, note, source) in enumerate(entries):
        x = 50 + i * 340
        if source:
            photo(canvas, f"phase_1/classroom_v2/{source}", (x, 211), (320, 244))
        else:
            framed(draw, (x, 211), 320, 244)
            draw.rounded_rectangle((x + 42, 318, x + 279, 360), radius=11, fill=TEAL)
            draw.polygon([(x + 78, 283), (x + 239, 303), (x + 232, 332), (x + 72, 313)], fill="#FBF0CA")
            draw.line((x + 214, 299, x + 207, 327), fill=GOLD, width=3)
            label(draw, (x + 27, 402), "Concept · chalk and tray", 22, MUTED)
        label(draw, (x, 478), title, 25, INK, True)
        label(draw, (x, 525), note, 23, MUTED)
    draw.line((50, 649, 1390, 649), fill=LINE, width=2)
    label(draw, (50, 669), "Set brief", 23, TEAL, True)
    label(draw, (50, 706), "Keep a clear entrance-to-board route. Concentrate signs of use near occupied desks, storage and the teaching wall.", 24, INK)
    label(draw, (50, 754), "Repeated construction needs contact, material contrast and variation at the shot’s actual distance.", 23, MUTED)
    save(canvas, "06_environment")


def camera(config):
    canvas, draw = board("Stage the geography, then the reveal", "Concept diagrams and existing classroom frames. Inner frames show proposed caption-safe limits.", 926)
    photo(canvas, "phase_1/classroom_v2/01_entrance_establishing.png", (50, 204), (420, 265))
    photo(canvas, "phase_1/integrated/hero_2_pizza_reveal.png", (510, 204), (420, 265), contain=True)
    photo(canvas, "phase_1/classroom_v2/06_student_desk_detail.png", (970, 204), (420, 265))
    for x, title, note in [(50, "Wide · geography", "Where is the action going?"),
                           (510, "Reveal · current framing", "Reframe the clipped face and blocked prop."),
                           (970, "Insert · information", "One clear clue dominates the frame.")]:
        label(draw, (x, 486), title, 23, INK, True)
        label(draw, (x, 520), note, 22, MUTED)
    framed(draw, (50, 586), 580, 284)
    draw.line((110, 668, 562, 668), fill=TEAL, width=4)
    for x in (207, 460):
        draw.ellipse((x - 17, 648, x + 17, 683), fill=TEAL)
        draw.polygon([(x - 21, 748), (x + 21, 748), (x, 708)], fill=GOLD)
    draw.line((190, 777, 476, 777), fill=GOLD, width=2)
    label(draw, (93, 604), "Eyeline and 180° axis", 23, INK, True)
    label(draw, (93, 808), "Matching coverage stays on the gold side.", 22, MUTED)
    for x, w, h, title in [(675, 147, 260, "Portrait"), (888, 462, 260, "Landscape")]:
        y = 586
        left, top, right, bottom = config["studio"]["caption"][f"{title.lower()}_insets"]
        draw.rectangle((x, y, x + w, y + h), fill="#CFD8C9", outline=TEAL, width=2)
        draw.rectangle((x + w * left, y + h * top,
                        x + w * (1 - right), y + h * (1 - bottom)), outline=TEAL, width=2)
        draw.ellipse((x + w * .29, y + h * .25, x + w * .55, y + h * .48), fill=TEAL)
        draw.rounded_rectangle((x + w * .18, y + h * .67,
                                x + w * (1 - right - .06), y + h * .75), radius=4, fill=GOLD)
        label(draw, (x, y + h + 11), title, 22, MUTED)
    save(canvas, "07_camera")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    config = read_json(TOKENS)
    studio()
    styles()
    style02()
    shape(config)
    palettes(config)
    materials()
    environment()
    camera(config)


if __name__ == "__main__":
    main()
