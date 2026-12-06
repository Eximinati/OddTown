"""Bug creatures for the cooties story (2026-11-19): chunky Roblox-style bugs built from bevelled parts.

Styles (all face +y at yaw 0, base at z = 0, kid-sized so `scale` sets the size the same way turkeys do):
  beetle      a kid turned into a beetle: green shell, big cartoon eyes      ("beetle:#ef4444" adds a cap in that colour)
  ladybug     red shell with black dots                                       ("ladybug:sash" adds the mayor's sash)
  firefly     dark body, glowing yellow tail, flapping wings (fly it with "z")
  cootie      the small cootie bug that spreads it (green, big eyes); scale 0.3-0.5 for swarms
  queen       the Cootie Queen: crowned, angry face, purple-spotted, big wings; use scale 3.5-4.5
  dog         a friendly brown dog with floppy ears and a red collar (scale 0.8)
  gatekeeper  the maze's stone giant ("gatekeeper[:reach|:wide][:red]"); use scale 3.5-4.5

Wing pivots are empties named "bugwing_L/R"; sets.prop() keyframes their flap along the prop's path.
Used through the turkey/creature system: plan beat "turkeys": [{"id": "q", "style": "queen", "scale": 4, ...}].
"""
import math

import proplib

STYLES = ("beetle", "ladybug", "firefly", "cootie", "queen", "dog", "gatekeeper", "iron_dragon")


def _eyes(k, x0, y, z, r=0.32, angry=False):
    for sx in (-1, 1):
        k.sphere(r, (sx * x0, y, z), "#ffffff", scale=(1, 0.55, 1.15), rough=0.3)
        k.sphere(r * 0.48, (sx * x0 * 0.92, y + r * 0.42, z - r * 0.15), "#111111", scale=(1, 0.5, 1), rough=0.2)
        k.sphere(r * 0.14, (sx * x0 * 0.86, y + r * 0.62, z), "#ffffff", rough=0.2)           # catch-light
        if angry:
            k.box((r * 2.2, 0.18, 0.2), (sx * x0, y + 0.05, z + r * 1.25), "#111111", rot=(0, sx * 22, 0), bevel=0.05)


def _legs(k, color, n=3, half_w=1.1, ys=(0.9, 0.0, -0.9), z=0.75, thick=0.22, reach=0.9):
    for sx in (-1, 1):
        for y in ys[:n]:
            k.box((reach, thick, thick), (sx * (half_w + reach / 2 - 0.1), y, z), color, rot=(0, sx * -20, 0), bevel=0.06)
            k.box((thick, thick, z + 0.1), (sx * (half_w + reach - 0.15), y, (z + 0.1) / 2), color, bevel=0.06)


def _antennae(k, x0, y, z, color, tip, length=1.1):
    for sx in (-1, 1):
        k.box((0.1, 0.1, length), (sx * x0, y + 0.25, z + length / 2), color, rot=(-25, sx * 20, 0), bevel=0.03)
        k.sphere(0.16, (sx * (x0 + 0.2), y + 0.55, z + length * 0.95), tip)


