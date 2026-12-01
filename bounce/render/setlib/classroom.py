"""Oddtown Studio — Phase 1B Believable Stylized Classroom Environment.

Floor plan (22x20 studs):
- North wall (y=+10.0): Framed blackboard, chalk tray + chalk/eraser, readable analog clock,
  cork noticeboard + schedule poster, science poster, and Teacher's Desk (open register,
  textbooks, pen holder, distinct ceramic coffee mug with handle, globe, waste bin).
- West wall (x=-11.0): 3 large bay windows with oak mullions, sills (potted plant),
  slatted venetian blind headers, and exterior school courtyard (grass lawn, walkway,
  fence, organic foliage trees, neighboring school wing building, sky).
- East wall (x=+11.0): Paneled Room 204 entrance door + bookshelf + storage cabinet.
- South wall (y=-10.0): Wall coat/backpack hooks + student artwork pinboard + corner plant.
- Seating zone (y=+2.2, -1.8, -5.8): 9 student desks + contoured chairs in 3x3 rows
  with walking aisles and varied notebooks, books, pencil cases, water bottles, and bags.
"""
import math
import os

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
import sets
import lighting_presets


def _lin(c):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c[:3])


def _smat(name, color, roughness=0.78, specular=0.22, metallic=0.0, emit=0.0):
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


def _tex_plane(name, center, size_xz, img_path, col, yaw=0.0, roughness=0.80):
    """Flat textured quad facing -Y (for posters & clock dial on North wall)."""
    w, h = size_xz
    bm = bmesh.new()
    v0 = bm.verts.new((-w / 2, 0.0, -h / 2))
    v1 = bm.verts.new((w / 2, 0.0, -h / 2))
    v2 = bm.verts.new((w / 2, 0.0, h / 2))
    v3 = bm.verts.new((-w / 2, 0.0, h / 2))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = [(1.0, 0.0), (0.0, 0.0), (0.0, 1.0), (1.0, 1.0)]
    for l, uv in zip(f.loops, uvs):
        l[uv_layer].uv = uv
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()

    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(img_path, check_existing=True)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.append(mat)

    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.location = center
    ob.rotation_euler = (0.0, 0.0, math.radians(yaw))
    return ob


def _build_mug(col, pos, mats):
    """Distinct ceramic coffee mug with hollow top, D-handle, and dark coffee."""
    objs = []
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.16, depth=0.36, location=(pos[0], pos[1], pos[2] + 0.18))
    cup = bpy.context.active_object
    cup.name = "Hero_CoffeeMug"
    for p in cup.data.polygons:
        p.use_smooth = True
    cup.data.materials.append(mats["mug_ceramic"])
    objs.append(cup)

    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.135, depth=0.04, location=(pos[0], pos[1], pos[2] + 0.35))
    coffee = bpy.context.active_object
    coffee.name = "Hero_CoffeeLiquid"
    coffee.data.materials.append(mats["coffee"])
    objs.append(coffee)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.11, minor_radius=0.028, location=(pos[0] + 0.16, pos[1], pos[2] + 0.19),
                                      rotation=(math.pi / 2, 0.0, 0.0))
    hdl = bpy.context.active_object
    hdl.name = "Hero_MugHandle"
    for p in hdl.data.polygons:
        p.use_smooth = True
    hdl.data.materials.append(mats["mug_ceramic"])
    objs.append(hdl)
    return objs


