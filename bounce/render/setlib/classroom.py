"""Oddtown Studio — Overhauled Reusable Stylized Classroom Set (Phase 0.5).

Provides rich architecture, furniture, lived-in study props, matte stylized materials,
cutaway walls/ceiling, and occluder registration for unobstructed camera blocking.
100% original procedural Blender Python geometry (zero external uncleared assets).
"""
import math
import bpy
import sets
import lighting_presets


def _lin(c):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c[:3])


def _smat(name, color, roughness=0.78, specular=0.25, metallic=0.0, emit=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    r, g, b = _lin(color)
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if emit > 0:
        bsdf.inputs["Emission Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit
    return mat


def _build_student_desk(mats, x, y, yaw_deg=0.0, add_props=True):
    """Tubular-steel + oak student desk and contoured chair."""
    b = sets.Batch(f"StudentDesk_{int(x)}_{int(y)}")
    yaw = math.radians(yaw_deg)

    # Desk top & under-shelf
    b.box((x, y, 2.38), (2.5, 1.65, 0.12), mats["oak"], yaw=yaw_deg)
    b.box((x, y, 2.02), (2.2, 1.35, 0.08), mats["steel"], yaw=yaw_deg)
    # 4 tubular legs
    for lx in (-1.05, 1.05):
        for ly in (-0.65, 0.65):
            rx = x + lx * math.cos(yaw) - ly * math.sin(yaw)
            ry = y + lx * math.sin(yaw) + ly * math.cos(yaw)
            b.box((rx, ry, 1.18), (0.10, 0.10, 2.36), mats["steel"], yaw=yaw_deg)

    # Chair positioned behind desk (-y local)
    cy_off = -1.35
    cx = x - cy_off * math.sin(yaw)
    cy = y + cy_off * math.cos(yaw)
    b.box((cx, cy, 1.38), (1.35, 1.25, 0.12), mats["chair_blue"], yaw=yaw_deg)
    bx_off = -0.58
    bcx = cx - bx_off * math.sin(yaw)
    bcy = cy + bx_off * math.cos(yaw)
    b.box((bcx, bcy, 2.28), (1.30, 0.12, 1.10), mats["chair_blue"], yaw=yaw_deg)
    for lx in (-0.55, 0.55):
        for ly in (-0.50, 0.50):
            rx = cx + lx * math.cos(yaw) - ly * math.sin(yaw)
            ry = cy + lx * math.sin(yaw) + ly * math.cos(yaw)
            b.box((rx, ry, 0.68), (0.08, 0.08, 1.36), mats["steel"], yaw=yaw_deg)

    if add_props:
        b.box((x - 0.35, y + 0.08, 2.47), (0.85, 0.65, 0.05), mats["paper"], yaw=yaw_deg + 7.0)
        b.box((x + 0.55, y - 0.10, 2.49), (0.65, 0.85, 0.10), mats["book_red"], yaw=yaw_deg - 5.0)
    return b.build()


def _build_bookshelf(mats, x, y, yaw_deg=0.0):
    b = sets.Batch("Bookshelf")
    b.box((x, y, 3.2), (1.2, 4.6, 6.4), mats["walnut"], yaw=yaw_deg)
    for sz in (1.2, 2.7, 4.2, 5.7):
        b.box((x - 0.15, y, sz), (1.28, 4.4, 0.14), mats["walnut"], yaw=yaw_deg)

    book_mats = [mats["book_red"], mats["book_blue"], mats["book_amber"], mats["sage"]]
    for b_idx, b_mat in enumerate(book_mats):
        for row_z in (1.72, 3.22, 4.72):
            for k in range(3):
                by = y - 1.6 + ((b_idx * 3 + k) * 0.28)
                if abs(by - y) < 1.9:
                    bh = 0.72 + ((k + b_idx) % 3) * 0.14
                    b.box((x - 0.35, by, row_z + (bh - 0.8) * 0.5), (0.65, 0.22, bh), b_mat, yaw=yaw_deg)
    return b.build()


def build(rng, lk, variant="bright_daytime_classroom"):
    col = bpy.context.scene.collection

    mats = {
        "floor": _smat("CR_Floor", (0.76, 0.68, 0.57), roughness=0.68, specular=0.22),
        "floor_trim": _smat("CR_FloorTrim", (0.65, 0.56, 0.45), roughness=0.72, specular=0.20),
        "wall_upper": _smat("CR_WallUpper", (0.93, 0.91, 0.87), roughness=0.88, specular=0.14),
        "wall_lower": _smat("CR_WallLower", (0.28, 0.45, 0.52), roughness=0.82, specular=0.18),
        "ceiling": _smat("CR_Ceiling", (0.94, 0.93, 0.90), roughness=0.90, specular=0.10),
        "oak": _smat("CR_Oak", (0.68, 0.49, 0.31), roughness=0.62, specular=0.26),
        "walnut": _smat("CR_Walnut", (0.42, 0.29, 0.19), roughness=0.65, specular=0.24),
        "steel": _smat("CR_Steel", (0.20, 0.23, 0.28), roughness=0.40, specular=0.45, metallic=0.65),
        "chair_blue": _smat("CR_ChairBlue", (0.22, 0.38, 0.54), roughness=0.52, specular=0.32),
        "chalkboard": _smat("CR_Chalkboard", (0.11, 0.22, 0.17), roughness=0.86, specular=0.12),
        "cork": _smat("CR_Cork", (0.72, 0.55, 0.38), roughness=0.92, specular=0.10),
        "paper": _smat("CR_Paper", (0.95, 0.94, 0.90), roughness=0.85, specular=0.10),
        "book_red": _smat("CR_BookRed", (0.74, 0.24, 0.22), roughness=0.72, specular=0.20),
        "book_blue": _smat("CR_BookBlue", (0.22, 0.42, 0.68), roughness=0.72, specular=0.20),
        "book_amber": _smat("CR_BookAmber", (0.85, 0.62, 0.24), roughness=0.72, specular=0.20),
        "sage": _smat("CR_Sage", (0.36, 0.54, 0.38), roughness=0.76, specular=0.18),
        "pot": _smat("CR_Terracotta", (0.72, 0.38, 0.25), roughness=0.75, specular=0.22),
        "glass": _smat("CR_Glass", (0.82, 0.92, 0.98), roughness=0.08, specular=0.70, emit=0.35),
        "lamp_glow": _smat("CR_LampGlow", (1.0, 0.96, 0.88), roughness=0.35, emit=1.6),
        "clock_red": _smat("CR_ClockRed", (0.84, 0.22, 0.20), roughness=0.45),
        "sky_ext": _smat("CR_SkyExt", (0.64, 0.82, 0.98), roughness=1.0, emit=1.1),
        "tree_ext": _smat("CR_TreeExt", (0.28, 0.52, 0.30), roughness=0.9),
    }

    # 1. Floor + plank seams
    sets.plane("Floor", -12.5, -12.0, 12.5, 12.0, 0.0, mats["floor"])
    b_seam = sets.Batch("FloorSeams")
    for fx in range(-10, 12, 2):
        b_seam.box((fx, 0, 0.005), (0.04, 23.0, 0.01), mats["floor_trim"])
    b_seam.build(shadows=False)

    # 2. Walls (registered with cutaway so cameras never get blocked)
    def make_wall(name, pos, size_upper, size_lower, pt, normal):
        objs = [
            sets.box(f"{name}_Upper", (pos[0], pos[1], 7.6), size_upper, mats["wall_upper"], bevel=0.02),
            sets.box(f"{name}_Lower", (pos[0], pos[1], 1.75), size_lower, mats["wall_lower"], bevel=0.02),
        ]
        if size_upper[0] > size_upper[1]:
            objs.append(sets.box(f"{name}_Base", (pos[0], pos[1], 0.20), (size_upper[0], size_upper[1] + 0.08, 0.40), mats["oak"], bevel=0.02))
            objs.append(sets.box(f"{name}_Rail", (pos[0], pos[1], 3.55), (size_upper[0], size_upper[1] + 0.08, 0.16), mats["oak"], bevel=0.02))
        else:
            objs.append(sets.box(f"{name}_Base", (pos[0], pos[1], 0.20), (size_upper[0] + 0.08, size_upper[1], 0.40), mats["oak"], bevel=0.02))
            objs.append(sets.box(f"{name}_Rail", (pos[0], pos[1], 3.55), (size_upper[0] + 0.08, size_upper[1], 0.16), mats["oak"], bevel=0.02))
        sets.cutaway(objs, pt, normal)
        return objs

    make_wall("Wall_N", (0, 11.8, 0), (24.4, 0.4, 8.4), (24.4, 0.44, 3.5), (0, 11.5, 5), (0, -1, 0))
    make_wall("Wall_S", (0, -11.5, 0), (24.4, 0.4, 8.4), (24.4, 0.44, 3.5), (0, -11.2, 5), (0, 1, 0))
    make_wall("Wall_E", (12.0, 0.15, 0), (0.4, 23.6, 8.4), (0.44, 23.6, 3.5), (11.7, 0, 5), (-1, 0, 0))
    make_wall("Wall_W", (-12.0, 0.15, 0), (0.4, 23.6, 8.4), (0.44, 23.6, 3.5), (-11.7, 0, 5), (1, 0, 0))

    # 3. Ceiling + architectural beams + suspended fixtures (cutaway)
    c_objs = [sets.plane("Ceiling", -12.2, -11.8, 12.2, 12.0, 11.8, mats["ceiling"])]
    b_ceil = sets.Batch("CeilingDetail")
    for by in (-6.0, 0.0, 6.0):
        b_ceil.box((0, by, 11.55), (24.0, 0.45, 0.50), mats["oak"])
    for cx in (-4.5, 4.5):
        for cy in (-2.5, 4.5):
            b_ceil.box((cx, cy, 11.35), (3.6, 1.0, 0.18), mats["steel"])
            b_ceil.box((cx, cy, 11.25), (3.4, 0.8, 0.06), mats["lamp_glow"])
    c_objs.extend(b_ceil.build(shadows=False))
    sets.cutaway(c_objs, (0, 0, 11.5), (0, 0, -1))

    # 4. Hero North Wall: Framed Blackboard, Chalk Tray, Chalk & Eraser, Clock, Corkboard
    bb_slate = sets.box("Blackboard_Slate", (0.0, 11.45, 5.5), (10.8, 0.12, 4.2), mats["chalkboard"], bevel=0.02)
    b_nw = sets.Batch("NorthWallDetails")
    b_nw.box((0.0, 11.42, 7.68), (11.2, 0.24, 0.24), mats["oak"])
    b_nw.box((0.0, 11.36, 3.32), (11.2, 0.42, 0.24), mats["oak"])
    b_nw.box((-5.48, 11.42, 5.5), (0.24, 0.24, 4.4), mats["oak"])
    b_nw.box((5.48, 11.42, 5.5), (0.24, 0.24, 4.4), mats["oak"])
    b_nw.box((-1.4, 11.26, 3.48), (0.35, 0.08, 0.08), mats["paper"])
    b_nw.box((-0.8, 11.26, 3.48), (0.32, 0.08, 0.08), mats["book_amber"])
    b_nw.box((1.6, 11.26, 3.50), (0.55, 0.22, 0.14), mats["walnut"])
    # Clock
    b_nw.box((0.0, 11.46, 9.45), (1.72, 0.18, 1.72), mats["steel"])
    b_nw.box((0.0, 11.39, 9.45), (1.46, 0.08, 1.46), mats["paper"])
    b_nw.box((0.0, 11.33, 9.65), (0.07, 0.05, 0.46), mats["steel"])
    b_nw.box((-0.22, 11.33, 9.45), (0.48, 0.05, 0.06), mats["clock_red"])
    # Corkboard + flyers
    b_nw.box((-8.5, 11.46, 5.8), (4.2, 0.10, 3.0), mats["cork"])
    b_nw.box((-8.5, 11.42, 7.35), (4.4, 0.18, 0.16), mats["oak"])
    b_nw.box((-8.5, 11.42, 4.25), (4.4, 0.18, 0.16), mats["oak"])
    b_nw.box((-10.6, 11.42, 5.8), (0.16, 0.18, 3.2), mats["oak"])
    b_nw.box((-6.4, 11.42, 5.8), (0.16, 0.18, 3.2), mats["oak"])
    b_nw.box((-9.4, 11.39, 6.2), (1.0, 0.04, 1.25), mats["paper"])
    b_nw.box((-7.9, 11.39, 5.9), (1.1, 0.04, 1.15), mats["book_amber"])
    b_nw.box((-8.6, 11.39, 4.9), (1.4, 0.04, 0.80), mats["book_blue"])
    nw_objs = b_nw.build()
    sets.cutaway([bb_slate] + nw_objs, (0, 11.3, 5), (0, -1, 0))

    # 5. West Wall Windows (-X) with recessed mullions + exterior sky/foliage depth
    b_win = sets.Batch("WestWindows")
    for wy in (-5.0, 2.2):
        b_win.box((-11.82, wy, 6.4), (0.08, 4.6, 3.8), mats["glass"])
        b_win.box((-11.72, wy, 8.35), (0.28, 4.8, 0.18), mats["oak"])
        b_win.box((-11.70, wy, 4.45), (0.34, 4.9, 0.22), mats["oak"])
        b_win.box((-11.72, wy - 2.35, 6.4), (0.28, 0.18, 4.0), mats["oak"])
        b_win.box((-11.72, wy + 2.35, 6.4), (0.28, 0.18, 4.0), mats["oak"])
        b_win.box((-11.72, wy, 6.4), (0.20, 0.12, 3.8), mats["oak"])
        b_win.box((-11.72, wy, 6.4), (0.20, 4.6, 0.12), mats["oak"])
    b_win.box((-15.2, -4.5, 5.0), (2.5, 3.5, 5.5), mats["tree_ext"])
    b_win.box((-15.5, 3.0, 5.5), (2.8, 3.8, 6.2), mats["tree_ext"])
    b_win.box((-18.0, -1.5, 7.0), (0.4, 24.0, 14.0), mats["sky_ext"])
    b_win.build(shadows=False)

    # 6. East Wall Door + Bookshelf + Corner Plant
    b_ew = sets.Batch("EastWallDetails")
    b_ew.box((11.76, -2.5, 3.85), (0.18, 3.2, 7.7), mats["walnut"])
    b_ew.box((11.70, -2.5, 7.78), (0.30, 3.5, 0.22), mats["oak"])
    b_ew.box((11.70, -4.16, 3.85), (0.30, 0.20, 7.8), mats["oak"])
    b_ew.box((11.70, -0.84, 3.85), (0.30, 0.20, 7.8), mats["oak"])
    b_ew.box((11.65, -2.5, 5.8), (0.08, 1.3, 1.5), mats["glass"])
    b_ew.box((11.58, -1.35, 3.45), (0.16, 0.45, 0.12), mats["steel"])
    b_ew.box((11.64, -2.5, 6.95), (0.06, 1.0, 0.42), mats["paper"])
    b_ew.box((9.8, 9.8, 0.65), (1.1, 1.1, 1.3), mats["pot"])
    b_ew.box((9.8, 9.8, 2.0), (1.3, 1.3, 1.4), mats["sage"])
    b_ew.box((9.6, 10.0, 2.7), (0.9, 0.9, 1.0), mats["sage"])
    b_ew.build()
    _build_bookshelf(mats, 11.1, 4.8)

    # 7. Teacher's Desk (right-front corner)
    t_objs = [
        sets.box("TeacherDesk_Top", (7.8, 7.4, 2.55), (4.0, 2.1, 0.18), mats["walnut"]),
        sets.box("TeacherDesk_Body", (7.8, 7.4, 1.25), (3.7, 1.85, 2.45), mats["oak"]),
        sets.box("TeacherDesk_Books", (9.0, 7.3, 2.84), (0.85, 0.70, 0.40), mats["book_blue"]),
        sets.box("TeacherDesk_Cup", (6.5, 7.1, 2.86), (0.34, 0.34, 0.44), mats["steel"]),
        sets.box("WasteBin", (10.4, 7.6, 0.75), (0.85, 0.85, 1.5), mats["steel"]),
    ]
    sets.occluder(t_objs)

    # 8. Student Desks (kept off central corridor)
    hero_desk = _build_student_desk(mats, 8.0, -4.8, yaw_deg=0.0, add_props=True)
    sets.occluder(hero_desk)
    d_left1 = _build_student_desk(mats, -7.2, -4.8, yaw_deg=0.0, add_props=True)
    d_left2 = _build_student_desk(mats, -7.2, 0.4, yaw_deg=0.0, add_props=True)
    d_right2 = _build_student_desk(mats, 7.6, 0.4, yaw_deg=0.0, add_props=True)
    sets.occluder(d_left1 + d_left2 + d_right2)

    # 9. Apply cinematic AgX lighting preset
    lighting_presets.add_classroom_lights(bpy.context.scene, col, variant)
    return col