def _wings(k, x0, y, z, L, W, color="#dff6ff", emit=0.35, tilt=20):
    """Two wing pivots (bugwing_L / bugwing_R) at the back; each holds a translucent-looking pane + a vein."""
    import bpy
    for sx, nm in ((-1, "L"), (1, "R")):
        piv = bpy.data.objects.new("bugwing_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * x0, y, z)
        piv["side"] = sx
        w = k.sphere(1.0, (0, 0, 0), color, scale=(L / 2, W / 2, 0.05), emit=emit, rough=0.2)   # oval wing
        v = k.box((L * 0.85, 0.08, 0.07), (0, 0, 0), "#7dd3fc", bevel=0.02)                     # vein
        for o in (w, v):
            o.parent = piv
            o.location = (sx * L / 2, -W * 0.3, 0.0 if o is w else 0.05)
            o.rotation_euler = (0, 0, math.radians(sx * -tilt))


def beetle(k, cap=None, shell="#2fa84f", dots=None):
    dark = "#14532d" if not dots else "#111111"
    k.box((2.3, 3.0, 0.6), (0, -0.1, 0.75), "#1f2937", bevel=0.2)                          # belly
    k.sphere(1.45, (0, -0.25, 1.35), shell, scale=(0.95, 1.2, 0.62), rough=0.25)           # shell
    k.box((0.09, 3.2, 0.12), (0, -0.25, 2.25), dark, rot=(0, 0, 0), bevel=0.02)             # wing-case split
    if dots:
        for (x, y) in ((-0.7, 0.4), (0.7, 0.4), (-0.85, -0.7), (0.85, -0.7), (-0.4, -1.5), (0.4, -1.5), (0, 0.9)):
            k.sphere(0.28, (x, y - 0.25, 2.0 - 0.15 * abs(x)), "#111111", scale=(1, 1, 0.45), rough=0.3)
    k.box((1.5, 1.2, 1.15), (0, 1.7, 1.3), "#1f2937", bevel=0.3)                            # head
    _eyes(k, 0.42, 2.25, 1.55, r=0.3)
    k.box((0.5, 0.1, 0.12), (0, 2.32, 0.95), "#111111", bevel=0.03)                         # mouth
    _antennae(k, 0.35, 1.9, 1.85, "#111111", "#111111")
    _legs(k, "#111111", half_w=1.0, ys=(0.8, -0.1, -1.0), z=0.7)
    if cap:                                                                                 # the kid's cap
        k.box((1.3, 1.2, 0.45), (0, 1.65, 2.05), cap, bevel=0.15)
        k.box((1.2, 0.8, 0.12), (0, 2.4, 1.86), cap, bevel=0.04)


def ladybug(k, sash=False):
    beetle(k, shell="#e11d2e", dots=True)
    if sash:
        k.box((0.35, 0.12, 2.6), (0, 0.5, 1.75), "#facc15", rot=(55, 0, 90), bevel=0.04)


def firefly(k):
    k.box((1.3, 1.4, 1.1), (0, 0.4, 1.5), "#3f2a1d", bevel=0.3)                             # thorax
    k.box((1.15, 1.8, 1.0), (0, -1.1, 1.35), "#fde047", emit=3.0, bevel=0.35)               # glowing tail
    k.box((1.1, 1.0, 1.0), (0, 1.5, 1.6), "#1f2937", bevel=0.3)                             # head
    k.box((1.25, 0.5, 0.25), (0, 1.3, 2.15), "#ef4444", bevel=0.08)                         # red head shield
    _eyes(k, 0.32, 2.0, 1.65, r=0.26)
    _antennae(k, 0.25, 1.6, 2.0, "#111111", "#111111", length=1.0)
    _legs(k, "#111111", half_w=0.6, ys=(0.7, 0.2, -0.3), z=0.85, thick=0.16, reach=0.6)
    _wings(k, 0.35, 0.2, 2.1, 2.3, 1.3)


def cootie(k):
    k.sphere(1.0, (0, -0.1, 1.15), "#5fd13f", scale=(1.0, 1.2, 0.85), rough=0.4)            # round body
    for (x, y, z) in ((-0.55, -0.6, 1.7), (0.6, -0.2, 1.8), (0.0, -1.1, 1.3), (0.7, -0.9, 1.1)):
        k.sphere(0.22, (x, y, z), "#3c9a2a", scale=(1, 1, 0.5), rough=0.4)
    k.sphere(0.75, (0, 1.05, 1.4), "#7ee05a", rough=0.4)                                     # head
    _eyes(k, 0.3, 1.62, 1.55, r=0.3)
    k.box((0.45, 0.1, 0.1), (0, 1.78, 1.05), "#14532d", bevel=0.03)
    _antennae(k, 0.3, 1.05, 2.0, "#14532d", "#a3e635", length=0.9)
    _legs(k, "#14532d", half_w=0.85, ys=(0.6, -0.1, -0.8), z=0.6, thick=0.17, reach=0.7)


def queen(k):
    body, spot, dark = "#4fbf35", "#7c3aed", "#14532d"
    k.sphere(1.3, (0, -1.4, 1.5), body, scale=(1.0, 1.35, 0.8), rough=0.35)                 # abdomen
    k.box((2.1, 1.6, 1.6), (0, 0.4, 1.7), body, bevel=0.4)                                   # thorax
    for (x, y, z) in ((-0.7, -1.2, 2.3), (0.75, -1.8, 2.1), (0.1, -2.5, 1.8), (-0.9, -2.2, 1.3), (0.9, -0.7, 2.2)):
        k.sphere(0.3, (x, y, z), spot, scale=(1, 1, 0.5), rough=0.3)
    k.box((2.0, 1.7, 1.7), (0, 1.75, 2.35), "#5fd13f", bevel=0.45)                           # big head
    _eyes(k, 0.48, 2.6, 2.55, r=0.38, angry=True)
    k.box((1.0, 0.12, 0.2), (0, 2.66, 1.85), "#111111", bevel=0.04)                          # frown
    for sx in (-1, 1):                                                                       # mandibles
        k.box((0.25, 0.8, 0.25), (sx * 0.45, 2.75, 1.55), dark, rot=(0, 0, sx * 25), bevel=0.08)
    gold = "#facc15"
    k.box((1.5, 1.2, 0.3), (0, 1.75, 3.35), gold, bevel=0.08)                                # crown band
    for i, x in enumerate((-0.55, 0.0, 0.55)):
        k.cyl(0.22, 0.6, (x, 1.75 + (0.35 if i == 1 else 0.0), 3.75), gold, r2=0.02, sides=4, bevel=0.0)
        k.sphere(0.1, (x, 2.3, 3.4), ("#ef4444", "#3b82f6", "#ef4444")[i])
    _antennae(k, 0.55, 1.75, 3.3, dark, "#a3e635", length=1.3)
    _legs(k, dark, half_w=1.0, ys=(0.9, 0.0, -0.9), z=1.0, thick=0.3, reach=1.2)
    _wings(k, 0.6, -0.2, 2.6, 3.2, 1.8, color="#e9d5ff", emit=0.4, tilt=25)


def dog(k, coat="#c58a50"):
    k.box((1.3, 2.6, 1.2), (0, 0, 1.55), coat, bevel=0.3)                                  # body
    k.box((1.15, 1.1, 1.05), (0, 1.55, 2.35), coat, bevel=0.3)                             # head
    k.box((0.7, 0.7, 0.5), (0, 2.25, 2.15), "#e8c79c", bevel=0.18)                         # snout
    k.sphere(0.16, (0, 2.62, 2.3), "#111111", rough=0.3)                                   # nose
    k.box((0.4, 0.04, 0.12), (0, 2.6, 1.98), "#7f1d1d", bevel=0.03)                        # mouth
    k.box((0.3, 0.15, 0.32), (0, 2.5, 1.8), "#f472b6", bevel=0.08)                         # tongue
    for sx in (-1, 1):
        k.sphere(0.13, (sx * 0.3, 2.1, 2.6), "#111111", rough=0.2)                         # eyes
        k.sphere(0.04, (sx * 0.27, 2.21, 2.65), "#ffffff", rough=0.2)
        k.box((0.3, 0.45, 0.7), (sx * 0.62, 1.4, 2.5), "#7c4a24", rot=(0, sx * -15, 0), bevel=0.1)   # floppy ears
        for y in (0.9, -0.9):
            k.box((0.38, 0.38, 1.0), (sx * 0.4, y, 0.5), coat, bevel=0.1)                  # legs
            k.box((0.42, 0.5, 0.18), (sx * 0.4, y + 0.08, 0.09), "#e8c79c", bevel=0.06)    # paws
    k.box((0.22, 0.9, 0.22), (0, -1.6, 2.2), coat, rot=(-40, 0, 0), bevel=0.08)            # tail
    k.box((1.2, 0.2, 0.25), (0, 1.0, 2.0), "#ef4444", bevel=0.06)                          # collar


def gatekeeper(k, pose="down", red=False):
    """The maze's Gatekeeper (2026-11-20): a hunched stone giant, mossy, heavy brow, glowing eyes (cyan, or red when
    it hunts), a big nose (it sniffs) and arms so long the fists hang by its ankles. Kid-sized like the other
    creatures: about 7.3 tall at scale 1, so scale 3.5-4.5 makes it 26-33 studs (the maze walls are 36).
    pose: "down" (arms hanging), "reach" (both arms straight forward, hands open), "wide" (arms out to the sides,
    wall to wall). Build variants and swap them with show/hide to change pose or eye colour."""
    import bpy
    st, st2, moss = "#a2a6aa", "#b3b6b8", "#4f9a3f"
    eye = "#ff2a2a" if red else "#5ef2ff"
    dark = eye                                                         # cracks glow with the eyes (reads at night)
    for sx in (-1, 1):                                                                    # legs + feet
        k.box((1.2, 1.3, 2.4), (sx * 0.8, -0.1, 1.3), st, rough=0.9, bevel=0.12)
        k.box((1.5, 1.9, 0.6), (sx * 0.8, 0.15, 0.3), st2, rough=0.9, bevel=0.12)
        k.box((0.7, 0.12, 0.07), (sx * 0.8, 0.56, 1.6), dark, emit=2.5, rough=0.9, bevel=0.0)       # knee crack
    k.box((2.9, 1.5, 0.9), (0, -0.1, 2.9), st2, rough=0.9, bevel=0.15)                   # hips
    k.box((3.8, 2.1, 2.9), (0, 0.1, 4.7), st, rot=(10, 0, 0), rough=0.9, bevel=0.2)       # hunched torso
    k.box((1.6, 0.12, 0.08), (0.6, 1.2, 4.2), dark, rot=(10, 0, 20), emit=2.5, rough=0.9, bevel=0.0)    # cracks
    k.box((0.08, 0.12, 1.0), (-0.9, 1.2, 5.2), dark, rot=(10, 12, 0), emit=2.5, rough=0.9, bevel=0.0)
    for sx in (-1, 1):                                                                    # mossy shoulders
        k.box((1.5, 1.9, 0.5), (sx * 1.6, 0.0, 6.25), moss, rough=0.95, bevel=0.15)
    k.box((2.2, 2.0, 1.8), (0, 0.75, 6.8), st2, rough=0.9, bevel=0.2)                     # head
    k.box((2.4, 0.7, 0.55), (0, 1.75, 7.35), st, rough=0.9, bevel=0.12)                   # heavy brow
    for sx in (-1, 1):
        k.box((0.6, 0.12, 0.3), (sx * 0.5, 1.78, 6.95), eye, emit=9.0, rough=0.4, bevel=0.03)   # glowing eyes
    k.box((0.55, 0.7, 0.75), (0, 1.95, 6.55), st, rough=0.9, bevel=0.12)                  # big nose
    k.box((1.3, 0.12, 0.14), (0, 1.77, 6.0), "#2b2f36", rough=0.9, bevel=0.0)                  # stone mouth slit
    k.box((1.2, 1.4, 0.4), (0.2, 0.6, 7.85), moss, rough=0.95, bevel=0.12)                # moss on its head
    for sx, nm in ((-1, "L"), (1, "R")):                                                  # long arms on pivots
        piv = bpy.data.objects.new("gk_arm_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * 2.35, 0.2, 6.0)
        parts = [k.box((1.1, 1.1, 2.8), (0, 0, -1.4), st, rough=0.9, bevel=0.12),        # upper arm
                 k.box((1.2, 1.2, 2.6), (0, 0.05, -4.0), st2, rough=0.9, bevel=0.12),     # forearm
                 k.box((1.6, 1.4, 1.3), (0, 0.1, -5.9), st, rough=0.9, bevel=0.15),       # big hand
                 k.box((0.35, 0.4, 0.8), (-0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),  # fingers
                 k.box((0.35, 0.4, 0.8), (0.0, 0.6, -6.75), st2, rough=0.9, bevel=0.06),
                 k.box((0.35, 0.4, 0.8), (0.5, 0.55, -6.7), st2, rough=0.9, bevel=0.06),
                 k.box((0.6, 0.12, 0.07), (0.1, 0.6, -2.6), dark, emit=2.5, rough=0.9, bevel=0.0)]    # elbow crack
        for o in parts:
            loc = o.location.copy()
            o.parent = piv
            o.location = loc
        if pose == "reach":
            piv.rotation_euler = (math.radians(95), 0, math.radians(sx * 6))
        elif pose == "wide":
            piv.rotation_euler = (math.radians(-15), math.radians(sx * 95), 0)
        else:
            piv.rotation_euler = (math.radians(6), math.radians(sx * 6), 0)


def _scale_mat(name, color_hex, rough=0.32, metallic=0.55, bump=0.22, bump_scale=18.0, emit=0.0):
    """Voronoi dragon-scale bumped metallic/armor material cached per name."""
    import bpy
    m = bpy.data.materials.get(name)
    if m:
        return m
    h = color_hex.lstrip("#")
    rgb = tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if emit > 0:
        if "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*rgb, 1.0)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*rgb, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emit
    elif bump > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = bump_scale
        vor.inputs["Randomness"].default_value = 0.65
        bn = nt.nodes.new("ShaderNodeBump")
        bn.inputs["Strength"].default_value = bump
        bn.inputs["Distance"].default_value = 0.06
        bn.invert = True
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
        nt.links.new(vor.outputs["Distance"], bn.inputs["Height"])
        nt.links.new(bn.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _mesh_obj(name, bm, mat, parent, smooth=True):
    import bpy
    me = bpy.data.meshes.new(name + "_mesh")
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    ob.parent = parent
    return ob


def _loft_rings(name, rings, mat, parent, smooth=True, cap_ends=True):
    """Build a continuous sculpted bmesh loft from ordered (cx, cy, cz, rx, rz, tilt_deg) elliptical/octagonal rings."""
    import bmesh
    bm = bmesh.new()
    n_seg = 10
    ring_verts = []
    for cx, cy, cz, rx, rz, tilt in rings:
        tr = math.radians(tilt)
        ct, st = math.cos(tr), math.sin(tr)
        pts = []
        for j in range(n_seg):
            a = 2 * math.pi * j / n_seg
            lx = rx * math.cos(a)
            lz_raw = rz * math.sin(a)
            # Subtle armored keel flatten on belly / ridge on top
            if lz_raw < 0:
                lz_raw *= 0.82
            dy = -lz_raw * st
            dz = lz_raw * ct
            pts.append(bm.verts.new((cx + lx, cy + dy, cz + dz)))
        ring_verts.append(pts)
    for r0, r1 in zip(ring_verts, ring_verts[1:]):
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if cap_ends:
        bm.faces.new(list(reversed(ring_verts[0])))
        bm.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, mat, parent, smooth=smooth)


def _wing_membrane(name, pivot_pts, tips, mat, parent):
    """Build a sculpted scalloped bat-wing membrane stretched cleanly between finger bones via bmesh."""
    import bmesh
    bm = bmesh.new()
    # pivot_pts: shoulder/elbow/wrist joints along leading edge; tips: 4 radiating finger tips
    sh, el, wr = [bm.verts.new(p) for p in pivot_pts]
    t_verts = [bm.verts.new(t) for t in tips]
    # Mid-scallop vertices (pulled slightly inward along arc between tips for organic bat-wing curve)
    mids = []
    for a, b in zip(tips, tips[1:]):
        mx = 0.5 * (a[0] + b[0]) * 0.88 + 0.12 * wr.co.x
        my = 0.5 * (a[1] + b[1]) * 0.82 + 0.18 * wr.co.y
        mz = 0.5 * (a[2] + b[2]) * 0.90 + 0.10 * wr.co.z
        mids.append(bm.verts.new((mx, my, mz)))
    # Outer finger sectors fanning from wrist
    for i in range(len(mids)):
        bm.faces.new((wr, t_verts[i], mids[i]))
        bm.faces.new((wr, mids[i], t_verts[i + 1]))
    # Inner patagium spanning from innermost finger tip to elbow & shoulder
    body_anchor = bm.verts.new((sh.co.x * 0.55, sh.co.y - 2.35, sh.co.z - 0.85))
    mid_in = bm.verts.new((0.5 * (t_verts[-1].co.x + body_anchor.co.x) * 0.92,
                           0.5 * (t_verts[-1].co.y + body_anchor.co.y) + 0.45,
                           0.5 * (t_verts[-1].co.z + body_anchor.co.z) - 0.15))
    bm.faces.new((el, wr, t_verts[-1]))
    bm.faces.new((el, t_verts[-1], mid_in))
    bm.faces.new((el, mid_in, body_anchor))
    bm.faces.new((sh, el, body_anchor))
    # Give slight solidity offset vertically so single-sided shadows & rim light read cleanly
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.04)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _mesh_obj(name, bm, mat, parent, smooth=True)


def iron_dragon(k, collared=True, fire=False):
    """Sculpted Manhwa-style Iron Dragon (bmesh continuous spine/neck/tail/wings + Voronoi dragon scales).
    Base z=0, faces +Y, ~6.4 studs tall at scale=1. Animated wings on bugwing_L / bugwing_R."""
    import bpy
    hull_mat = _scale_mat("IronDragon/Hull", "#334155", rough=0.38, metallic=0.45, bump=0.26, bump_scale=16.0)
    armor_mat = _scale_mat("IronDragon/Armor", "#5E728E", rough=0.32, metallic=0.52, bump=0.22, bump_scale=22.0)
    belly_mat = _scale_mat("IronDragon/Belly", "#19212E", rough=0.48, metallic=0.30, bump=0.14, bump_scale=12.0)
    dark_mat = _scale_mat("IronDragon/HornIron", "#1B2330", rough=0.40, metallic=0.45, bump=0.12, bump_scale=26.0)
    wing_mat = _scale_mat("IronDragon/WingMem", "#19253B", rough=0.56, metallic=0.10, bump=0.16, bump_scale=10.0)
    eye_hex, fire_hex, rune_red = "#38BDF8", ("#60A5FA" if fire else "#38BDF8"), "#EF4444"

    # 1. Continuous sculpted serpentine spine (tail tip -> hips -> chest -> S-neck -> head base)
    spine_rings = [
        (0.0, -6.45, 3.25, 0.14, 0.12, 12),   # tail spade base
        (0.0, -5.40, 3.05, 0.30, 0.24, 14),
        (0.0, -4.25, 2.72, 0.48, 0.38, 12),
        (0.0, -3.05, 2.42, 0.68, 0.56, 6),
        (0.0, -1.75, 2.25, 0.96, 0.78, 0),    # hips
        (0.0, -0.35, 2.38, 1.18, 0.98, -6),   # mid ribcage
        (0.0,  0.95, 2.55, 1.28, 1.08, -14),  # muscular chest
        (0.0,  1.88, 3.05, 0.86, 0.78, 28),   # collar base
        (0.0,  2.42, 3.78, 0.72, 0.66, 36),   # mid neck
        (0.0,  2.88, 4.48, 0.64, 0.58, 22),   # upper neck / occiput
        (0.0,  3.35, 4.90, 0.68, 0.54, 6),    # skull joint
    ]
    _loft_rings("DragonSpine", spine_rings, hull_mat, k.root, smooth=True)

    # Overlapping chest carapace & shoulder pauldrons + glowing mana chest fissures
    k.box((2.2, 2.1, 0.95), (0, 0.75, 2.95), "#475569", rough=0.28, bevel=0.18)
    k.box((1.55, 2.3, 0.50), (0, 0.78, 1.62), "#19212E", rot=(-12, 0, 0), rough=0.45, bevel=0.14)
    for y_pos, rot_p, sc in ((1.35, 18, 1.1), (0.55, 8, 1.2), (-0.30, 0, 1.1)):
        k.box((1.9 * sc, 0.85, 0.34), (0, y_pos, 3.30 - y_pos * 0.08), "#52637A", rot=(rot_p, 0, 0), rough=0.28, bevel=0.10)
    for sx in (-1, 1):
        k.box((0.16, 1.10, 0.12), (sx * 0.95, 1.05, 2.58), eye_hex, rot=(0, 0, sx * -10), emit=4.2, bevel=0.02)
        k.box((0.42, 1.45, 0.88), (sx * 1.28, 0.82, 2.75), "#52637A", rot=(6, sx * -18, sx * 8), rough=0.28, bevel=0.12)

    # Continuous swept dorsal ridge spines along neck, back & tail + diamond tail spade
    dorsal = [
        (2.85, 4.98, 0.42, -26), (2.45, 4.35, 0.48, -32), (1.92, 3.65, 0.54, -36),
        (1.05, 3.55, 0.65, -24), (0.15, 3.45, 0.72, -22), (-0.75, 3.25, 0.66, -24),
        (-1.65, 3.05, 0.56, -26), (-2.65, 2.92, 0.48, -28), (-3.65, 3.05, 0.40, -30),
        (-4.65, 3.25, 0.34, -32), (-5.55, 3.35, 0.28, -34),
    ]
    for y, z, h_sp, rx in dorsal:
        k.cyl(0.14, h_sp, (0, y, z), "#94A3B8", rot=(rx, 0, 0), r2=0.01, sides=4, bevel=0.0)
    k.box((1.15, 1.05, 0.18), (0, -6.85, 3.35), "#52637A", rot=(10, 0, 45), bevel=0.04)
    k.box((0.68, 0.68, 0.22), (0, -6.78, 3.38), "#1E293B", rot=(10, 0, 45), bevel=0.03)

    # 2. Muscular digitigrade forelegs & hindlegs + 4-clawed spread talons (anchored at z=0)
    for sx in (-1, 1):
        # Forelimb
        _loft_rings(f"Foreleg_{sx}", [
            (sx * 1.15, 1.05, 2.55, 0.48, 0.52, 0),
            (sx * 1.32, 1.32, 1.65, 0.38, 0.42, 0),
            (sx * 1.38, 1.15, 0.92, 0.28, 0.32, 0),
            (sx * 1.38, 1.52, 0.28, 0.30, 0.26, 0),
        ], armor_mat, k.root, smooth=True)
        k.box((0.86, 1.10, 0.28), (sx * 1.38, 1.72, 0.14), "#151B24", rough=0.4, bevel=0.07)
        for tx, tz_a in ((-0.30, -14), (-0.08, -4), (0.14, 6), (0.34, 16)):
            k.cyl(0.08, 0.46, (sx * 1.38 + tx, 2.38, 0.12), "#CBD5E1", rot=(76, 0, tz_a), r2=0.01, sides=6, bevel=0.0)
        # Hindlimb
        _loft_rings(f"Hindleg_{sx}", [
            (sx * 1.08, -1.55, 2.35, 0.56, 0.62, 0),
            (sx * 1.32, -1.15, 1.52, 0.42, 0.46, 0),
            (sx * 1.36, -1.72, 0.85, 0.28, 0.32, 0),
            (sx * 1.36, -1.35, 0.28, 0.32, 0.26, 0),
        ], armor_mat, k.root, smooth=True)
        k.box((0.92, 1.15, 0.28), (sx * 1.36, -1.12, 0.14), "#151B24", rough=0.4, bevel=0.07)
        for tx, tz_a in ((-0.32, -12), (-0.10, -3), (0.12, 5), (0.34, 14)):
            k.cyl(0.08, 0.46, (sx * 1.36 + tx, -0.45, 0.12), "#CBD5E1", rot=(76, 0, tz_a), r2=0.01, sides=6, bevel=0.0)

    # 3. Restraint collar around lower neck (removed cleanly when collared=False)
    if collared:
        k.torus(0.78, 0.16, (0, 2.40, 3.76), "#151B24", rot=(54, 0, 0), seg=22, ring=8, rough=0.35)
        k.box((0.66, 0.34, 0.48), (0, 2.95, 3.38), "#475569", rot=(54, 0, 0), bevel=0.05)
        k.box((0.32, 0.16, 0.26), (0, 3.12, 3.32), rune_red, rot=(54, 0, 0), emit=4.5, bevel=0.02)
        for sx in (-1, 1):
            k.box((0.14, 0.28, 0.22), (sx * 0.78, 2.40, 3.76), rune_red, rot=(54, 0, 0), emit=4.0, bevel=0.02)
            k.cyl(0.11, 0.34, (sx * 0.92, 2.42, 3.85), "#94A3B8", rot=(0, sx * 75, 0), r2=0.01, sides=6, bevel=0.0)

    # 4. Sculpted predatory dragon skull + flared snout + lower jaw + 10 fangs + curved segmented horns
    _loft_rings("DragonSkull", [
        (0.0, 3.30, 4.92, 0.78, 0.56, 4),   # occiput crest
        (0.0, 3.95, 4.98, 0.74, 0.52, 0),   # orbital temple
        (0.0, 4.72, 4.86, 0.52, 0.38, -6),  # nasal bridge
        (0.0, 5.42, 4.74, 0.36, 0.26, -12), # flared snout tip
    ], armor_mat, k.root, smooth=True)
    # Sculpted roaring lower jaw
    _loft_rings("DragonJaw", [
        (0.0, 3.65, 4.46, 0.62, 0.22, -14),
        (0.0, 4.55, 4.24, 0.46, 0.18, -18),
        (0.0, 5.28, 4.02, 0.28, 0.14, -22),
    ], dark_mat, k.root, smooth=True)
    # Nasal horn & flared cheek fins
    k.cyl(0.14, 0.45, (0, 5.18, 5.10), "#94A3B8", rot=(-40, 0, 0), r2=0.01, sides=6, bevel=0.0)
    # Blazing sapphire dragonfire breath core + outer plasma sheath (controlled bloom!)
    k.sphere(0.36, (0, 4.52, 4.52), fire_hex, scale=(0.9, 1.45, 0.72), emit=4.8 if fire else 3.2)
    if fire:
        k.cyl(0.42, 2.30, (0, 6.20, 4.35), "#2563EB", rot=(-78, 0, 0), r2=0.14, sides=10, emit=3.8, bevel=0.0)
        k.cyl(0.24, 3.20, (0, 6.72, 4.22), "#38BDF8", rot=(-78, 0, 0), r2=0.03, sides=8, emit=5.2, bevel=0.0)
        k.sphere(0.42, (0, 5.28, 4.48), "#93C5FD", scale=(0.82, 1.25, 0.72), emit=4.5)
    for sx in (-1, 1):
        # Cheek / ear armor fins
        k.box((0.18, 0.85, 0.32), (sx * 0.78, 3.45, 4.82), "#475569", rot=(12, sx * -14, sx * -24), bevel=0.04)
        # Upper & lower sharp ivory fangs
        for fy, fz, l_f, rx_f in ((5.22, 4.52, 0.30, 178), (4.86, 4.56, 0.24, 175), (4.50, 4.60, 0.20, 175),
                                  (5.12, 4.18, 0.22, 12), (4.76, 4.28, 0.18, 12)):
            k.cyl(0.065, l_f, (sx * 0.34, fy, fz), "#F1F5F9", rot=(rx_f, 0, 0), r2=0.008, sides=6, bevel=0.0)
        # Fierce recessed glowing ice-blue eyes & heavy armored orbital brow
        k.box((0.28, 0.44, 0.20), (sx * 0.62, 4.15, 5.06), eye_hex, rot=(0, sx * 14, sx * -18), emit=5.4, bevel=0.03)
        k.box((0.46, 0.72, 0.18), (sx * 0.64, 4.10, 5.24), "#151B24", rot=(8, sx * -18, sx * -12), bevel=0.04)
        # Smooth bmesh swept segmented dragon horns arcing gracefully backwards
        _loft_rings(f"DragonHorn_{sx}", [
            (sx * 0.48, 3.55, 5.38, 0.22, 0.20, -25),
            (sx * 0.68, 3.00, 5.78, 0.17, 0.16, -42),
            (sx * 0.90, 2.35, 6.12, 0.11, 0.10, -56),
            (sx * 1.12, 1.65, 6.32, 0.03, 0.03, -64),
        ], dark_mat, k.root, smooth=True)

    # 5. Articulated 4-fingered bat wings on bugwing_L / bugwing_R pivots with true scalloped membranes
    for sx, nm in ((-1, "L"), (1, "R")):
        piv = bpy.data.objects.new("bugwing_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * 0.95, 0.85, 3.15)
        piv["side"] = sx
        elbow = (sx * 2.15, 0.65, 0.85)
        wrist = (sx * 3.65, 0.95, 1.65)
        # Tapered arm bone struts + elbow claw spur
        arm_ob = _loft_rings(f"WingArm_{nm}", [
            (0.0, 0.0, 0.0, 0.24, 0.22, 0),
            (*elbow, 0.20, 0.18, 0),
            (*wrist, 0.16, 0.15, 0),
        ], armor_mat, piv, smooth=True)
        spur = k.cyl(0.11, 0.55, (wrist[0], wrist[1] + 0.25, wrist[2] + 0.15), "#CBD5E1",
                     rot=(68, 0, sx * -20), r2=0.01, sides=6, bevel=0.0)
        spur.parent = piv
        spur.location = (wrist[0], wrist[1] + 0.25, wrist[2] + 0.15)
        # 4 diverging slender finger bones & scalloped bat-wing membrane web
        tips = [
            (sx * 7.20, 0.45, 2.25),
            (sx * 6.55, -1.25, 1.45),
            (sx * 5.10, -2.55, 0.55),
            (sx * 3.25, -3.10, -0.35),
        ]
        for fi, tip in enumerate(tips):
            _loft_rings(f"WingFinger_{nm}_{fi}", [
                (*wrist, 0.09, 0.09, 0),
                (0.5 * (wrist[0] + tip[0]), 0.5 * (wrist[1] + tip[1]), 0.5 * (wrist[2] + tip[2]), 0.06, 0.06, 0),
                (*tip, 0.025, 0.025, 0),
            ], dark_mat, piv, smooth=True)
        _wing_membrane(f"WingWeb_{nm}", [(0.0, 0.0, 0.0), elbow, wrist], tips, wing_mat, piv)



def build(style_spec, loc=(0, 0, 0), yaw=0.0, scale=1.0):
    style, _, arg = str(style_spec).partition(":")
    k = proplib.Kit("bug_" + style)
    if style == "beetle":
        beetle(k, cap=arg or None)
    elif style == "ladybug":
        ladybug(k, sash=(arg == "sash"))
    elif style == "firefly":
        firefly(k)
    elif style == "cootie":
        cootie(k)
    elif style == "queen":
        queen(k)
    elif style == "dog":
        dog(k)
    elif style == "gatekeeper":                      # "gatekeeper", "gatekeeper:reach", "gatekeeper:wide:red"
        opts = arg.split(":") if arg else []
        gatekeeper(k, pose=next((o for o in opts if o in ("down", "reach", "wide")), "down"), red="red" in opts)
    elif style == "iron_dragon":                       # "iron_dragon", "iron_dragon:free", "iron_dragon:fire"
        opts = arg.split(":") if arg else []
        iron_dragon(k, collared=("free" not in opts), fire=("fire" in opts))
    else:
        raise ValueError("unknown creature style %r" % style_spec)
    k.root.location = loc
    k.root.rotation_euler = (0, 0, math.radians(yaw))
    k.root.scale = (scale, scale, scale)
    return k.root


def is_bug(style_spec):
    return str(style_spec).partition(":")[0] in STYLES