def _build_student_station(mats, col, x, y, idx, chair_yaw_off=0.0):
    """Realistic stylized school desk + contoured chair + varied desk props."""
    b = sets.Batch(f"DeskUnit_{idx}")
    # Wood tabletop + under-shelf cubby
    b.box((x, y, 2.32), (2.45, 1.55, 0.11), mats["oak"])
    b.box((x, y, 1.92), (2.10, 1.25, 0.07), mats["steel"])
    # 4 slender tubular legs + crossbar
    for lx in (-1.05, 1.05):
        for ly in (-0.62, 0.62):
            b.box((x + lx, y + ly, 1.16), (0.09, 0.09, 2.32), mats["steel"])
    b.box((x, y - 0.62, 0.55), (2.10, 0.07, 0.07), mats["steel"])

    # Contoured chair slightly angled for lived-in feel
    cy = y - 1.22
    yw = math.radians(chair_yaw_off)
    b.box((x, cy, 1.32), (1.30, 1.18, 0.10), mats["chair_sage"], yaw=chair_yaw_off)
    # Two-piece backrest bars + curved back panel
    bx, by = x + math.sin(yw) * 0.54, cy - math.cos(yw) * 0.54
    b.box((bx, by, 2.22), (1.28, 0.10, 0.85), mats["chair_sage"], yaw=chair_yaw_off)
    b.box((bx, by, 1.65), (0.90, 0.07, 0.65), mats["steel"], yaw=chair_yaw_off)
    for lx in (-0.52, 0.52):
        for ly in (-0.48, 0.48):
            rx = x + lx * math.cos(yw) - ly * math.sin(yw)
            ry = cy + lx * math.sin(yw) + ly * math.cos(yw)
            b.box((rx, ry, 0.66), (0.075, 0.075, 1.32), mats["steel"], yaw=chair_yaw_off)

    # Intentional varied desk clutter (zero identical scattering)
    if idx % 3 == 0:
        b.box((x - 0.35, y + 0.06, 2.40), (0.82, 0.64, 0.045), mats["paper"], yaw=8.0)
        b.box((x + 0.55, y + 0.25, 2.48), (0.14, 0.14, 0.24), mats["bottle_blue"])
    elif idx % 3 == 1:
        b.box((x - 0.42, y - 0.08, 2.41), (0.64, 0.82, 0.08), mats["book_red"], yaw=-6.0)
        b.box((x + 0.42, y + 0.12, 2.40), (0.76, 0.56, 0.04), mats["paper"], yaw=14.0)
        b.box((x + 0.45, y + 0.14, 2.43), (0.04, 0.40, 0.04), mats["amber"], yaw=35.0)
    else:
        b.box((x + 0.25, y + 0.04, 2.40), (0.78, 0.60, 0.045), mats["paper"], yaw=-11.0)
        b.box((x - 0.58, y + 0.15, 2.42), (0.58, 0.78, 0.11), mats["book_blue"], yaw=4.0)

    # Hang a backpack on 3 of the 9 chairs
    if idx in (1, 4, 8):
        pack_mat = mats["pack_navy"] if idx == 1 else (mats["pack_rust"] if idx == 4 else mats["amber"])
        b.box((bx - 0.04, by - 0.24, 1.65), (1.05, 0.44, 1.15), pack_mat, yaw=chair_yaw_off)

    return b.build()


def _build_exterior_courtyard(col, mats):
    """Layered schoolyard lawn, walkway, fence, sculpted canopy trees & distant school wing."""
    objs = []
    # Grass lawn & courtyard concrete path
    objs.append(sets.plane("Ext_Grass", -50.0, -35.0, -11.1, 35.0, -0.35, mats["grass"]))
    objs.append(sets.plane("Ext_Walk", -22.0, -35.0, -14.0, 35.0, -0.32, mats["concrete"]))

    # Schoolyard brick wall + iron rail fence
    b = sets.Batch("ExtYard")
    b.box((-24.0, 0.0, 0.8), (0.5, 48.0, 2.2), mats["brick"])
    # Distant school wing building across courtyard (x=-34)
    b.box((-36.0, 2.0, 7.5), (10.0, 34.0, 15.5), mats["wall_upper"])
    b.box((-36.0, 2.0, 15.6), (11.2, 35.2, 1.2), mats["brick"])
    for wy in (-10.0, -4.0, 2.0, 8.0, 14.0):
        for wz in (4.5, 10.5):
            b.box((-30.9, wy, wz), (0.15, 2.6, 2.6), mats["ext_win"])
    objs.extend(b.build())

    # Sculpted trees outside the 3 classroom windows (brown trunk + clustered canopy spheres)
    for tx, ty in ((-16.5, 5.8), (-19.0, -1.8), (-17.0, -8.5)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=0.45, depth=4.8, location=(tx, ty, 2.1))
        tr = bpy.context.active_object
        tr.name = f"ExtTree_Trunk_{int(ty)}"
        tr.data.materials.append(mats["walnut"])
        objs.append(tr)
        for ox, oy, oz, r in ((0, 0, 5.2, 2.2), (-1.1, 0.8, 4.7, 1.6), (1.0, -0.7, 4.9, 1.7), (0, 0.2, 6.5, 1.5)):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r, location=(tx + ox, ty + oy, oz))
            lf = bpy.context.active_object
            lf.name = f"ExtTree_Leaf_{int(ty)}_{oz:.1f}"
            for p in lf.data.polygons:
                p.use_smooth = True
            lf.data.materials.append(mats["foliage"])
            objs.append(lf)

    # Sky backdrop dome wall behind everything
    objs.append(sets.box("Ext_Sky", (-46.0, 0.0, 14.0), (0.5, 80.0, 42.0), mats["sky_ext"], bevel=0.0))
    return objs


def build(rng, lk, variant="bright_daytime_classroom"):
    for attr in ("CUTAWAYS", "OCCLUDERS", "_CUTAWAYS", "_OCCLUDERS", "_HIDDEN"):
        if hasattr(sets, attr) and isinstance(getattr(sets, attr), list):
            getattr(sets, attr).clear()
    col = bpy.context.scene.collection
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    posters_dir = os.path.join(root_dir, "assets", "style02", "posters")

    # Ensure crisp original posters & clock dial exist
    if not os.path.exists(os.path.join(posters_dir, "clock_dial.png")):
        import sys
        sys.path.insert(0, os.path.join(root_dir, "blender"))
        import classroom_graphics
        classroom_graphics.make_posters(posters_dir)

    mats = {
        "floor": _smat("CR_Floor", (0.81, 0.72, 0.59), roughness=0.72, specular=0.18),
        "floor_trim": _smat("CR_FloorTrim", (0.70, 0.60, 0.48), roughness=0.76, specular=0.16),
        "wall_upper": _smat("CR_WallUpper", (0.94, 0.91, 0.85), roughness=0.88, specular=0.12),
        "wall_lower": _smat("CR_WallLower", (0.27, 0.44, 0.47), roughness=0.82, specular=0.16),
        "ceiling": _smat("CR_Ceiling", (0.95, 0.94, 0.91), roughness=0.90, specular=0.08),
        "oak": _smat("CR_Oak", (0.69, 0.50, 0.32), roughness=0.62, specular=0.24),
        "walnut": _smat("CR_Walnut", (0.42, 0.28, 0.18), roughness=0.64, specular=0.24),
        "steel": _smat("CR_Steel", (0.22, 0.25, 0.30), roughness=0.42, specular=0.45, metallic=0.60),
        "chair_sage": _smat("CR_ChairSage", (0.28, 0.45, 0.52), roughness=0.54, specular=0.28),
        "chalkboard": _smat("CR_Chalkboard", (0.10, 0.21, 0.16), roughness=0.88, specular=0.10),
        "cork": _smat("CR_Cork", (0.74, 0.56, 0.39), roughness=0.92, specular=0.08),
        "paper": _smat("CR_Paper", (0.95, 0.94, 0.90), roughness=0.86, specular=0.10),
        "book_red": _smat("CR_BookRed", (0.74, 0.26, 0.24), roughness=0.74, specular=0.18),
        "book_blue": _smat("CR_BookBlue", (0.24, 0.44, 0.68), roughness=0.74, specular=0.18),
        "amber": _smat("CR_Amber", (0.86, 0.62, 0.24), roughness=0.72, specular=0.20),
        "bottle_blue": _smat("CR_Bottle", (0.35, 0.72, 0.88), roughness=0.20, specular=0.65),
        "pack_navy": _smat("CR_PackNavy", (0.20, 0.29, 0.44), roughness=0.84, specular=0.15),
        "pack_rust": _smat("CR_PackRust", (0.68, 0.30, 0.26), roughness=0.84, specular=0.15),
        "pot": _smat("CR_Pot", (0.74, 0.42, 0.28), roughness=0.78, specular=0.18),
        "foliage": _smat("CR_Foliage", (0.30, 0.54, 0.32), roughness=0.78, specular=0.16),
        "mug_ceramic": _smat("CR_Mug", (0.94, 0.92, 0.88), roughness=0.28, specular=0.55),
        "coffee": _smat("CR_Coffee", (0.14, 0.08, 0.05), roughness=0.15, specular=0.70),
        "lamp_glow": _smat("CR_LampGlow", (1.0, 0.96, 0.88), roughness=0.35, emit=1.15),
        "blinds": _smat("CR_Blinds", (0.90, 0.88, 0.84), roughness=0.68, specular=0.20),
        "grass": _smat("CR_Grass", (0.36, 0.58, 0.34), roughness=0.92, specular=0.10),
        "concrete": _smat("CR_Concrete", (0.74, 0.72, 0.68), roughness=0.88, specular=0.12),
        "brick": _smat("CR_Brick", (0.64, 0.36, 0.28), roughness=0.86, specular=0.14),
        "ext_win": _smat("CR_ExtWin", (0.45, 0.62, 0.78), roughness=0.15, specular=0.75),
        "sky_ext": _smat("CR_SkyExt", (0.58, 0.80, 0.98) if "mystery" not in variant else (0.16, 0.24, 0.40),
                         roughness=1.0, emit=1.0 if "mystery" not in variant else 0.55),
        "clock_red": _smat("CR_ClockRed", (0.84, 0.20, 0.18), roughness=0.45),
    }

    # 1. Floor + plank seams
    sets.plane("Floor", -11.4, -10.4, 11.4, 10.4, 0.0, mats["floor"])
    b_fl = sets.Batch("FloorSeam")
    for fx in range(-10, 12, 2):
        b_fl.box((fx, 0, 0.004), (0.035, 20.4, 0.008), mats["floor_trim"])
    b_fl.build(shadows=False)

    # 2. Walls (all 4 cutaway-registered)
    def make_wall(name, pos, size_upper, size_lower, pt, normal):
        objs = [
            sets.box(f"{name}_Upper", (pos[0], pos[1], 7.1), size_upper, mats["wall_upper"], bevel=0.02),
            sets.box(f"{name}_Lower", (pos[0], pos[1], 1.70), size_lower, mats["wall_lower"], bevel=0.02),
        ]
        if size_upper[0] > size_upper[1]:
            objs.append(sets.box(f"{name}_Base", (pos[0], pos[1], 0.20), (size_upper[0], size_upper[1] + 0.08, 0.40), mats["oak"], bevel=0.02))
            objs.append(sets.box(f"{name}_Rail", (pos[0], pos[1], 3.42), (size_upper[0], size_upper[1] + 0.08, 0.14), mats["oak"], bevel=0.02))
        else:
            objs.append(sets.box(f"{name}_Base", (pos[0], pos[1], 0.20), (size_upper[0] + 0.08, size_upper[1], 0.40), mats["oak"], bevel=0.02))
            objs.append(sets.box(f"{name}_Rail", (pos[0], pos[1], 3.42), (size_upper[0] + 0.08, size_upper[1], 0.14), mats["oak"], bevel=0.02))
        sets.cutaway(objs, pt, normal)
        return objs

    make_wall("Wall_N", (0, 10.0, 0), (22.4, 0.36, 7.6), (22.4, 0.40, 3.4), (0, 9.7, 5), (0, -1, 0))
    make_wall("Wall_S", (0, -10.0, 0), (22.4, 0.36, 7.6), (22.4, 0.40, 3.4), (0, -9.7, 5), (0, 1, 0))
    make_wall("Wall_E", (11.0, 0.0, 0), (0.36, 20.4, 7.6), (0.40, 20.4, 3.4), (10.7, 0, 5), (-1, 0, 0))
    # West wall built around 3 real open bay windows so exterior courtyard is visible without wall clipping!
    west_objs = []
    # Top lintel header + bottom wainscot wall below windows
    west_objs.append(sets.box("Wall_W_Top", (-11.0, 0.0, 9.6), (0.36, 20.4, 2.6), mats["wall_upper"], bevel=0.02))
    west_objs.append(sets.box("Wall_W_Bot", (-11.0, 0.0, 1.8), (0.40, 20.4, 3.6), mats["wall_lower"], bevel=0.02))
    west_objs.append(sets.box("Wall_W_Base", (-11.0, 0.0, 0.20), (0.46, 20.4, 0.40), mats["oak"], bevel=0.02))
    # Pillars between the 3 bay windows (windows at y = 3.5, -1.5, -6.5, width 3.8 each)
    for py, ps in ((7.7, 4.6), (1.0, 1.2), (-4.0, 1.2), (-9.2, 1.6)):
        west_objs.append(sets.box(f"Wall_W_Pil_{py:.1f}", (-11.0, py, 6.0), (0.36, ps, 5.2), mats["wall_upper"], bevel=0.02))
    sets.cutaway(west_objs, (-10.6, 0, 5), (1, 0, 0))

    # 3. Ceiling + beams + slim pendant fixtures (cutaway)
    c_objs = [sets.plane("Ceiling", -11.2, -10.2, 11.2, 10.2, 10.8, mats["ceiling"])]
    b_ceil = sets.Batch("CeilingDetail")
    for cy in (-5.0, 0.0, 5.0):
        b_ceil.box((0, cy, 10.6), (22.0, 0.36, 0.42), mats["oak"])
    for fx in (-4.5, 4.5):
        for fy in (-3.2, 4.2):
            b_ceil.box((fx, fy, 10.2), (3.4, 0.85, 0.14), mats["steel"])
            b_ceil.box((fx, fy, 10.12), (3.2, 0.70, 0.05), mats["lamp_glow"])
    c_objs.extend(b_ceil.build(shadows=False))
    sets.cutaway(c_objs, (0, 0, 10.5), (0, 0, -1))

    # 4. North Teaching Wall (blackboard, tray, chalk/eraser, analog clock, posters, noticeboard)
    nw_objs = []
    nw_objs.append(sets.box("Blackboard_Slate", (0.0, 9.76, 5.15), (9.6, 0.12, 3.9), mats["chalkboard"], bevel=0.02))
    b_nw = sets.Batch("NorthWallDetails")
    # Blackboard oak frame & deep chalk tray
    b_nw.box((0.0, 9.72, 7.18), (10.0, 0.22, 0.22), mats["oak"])
    b_nw.box((0.0, 9.65, 3.12), (10.0, 0.42, 0.22), mats["oak"])
    b_nw.box((-4.90, 9.72, 5.15), (0.22, 0.22, 4.1), mats["oak"])
    b_nw.box((4.90, 9.72, 5.15), (0.22, 0.22, 4.1), mats["oak"])
    b_nw.box((-1.5, 9.52, 3.28), (0.32, 0.07, 0.07), mats["paper"])
    b_nw.box((-0.9, 9.52, 3.28), (0.30, 0.07, 0.07), mats["amber"])
    b_nw.box((1.6, 9.52, 3.30), (0.52, 0.20, 0.12), mats["walnut"])

    # Clock bezel + hands
    b_nw.box((0.0, 9.76, 8.65), (1.55, 0.16, 1.55), mats["steel"])
    b_nw.box((0.0, 9.63, 8.85), (0.06, 0.04, 0.42), mats["steel"])
    b_nw.box((-0.20, 9.63, 8.65), (0.44, 0.04, 0.05), mats["clock_red"])

    # Cork noticeboard (x = -7.8) + pinned flyers
    b_nw.box((-7.8, 9.76, 5.3), (3.8, 0.10, 2.8), mats["cork"])
    b_nw.box((-7.8, 9.72, 6.76), (4.0, 0.16, 0.15), mats["oak"])
    b_nw.box((-7.8, 9.72, 3.84), (4.0, 0.16, 0.15), mats["oak"])
    b_nw.box((-9.72, 9.72, 5.3), (0.15, 0.16, 2.95), mats["oak"])
    b_nw.box((-5.88, 9.72, 5.3), (0.15, 0.16, 2.95), mats["oak"])
    b_nw.box((-8.7, 9.69, 4.6), (1.1, 0.04, 0.75), mats["book_blue"])
    b_nw.box((-6.9, 9.69, 4.5), (1.0, 0.04, 0.90), mats["amber"])
    nw_objs.extend(b_nw.build())

    nw_objs.append(_tex_plane("Clock_Dial", (0.0, 9.66, 8.65), (1.34, 1.34), os.path.join(posters_dir, "clock_dial.png"), col))
    nw_objs.append(_tex_plane("Poster_Science", (7.6, 9.75, 5.5), (2.5, 3.4), os.path.join(posters_dir, "poster_science.png"), col))
    nw_objs.append(_tex_plane("Poster_Schedule", (-7.8, 9.69, 5.65), (1.35, 1.65), os.path.join(posters_dir, "poster_schedule.png"), col))
    sets.cutaway(nw_objs, (0, 9.6, 5), (0, -1, 0))

    # 5. West Bay Windows (sills, mullions, venetian blind headers, potted plant on sill) + Courtyard
    b_win = sets.Batch("BayWindows")
    for idx, wy in enumerate((3.5, -1.5, -6.5)):
        # Window wood frame + deep wood sill
        b_win.box((-10.95, wy, 7.85), (0.42, 4.0, 0.18), mats["oak"])
        b_win.box((-10.82, wy, 3.62), (0.72, 4.1, 0.18), mats["oak"])  # deep window sill
        b_win.box((-10.95, wy - 1.92, 5.75), (0.42, 0.18, 4.1), mats["oak"])
        b_win.box((-10.95, wy + 1.92, 5.75), (0.42, 0.18, 4.1), mats["oak"])
        b_win.box((-10.95, wy, 5.75), (0.28, 0.10, 4.0), mats["oak"])   # center vertical mullion
        b_win.box((-10.95, wy, 6.2), (0.28, 3.8, 0.10), mats["oak"])    # horizontal mullion
        # Raised slatted venetian blind stack at top of window
        for bz in (7.60, 7.45, 7.30, 7.15):
            b_win.box((-10.75, wy, bz), (0.26, 3.7, 0.05), mats["blinds"])
    # Potted herb/plant on center window sill
    b_win.box((-10.74, -1.5, 4.05), (0.48, 0.48, 0.56), mats["pot"])
    b_win.box((-10.74, -1.5, 4.55), (0.62, 0.62, 0.52), mats["foliage"])
    b_win.build()
    _build_exterior_courtyard(col, mats)

    # 6. Teacher's Desk (x=6.8, y=6.4, angled slightly toward class -16 deg) + Iconic Coffee Mug
    t_objs = []
    bt = sets.Batch("TeacherDesk")
    tx, ty, tyaw = 6.8, 6.4, -16.0
    bt.box((tx, ty, 2.45), (3.8, 1.9, 0.16), mats["walnut"], yaw=tyaw)
    bt.box((tx + 0.85, ty - 0.15, 1.22), (1.35, 1.65, 2.35), mats["oak"], yaw=tyaw)  # drawers pedestal
    bt.box((tx - 1.55, ty + 0.25, 1.22), (0.14, 1.65, 2.35), mats["oak"], yaw=tyaw)  # left panel leg
    bt.box((tx, ty, 1.55), (3.5, 0.10, 1.6), mats["oak"], yaw=tyaw)                 # modesty front panel
    # Open red register book, stacked books, pen holder + pens
    bt.box((tx - 0.35, ty - 0.10, 2.57), (0.95, 0.72, 0.08), mats["book_red"], yaw=tyaw + 8)
    bt.box((tx - 0.35, ty - 0.10, 2.62), (0.86, 0.64, 0.03), mats["paper"], yaw=tyaw + 8)
    bt.box((tx + 1.05, ty - 0.20, 2.66), (0.76, 0.88, 0.28), mats["book_blue"], yaw=tyaw - 6)
    bt.box((tx + 0.95, ty + 0.45, 2.74), (0.30, 0.30, 0.42), mats["steel"])
    bt.box((tx + 0.92, ty + 0.42, 3.00), (0.04, 0.04, 0.28), mats["amber"], yaw=12)
    bt.box((tx + 1.02, ty + 0.48, 3.00), (0.04, 0.04, 0.28), mats["book_red"], yaw=-10)
    # Waste bin beside teacher desk
    bt.box((tx + 2.35, ty - 0.15, 0.68), (0.78, 0.78, 1.36), mats["steel"])
    t_objs.extend(bt.build())
    # Hero story Coffee Mug cleanly silhouetted on left-front corner of Teacher's Desk!
    t_objs.extend(_build_mug(col, (tx - 1.22, ty - 0.35, 2.53), mats))
    # Teacher chair behind desk
    bt_ch = sets.Batch("TeacherChair")
    bt_ch.box((tx - 0.1, ty + 1.35, 1.42), (1.45, 1.35, 0.14), mats["pack_navy"], yaw=tyaw + 170)
    bt_ch.box((tx - 0.1, ty + 1.95, 2.45), (1.40, 0.14, 1.20), mats["pack_navy"], yaw=tyaw + 170)
    bt_ch.box((tx - 0.1, ty + 1.35, 0.70), (0.18, 0.18, 1.38), mats["steel"])
    t_objs.extend(bt_ch.build())
    sets.occluder(t_objs)

    # 7. East Wall Entrance Door (y=+4.2) + Bookcase & Supply Cabinet (y=-2.5, -7.2)
    ew_objs = []
    be = sets.Batch("EastWallDetails")
    be.box((10.82, 4.2, 3.85), (0.16, 3.1, 7.7), mats["walnut"])
    be.box((10.76, 4.2, 7.78), (0.28, 3.4, 0.22), mats["oak"])
    be.box((10.76, 2.58, 3.85), (0.28, 0.20, 7.8), mats["oak"])
    be.box((10.76, 5.82, 3.85), (0.28, 0.20, 7.8), mats["oak"])
    be.box((10.72, 4.2, 5.7), (0.08, 1.25, 1.45), mats["ext_win"])
    be.box((10.65, 5.3, 3.45), (0.18, 0.42, 0.12), mats["steel"])
    be.box((10.70, 4.2, 6.85), (0.06, 0.95, 0.38), mats["paper"])  # Room 204 plaque

    # Bookshelf (y=-2.5) + varied books + supply cabinet (y=-7.2)
    be.box((10.1, -2.5, 3.0), (1.2, 4.2, 6.0), mats["walnut"])
    for sz in (1.0, 2.4, 3.8, 5.2):
        be.box((9.95, -2.5, sz), (1.28, 4.0, 0.13), mats["oak"])
    book_mats = [mats["book_red"], mats["book_blue"], mats["amber"], mats["foliage"]]
    for row_z in (1.52, 2.92, 4.32):
        for k in range(11):
            bh = 0.65 + (k % 3) * 0.14
            be.box((9.75, -4.1 + k * 0.31, row_z + (bh - 0.8) * 0.5), (0.62, 0.22, bh), book_mats[k % 4])
    be.box((10.1, -7.2, 2.2), (1.3, 3.4, 4.4), mats["oak"])
    be.box((9.42, -7.2, 2.2), (0.08, 3.2, 4.1), mats["walnut"])  # cabinet doors
    be.box((9.36, -6.9, 2.4), (0.08, 0.08, 0.45), mats["steel"])
    be.box((9.36, -7.5, 2.4), (0.08, 0.08, 0.45), mats["steel"])
    ew_objs.extend(be.build())
    sets.cutaway(ew_objs, (10.6, 0, 5), (-1, 0, 0))

    # 8. South Rear Wall: Hooks + Backpacks + Student Art Showcase Board + Corner Plant
    sw_objs = []
    bs = sets.Batch("SouthWallDetails")
    bs.box((-4.5, -9.62, 4.2), (8.2, 0.24, 0.45), mats["oak"])  # hook rail
    for hx, pack_mat in ((-7.2, mats["pack_navy"]), (-4.8, mats["pack_rust"]), (-2.4, mats["amber"])):
        bs.box((hx, -9.45, 4.2), (0.12, 0.22, 0.16), mats["steel"])
        bs.box((hx, -9.28, 3.35), (1.15, 0.45, 1.30), pack_mat)  # hanging school bags
    # Student art showcase pinboard (x=+4.0)
    bs.box((4.0, -9.76, 5.3), (6.2, 0.12, 3.0), mats["cork"])
    bs.box((4.0, -9.70, 6.86), (6.4, 0.18, 0.16), mats["oak"])
    bs.box((4.0, -9.70, 3.74), (6.4, 0.18, 0.16), mats["oak"])
    for ax, mat_c in ((1.8, mats["paper"]), (3.3, mats["amber"]), (4.8, mats["book_blue"]), (6.2, mats["paper"])):
        bs.box((ax, -9.67, 5.35), (1.15, 0.04, 1.55), mat_c)
    # Corner tall floor plant (-9.5, -8.8)
    bs.box((-9.4, -8.6, 0.70), (1.05, 1.05, 1.4), mats["pot"])
    bs.box((-9.4, -8.6, 2.15), (1.45, 1.45, 1.45), mats["foliage"])
    bs.box((-9.2, -8.4, 2.95), (1.05, 1.05, 1.15), mats["foliage"])
    sw_objs.extend(bs.build())
    sets.cutaway(sw_objs, (0, -9.6, 5), (0, 1, 0))

    # 9. Student Seating Zone: 9 Desks + Chairs in 3 Columns x 3 Rows with clear aisles
    angles = [0.0, 5.0, -4.0, -5.0, 0.0, 6.0, 4.0, -6.0, 0.0]
    idx = 0
    for ry in (2.2, -1.8, -5.8):
        for cx in (-5.8, 0.0, 5.8):
            st_objs = _build_student_station(mats, col, cx, ry, idx, chair_yaw_off=angles[idx])
            sets.occluder(st_objs)
            idx += 1

    # 10. Motivated Lighting Preset
    lighting_presets.add_classroom_lights(bpy.context.scene, col, variant)
    return col
