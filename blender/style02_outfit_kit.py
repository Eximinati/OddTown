"""Data-driven Style 02 outfits (Phase 3B): one JSON configuration per outfit, built from the wardrobe's own garment
primitives, so a new look is a file in assets/style02/outfit_configs/<id>.json instead of a hand-written builder.

Same contract as style02_wardrobe.build: {part: [primary, extras...]} in R6 part-local coordinates (origin = the part
box centre, +Y forward, +Z up). Torso box x -1..1, y -0.5..0.5, z -1..1; each limb box x -0.5..0.5, z -1..1.
R6-10joint bodies cut each limb at z = 0 (blender/style02_cast.split_limbs), so sleeves and trousers are built whole.

Schema (every key optional unless marked):
    torso: {style* "jacket_open"|"sweater"|"dress"|"tunic", color*, family, inner (colour of the shirt seen at the
            front opening), neck "crew"|"collar"|"turtle"|"henley"|"vneck"|"cowl", neck_color, length (hem z, default
            -0.95; below -1 a longline drop front and back), flare (extra hem width), trim (edge colour),
            buttons {color, count, side}, pockets bool, lapel bool}
    belt: {color*, buckle, z}             sash: {color*, z, bow bool}
    scarf: {color*, stripe, tail "left"|"right"}
    capelet: {color*, trim, hood bool, length}
    brooch: {color*, z, x}                pocket_square: {color*}
    sleeves: {color*, family, cuff, rolled bool, puff bool, width}
    legs: {color*, family, hem, kind "trousers"|"leggings"|"bare" (the skin shows, for dresses)}
    shoes: {kind* "boot"|"sneaker"|"dress"|"flat", upper*, trim, accent, sole}
Iteration 2 (each outfit gets its own geometry, not a recolour):
    under_hem: {color*, drop}             a knit layer showing below a short jacket
    shirt_collar: {color*}                collar points worn over a crew or knit neck (layered collars)
    flap_pockets: {color, button}         chest pockets with buttoned flaps
    stitching: {color*}                   top-stitching along front edges, hems, pockets and shoulder seams
    embroidery: {color*, where [hem|front|cloak|tails|skirt|cuffs], motif "vine"|"leaf"}
    tails: {color*, trim, length, flare}  coat skirts built on each THIGH, so they move with the legs
    skirt: {color*, trim, length, flare, pleats}   a skirt built per leg in the same way (stays above the knee cut)
    cloak: {color*, lining, length, hood bool, clasp, trim}   a back cloak that clears a walking leg
    corset: {color*, lace}                a laced waist belt
    pendant: {kind* "key"|"leaf", color*, cord}
    lantern: {color*, glass, side}        a small lantern on the belt
    pauldron: {color*, trim, side}        a layered leather shoulder guard on one arm
    bracers: {color*, lace}               forearm guards on both arms
    wrist_cuff: {color*, stud, side}      a leather cuff on one wrist
    sleeves.short bool                    short (puff) sleeves with bare forearms
"""
import json
import math
from pathlib import Path

import bpy

import style02_wardrobe as W
from style02_materials import ROOT, token_mat

OUTFIT_DIR = Path(ROOT) / "assets" / "style02" / "outfit_configs"


def config_path(outfit_id):
    return OUTFIT_DIR / (outfit_id + ".json")


def exists(outfit_id):
    return config_path(outfit_id).is_file()


def load(outfit_id):
    with open(config_path(outfit_id), encoding="utf-8") as f:
        cfg = json.load(f)
    if cfg.get("id") != outfit_id:
        raise ValueError("%s: id %r does not match its file name" % (outfit_id, cfg.get("id")))
    return cfg


# ------------------------------------------------------------------ materials

def fabric(label, family, color, weave=0.18):
    """A token material with a fine procedural weave (bump + a little tone), so large panels never look like plastic."""
    name = "Outfit / %s / %s / %s" % (label, family, color)
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = token_mat(name, family, color)
    if family in ("cotton", "denim", "leather") and weave:
        nt = mat.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 90.0 if family != "leather" else 30.0
        noise.inputs["Detail"].default_value = 6.0
        nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = weave if family != "leather" else weave * 0.5
        bump.inputs["Distance"].default_value = 0.004
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        base = bsdf.inputs["Base Color"].default_value[:]
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (*(c * 0.9 for c in base[:3]), 1)
        ramp.color_ramp.elements[1].color = (*(min(1.0, c * 1.06) for c in base[:3]), 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs[0])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def flat(label, family, color):
    return W._flat(label, family, color)


def shade(hex_color, k):
    h = hex_color.lstrip("#")
    return "#" + "".join("%02X" % max(0, min(255, round(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4))


def _lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _path_points(path, step):
    """Points every `step` along a polyline, with the local direction."""
    out = []
    for a, b in zip(path, path[1:]):
        d = math.dist(a, b)
        n = max(1, int(d / step))
        for k in range(n):
            out.append((_lerp(a, b, k / n), tuple((b[i] - a[i]) / (d or 1) for i in range(3))))
    return out


def stitch(g, label, path, mat, normal=(0, 1, 0), step=.055, dash=.032, w=.011, lift=.004):
    """Top-stitching: many short dashes along a path, all in ONE mesh (one object, no extra draw calls)."""
    verts, faces = [], []
    nx, ny, nz = normal
    for p, d in _path_points(path, step):
        # side vector = d x normal
        sx, sy, sz = d[1] * nz - d[2] * ny, d[2] * nx - d[0] * nz, d[0] * ny - d[1] * nx
        c = (p[0] + nx * lift, p[1] + ny * lift, p[2] + nz * lift)
        q = [(c[0] + d[0] * a * dash / 2 + sx * b * w / 2 + nx * h, c[1] + d[1] * a * dash / 2 + sy * b * w / 2 + ny * h,
              c[2] + d[2] * a * dash / 2 + sz * b * w / 2 + nz * h) for h in (0, .006) for a, b in
             ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        i = len(verts)
        verts += q
        faces += [(i + 4, i + 5, i + 6, i + 7), (i, i + 1, i + 5, i + 4), (i + 1, i + 2, i + 6, i + 5),
                  (i + 2, i + 3, i + 7, i + 6), (i + 3, i, i + 4, i + 7)]
    if verts:
        g.mesh(label, verts, faces, mat)


def leaves(g, label, items, mat, normal=(0, 1, 0), depth=.008):
    """Small embroidered leaves (centre, angle in the face plane, length) as ONE mesh."""
    verts, faces = [], []
    nx, ny, nz = normal
    # face-plane axes
    ux, uy, uz = (1, 0, 0) if abs(nx) < .9 else (0, 1, 0)
    vx, vy, vz = ny * uz - nz * uy, nz * ux - nx * uz, nx * uy - ny * ux
    for (cx, cy, cz), ang, length in items:
        ca, sa = math.cos(ang), math.sin(ang)
        dx, dy, dz = ux * ca + vx * sa, uy * ca + vy * sa, uz * ca + vz * sa
        px, py, pz = -ux * sa + vx * ca, -uy * sa + vy * ca, -uz * sa + vz * ca
        outline = [(0, 0), (.45, .32), (1, 0), (.45, -.32)]
        i = len(verts)
        for h in (0, depth):
            for a, b in outline:
                verts.append((cx + (dx * a + px * b * .7) * length + nx * h, cy + (dy * a + py * b * .7) * length + ny * h,
                              cz + (dz * a + pz * b * .7) * length + nz * h))
        faces += [(i + 4, i + 5, i + 6, i + 7), (i + 3, i + 2, i + 1, i)] + [
            (i + k, i + (k + 1) % 4, i + 4 + (k + 1) % 4, i + 4 + k) for k in range(4)]
    if verts:
        g.mesh(label, verts, faces, mat)


def vine(g, label, path, mat, normal=(0, 1, 0), every=.16, size=.07, motif="vine"):
    """Embroidered vine: a thin thread along the path with leaves alternating either side."""
    if motif == "vine":
        g.tube(label + " thread", path, .009, mat, wide=1.4, sides=6)
    items = []
    for k, (p, d) in enumerate(_path_points(path, every)):
        side = 1 if k % 2 else -1
        base = math.atan2(d[2], d[0] if abs(normal[0]) < .9 else d[1])
        items.append((p, base + side * .9, size))
    leaves(g, label + " leaves", items, mat, normal)


# ------------------------------------------------------------------ torso

def _body_rows(hem, flare=0.0, width=1.0):
    """Loft rows (z, x, back, front, radius) from the hem up to the shoulders."""
    rows = []
    if hem < -1.0:                                  # a skirt or coat flare below the hips
        rows += [(hem, (0.97 + flare) * width, -0.50 - flare * 0.5, 0.53 + flare * 0.6, 0.10),
                 ((hem - 1.0) / 2, (0.965 + flare * 0.6) * width, -0.50 - flare * 0.3, 0.53 + flare * 0.35, 0.10),
                 (-1.0, 0.95 * width, -0.49, 0.51, 0.09)]
    else:
        rows.append((hem, 0.94 * width, -0.48, 0.50, 0.09))
    rows += [(-0.86, 0.985 * width, -0.505, 0.53, 0.105), (-0.40, 0.975 * width, -0.505, 0.525, 0.115),
             (0.10, 0.965 * width, -0.50, 0.52, 0.12), (0.62, 0.99 * width, -0.51, 0.53, 0.115),
             (0.90, 0.985 * width, -0.48, 0.49, 0.11), (1.0, 0.90 * width, -0.42, 0.425, 0.10)]
    return [r for i, r in enumerate(rows) if i == 0 or r[0] > rows[i - 1][0] + 1e-6]


def _neckline(g, kind, mat, inner):
    if kind == "turtle":
        W._neck(g, "turtleneck", mat, .90, 1.12, .52, .53, .02, ribs=48)
    elif kind == "cowl":
        W._neck(g, "soft cowl", mat, .88, 1.08, .56, .56, .07)
        g.tube("cowl fold", [(-.42, .50, .98), (-.2, .60, .93), (0, .62, .92), (.2, .60, .93), (.42, .50, .98)],
               .045, mat)
    elif kind == "collar":
        W._neck(g, "collar band", mat, .90, 1.07, .50, .455, .045)
        for s in (-1, 1):
            g.plate("collar point", [(s * .10, .585, .90), (s * .22, .50, 1.075), (s * .40, .49, 1.03),
                                     (s * .37, .565, .875), (s * .22, .59, .71)], .026, mat, .008)
    elif kind == "henley":
        W._neck(g, "henley rib", mat, .90, 1.06, .52, .47, .06, ribs=40)
        g.box("henley placket", (0, .53, .74), (.14, .03, .34), mat, .01)
        for z in (.84, .72, .60):
            W._button(g, "henley button", 0.0, .55, z, .022, flat("Henley button", "ceramic", "#D9CDB8"), mat)
    elif kind == "vneck":
        W._neck(g, "v neckline", mat, .90, 1.04, .52, .47, .20)
    else:
        W._neck(g, "crew rib", mat, .90, 1.06, .52, .47, .05, ribs=40)


def _open_front(g, t, body_mat, trim_mat, inner_mat, hem):
    """Jacket or coat opening: inner layer panel, lapels or bands, buttons, pockets and a longline drop."""
    g.insert("inner layer front", [(min(-.95, hem + .05), .20, .545), (-.40, .20, .55), (.20, .22, .545),
                                   (.60, .27, .543), (.85, .33, .54), (.996, .34, .46)], inner_mat)
    for s in (-1, 1):
        if t.get("lapel", True):
            g.plate("notched lapel", [(s * .42, .44, .98), (s * .30, .56, .62), (s * .17, .575, .18),
                                      (s * .30, .565, .30), (s * .58, .54, .55), (s * .52, .51, .80)],
                    .03, trim_mat, .012)
        g.tube("front edge", [(s * .45, .43, 1.0), (s * .32, .55, .62), (s * .20, .57, .18), (s * .21, .565, -.40),
                              (s * .23, .56, max(hem + .04, -.94))], .022, trim_mat, wide=1.6)
        if t.get("pockets", True):
            pocket = [(s * .44, .552, -.40), (s * .80, .54, -.38), (s * .80, .535, -.72), (s * .76, .55, -.77),
                      (s * .48, .56, -.78), (s * .44, .555, -.72)]
            g.plate("patch pocket", pocket, .03, body_mat, .012)
            g.tube("pocket edge", pocket[:2], .014, trim_mat, wide=1.2)
    b = t.get("buttons")
    if b:
        mat = flat("Button " + b["color"], "ceramic", b["color"])
        n = int(b.get("count", 3))
        for i in range(n):
            z = .10 - i * (.95 / max(1, n - 1) if n > 1 else 0)
            W._button(g, "front button", b.get("side", 1) * .27, .585, z, .034, mat, body_mat)
    if hem < -1.0:                                  # coat tails front and back
        for s in (-1, 1):
            g.plate("front drop", [(s * .22, .53, -.90), (s * .94, .50, -.88), (s * .99, .48, hem + .08),
                                   (s * .88, .51, hem), (s * .30, .54, hem + .02)], .028, body_mat, .014)
            g.tube("front drop edge", [(s * .23, .56, -.92), (s * .30, .565, hem + .03)], .02, trim_mat, wide=1.4)
        g.plate("back drop", [(-.95, -.50, -.88), (-.99, -.51, hem + .08), (-.6, -.54, hem), (.6, -.54, hem),
                              (.99, -.51, hem + .08), (.95, -.50, -.88)], .026, body_mat, .014)
        g.tube("back vent", [(0, -.56, -.90), (0, -.565, hem + .02)], .012, trim_mat)


def build_torso(g, cfg):
    t = cfg["torso"]
    family = t.get("family", "cotton")
    body = fabric("torso", family, t["color"])
    trim = fabric("trim", family, t.get("trim", shade(t["color"], 0.82)))
    inner = fabric("inner", "cotton", t.get("inner", "#EFE6D6"))
    style = t.get("style", "sweater")
    hem = float(t.get("length", -0.95))
    if style in ("dress", "tunic") and hem > -1.0 and not cfg.get("skirt"):
        hem = -1.25                                 # iteration 1 rigid hem; iteration 2 dresses use a per-thigh skirt
    g.loft("garment body", _body_rows(hem, float(t.get("flare", 0.0))), body, (2, 1, 2))
    neck_mat = fabric("neck", "cotton", t.get("neck_color", t.get("inner", t["color"])))
    _neckline(g, t.get("neck", "crew"), neck_mat if style in ("jacket_open", "tunic") else
              fabric("neck", family, t.get("neck_color", t["color"])), inner)
    if style == "jacket_open":
        _open_front(g, t, body, trim, inner, hem)
    elif style == "tunic":
        for s in (-1, 1):
            g.tube("tunic opening", [(s * .05, .55, .92), (s * .10, .56, .40), (s * .10, .55, -.30)], .02, trim)
        g.insert("tunic inner", [(-.32, .04, .55), (.30, .06, .55), (.70, .10, .545), (.95, .12, .52)], inner)
        if hem < -1.0:
            for s in (-1, 1):
                g.tube("tunic side slit", [(s * .99, .0, -0.95), (s * 1.0, .0, hem + .02)], .016, trim)
    elif style == "dress":
        g.tube("waist seam", [(x * .97, .535, -.42) for x in (-1, -.5, 0, .5, 1)], .012, trim)
        for s in (-1, 1):
            g.tube("bodice dart", [(s * .45, .53, -.40), (s * .40, .545, .30)], .007, trim)
    if hem > -1.0 and style == "sweater":
        g.ring_band("ribbed hem", [(hem, .95, -.49, .51, .09), (hem + .03, .985, -.515, .535, .10),
                                   (hem + .13, .985, -.52, .54, .10), (hem + .15, .965, -.50, .52, .09)],
                    W._rib("hem " + t["color"], shade(t["color"], .9)), ribs=72)
    else:
        g.tube("hem binding", [(x, y, hem + .01) for x, y in ((-.92, .53), (0, .55), (.92, .53))], .016, trim)
    _extras(g, cfg, hem)
    _extras2(g, cfg, hem, style, body, trim)


def _extras(g, cfg, hem):
    belt = cfg.get("belt")
    if belt:
        z = float(belt.get("z", -0.62))
        leather = fabric("belt", "leather", belt["color"])
        g.ring_band("belt", [(z - .07, .985, -.515, .535, .10), (z - .05, 1.005, -.53, .55, .10),
                             (z + .05, 1.005, -.53, .55, .10), (z + .07, .985, -.515, .535, .10)], leather)
        metal = flat("Buckle " + belt.get("buckle", "#C9A35B"), "brushed_metal", belt.get("buckle", "#C9A35B"))
        g.tube("buckle", [(-.08, .562, z - .06), (-.08, .562, z + .06), (.08, .562, z + .06), (.08, .562, z - .06)],
               .012, metal, cyclic=True, smooth=False)
        if belt.get("pouches"):
            for x in (-.62, .62):
                g.box("belt pouch", (x, .60, z - .16), (.26, .12, .24), leather, .03)
    sash = cfg.get("sash")
    if sash:
        z = float(sash.get("z", -0.40))
        cloth = fabric("sash", "cotton", sash["color"])
        g.ring_band("sash", [(z - .09, .985, -.515, .54, .10), (z - .07, 1.0, -.525, .55, .10),
                             (z + .07, 1.0, -.525, .55, .10), (z + .09, .985, -.515, .54, .10)], cloth)
        if sash.get("bow", True):
            for s in (-1, 1):
                g.plate("bow loop", [(s * .04, .58, z + .02), (s * .26, .60, z + .14), (s * .30, .60, z - .06),
                                     (s * .06, .58, z - .03)], .04, cloth, .02)
            g.box("bow knot", (0, .60, z), (.10, .07, .12), cloth, .02)
            for s in (-1, 1):
                g.plate("bow tail", [(s * .03, .58, z - .05), (s * .14, .58, z - .40), (s * .22, .575, z - .38),
                                     (s * .08, .58, z - .04)], .025, cloth, .01)
    scarf = cfg.get("scarf")
    if scarf:
        cloth = fabric("scarf", "cotton", scarf["color"], weave=0.3)
        g.ring_band("scarf wrap", [(.86, .60, -.56, .58, .22), (.92, .68, -.62, .66, .26), (1.06, .66, -.60, .64, .26),
                                   (1.12, .58, -.53, .57, .22)], cloth)
        s = -1 if scarf.get("tail", "left") == "left" else 1
        tail = [(s * .30, .64, .98), (s * .52, .64, .96), (s * .58, .62, .30), (s * .54, .62, -.22),
                (s * .30, .64, -.20), (s * .28, .655, .40)]
        g.plate("scarf tail", tail, .05, cloth, .02)
        if scarf.get("stripe"):
            stripe = fabric("scarf stripe", "cotton", scarf["stripe"])
            for z in (-.05, -.12):
                g.tube("scarf stripe", [(s * .30, .66, z), (s * .55, .64, z)], .014, stripe, wide=1.6)
        fringe = fabric("scarf fringe", "cotton", shade(scarf["color"], .85))
        for i in range(6):
            x = s * (.31 + i * .045)
            g.tube("fringe", [(x, .64, -.20), (x, .64, -.30)], .012, fringe, smooth=False)
    cape = cfg.get("capelet")
    if cape:                                        # a shoulder mantle: open at the front, inside the torso's width
        cloth = fabric("capelet", "cotton", cape["color"])
        trim = fabric("capelet trim", "cotton", cape.get("trim", shade(cape["color"], 1.25)))
        low = float(cape.get("length", 0.10))
        g.ring_band("mantle yoke", [(.80, 1.02, -.56, .58, .24), (.92, .96, -.55, .57, .24), (1.04, .70, -.50, .54, .20),
                                    (1.10, .56, -.46, .50, .16)], cloth)
        g.plate("mantle back", [(-1.05, -.60, .86), (-1.07, -.62, low + .06), (-.6, -.64, low - .04), (.6, -.64, low - .04),
                                (1.07, -.62, low + .06), (1.05, -.60, .86)], .03, cloth, .015)
        g.tube("mantle back trim", [(-1.06, -.64, low + .06), (-.6, -.665, low - .03), (.6, -.665, low - .03),
                                    (1.06, -.64, low + .06)], .02, trim, wide=1.5)
        for s in (-1, 1):
            front = [(s * .34, .60, .90), (s * 1.05, .58, .86), (s * 1.07, .60, low + .06), (s * .80, .62, low - .02),
                     (s * .44, .62, low + .10)]
            g.plate("mantle front", front, .03, cloth, .015)
            g.tube("mantle front trim", [front[0], front[4], front[3], front[2]], .02, trim, wide=1.4)
            g.box("mantle side", (s * 1.03, 0.0, (low + .86) / 2), (.06, 1.2, .86 - low), cloth, .02)
        if cape.get("hood"):
            g.loft("folded hood", [(.55, .62, -.74, -.42, .14), (.80, .66, -.76, -.38, .16), (1.0, .56, -.68, -.32, .14),
                                   (1.10, .40, -.58, -.32, .10)], cloth)
        clasp = flat("Clasp " + cape.get("clasp", "#C9A35B"), "brushed_metal", cape.get("clasp", "#C9A35B"))
        g.tube("mantle cord", [(-.34, .62, .90), (0, .64, .80), (.34, .62, .90)], .015, trim)
        g.box("mantle clasp", (0, .655, .80), (.12, .05, .12), clasp, .025)
    br = cfg.get("brooch")
    if br:
        gem = flat("Brooch " + br["color"], "ceramic", br["color"])
        x, z = float(br.get("x", .48)), float(br.get("z", .50))
        g.tube("brooch", [(x + .07 * math.cos(a), .60, z + .07 * math.sin(a)) for a in
                          (i * math.pi / 4 for i in range(8))], .022, gem, cyclic=True, smooth=False)
        g.box("brooch centre", (x, .615, z), (.07, .03, .07), gem, .02)
    sq = cfg.get("pocket_square")
    if sq:
        silk = fabric("pocket square", "cotton", sq["color"], weave=0.05)
        g.plate("pocket square", [(.40, .575, .42), (.50, .585, .55), (.58, .58, .46), (.66, .585, .56),
                                  (.72, .575, .42)], .02, silk, .01)


def _extras2(g, cfg, hem, style, body, trim):
    t = cfg["torso"]
    uh = cfg.get("under_hem")
    if uh:                                          # the knit underneath, longer than the jacket
        knit = W._rib("under " + uh["color"], uh["color"])
        low = hem - float(uh.get("drop", .14))
        g.ring_band("under layer hem", [(low, .95, -.49, .51, .09), (low + .02, .975, -.505, .525, .10),
                                        (hem + .06, .975, -.505, .525, .10), (hem + .08, .95, -.49, .51, .09)],
                    knit, ribs=64)
    sc = cfg.get("shirt_collar")
    if sc:
        cloth = fabric("shirt collar", "cotton", sc["color"], weave=.06)
        for s_ in (-1, 1):
            g.plate("shirt collar point", [(s_ * .06, .60, .99), (s_ * .30, .585, 1.04), (s_ * .34, .60, .86),
                                           (s_ * .14, .615, .78)], .022, cloth, .008)
    fp = cfg.get("flap_pockets")
    if fp:
        mat = fabric("pocket", t.get("family", "cotton"), fp.get("color", t["color"]))
        btn = flat("Pocket button " + fp.get("button", "#C9A35B"), "ceramic", fp.get("button", "#C9A35B"))
        for s_ in (-1, 1):
            x0 = s_ * .62
            g.plate("chest pocket", [(x0 - .17, .545, .52), (x0 + .17, .545, .52), (x0 + .17, .54, .18),
                                     (x0 - .17, .54, .18)], .022, mat, .008)
            g.plate("pocket flap", [(x0 - .19, .57, .56), (x0 + .19, .57, .56), (x0 + .19, .575, .45),
                                    (x0, .58, .40), (x0 - .19, .575, .45)], .026, mat, .01)
            W._button(g, "pocket button", x0, .60, .45, .026, btn, mat)
    st = cfg.get("stitching")
    if st:
        thread = flat("Stitch " + st["color"], "cotton", st["color"])
        if style == "jacket_open":
            for s_ in (-1, 1):
                stitch(g, "front stitching", [(s_ * .40, .58, .96), (s_ * .29, .585, .60), (s_ * .245, .585, .18),
                                              (s_ * .255, .58, max(hem + .08, -.90))], thread)
        stitch(g, "hem stitching", [(-.93, .545, hem + .07), (.93, .545, hem + .07)], thread)
        stitch(g, "back hem stitching", [(.93, -.535, hem + .07), (-.93, -.535, hem + .07)], thread, normal=(0, -1, 0))
        for s_ in (-1, 1):
            stitch(g, "shoulder seam", [(s_ * .45, -.42, 1.005), (s_ * .95, -.05, 1.005), (s_ * .95, .40, 1.005)],
                   thread, normal=(0, 0, 1))
    em = cfg.get("embroidery")
    if em:
        thread = flat("Embroidery " + em["color"], "brushed_metal" if em.get("metal") else "cotton", em["color"])
        where = em.get("where", ["hem"])
        motif = em.get("motif", "vine")
        if "hem" in where:
            vine(g, "hem embroidery", [(-.90, .55, hem + .16), (-.3, .56, hem + .16), (.3, .56, hem + .16),
                                       (.90, .55, hem + .16)], thread, motif=motif)
            vine(g, "back hem embroidery", [(.90, -.545, hem + .16), (-.90, -.545, hem + .16)], thread,
                 normal=(0, -1, 0), motif=motif)
        if "front" in where:
            for s_ in (-1, 1):
                vine(g, "front embroidery", [(s_ * .36, .585, .80), (s_ * .27, .59, .40), (s_ * .27, .59, -.30),
                                             (s_ * .30, .585, max(hem + .12, -.85))], thread, motif=motif, every=.18)
        if "yoke" in where:
            vine(g, "yoke embroidery", [(-.80, .545, .70), (-.35, .56, .60), (.35, .56, .60), (.80, .545, .70)],
                 thread, motif=motif, every=.14, size=.06)
    co = cfg.get("corset")
    if co:
        leather = fabric("corset", "leather", co["color"])
        lace = flat("Corset lace " + co.get("lace", "#E8D9B5"), "cotton", co.get("lace", "#E8D9B5"))
        g.ring_band("corset", [(-.86, .99, -.52, .54, .10), (-.84, 1.01, -.535, .555, .11), (-.30, 1.01, -.535, .555, .11),
                               (-.27, .99, -.52, .54, .10)], leather)
        for k in range(5):
            z = -.80 + k * .11
            g.tube("corset lace", [(-.10, .565, z), (.10, .565, z + .08)], .009, lace, sides=6)
            g.tube("corset lace", [(.10, .565, z), (-.10, .565, z + .08)], .009, lace, sides=6)
        for s_ in (-1, 1):
            g.tube("corset edge", [(s_ * .12, .565, -.84), (s_ * .12, .565, -.29)], .014, lace)
    pd = cfg.get("pendant")
    if pd:
        cord = flat("Pendant cord " + pd.get("cord", "#3A2A20"), "leather", pd.get("cord", "#3A2A20"))
        metal = flat("Pendant " + pd["color"], "brushed_metal", pd["color"])
        g.tube("pendant cord", [(-.30, .50, 1.0), (-.20, .60, .70), (0, .625, .50), (.20, .60, .70), (.30, .50, 1.0)],
               .011, cord, sides=6)
        if pd["kind"] == "key":
            g.tube("key bow", [(.05 * math.cos(a), .64, .44 + .05 * math.sin(a)) for a in
                               (i * math.pi / 4 for i in range(8))], .014, metal, cyclic=True, smooth=False, sides=6)
            g.box("key shank", (0, .64, .28), (.03, .025, .22), metal, .008)
            g.box("key bit", (.035, .64, .20), (.05, .025, .06), metal, .006)
            g.box("key bit", (.03, .64, .25), (.035, .025, .03), metal, .006)
        else:
            leaves(g, "leaf pendant", [((0, .64, .47), -math.pi / 2, .17)], metal, depth=.02)
    ln = cfg.get("lantern")
    if ln:
        metal = flat("Lantern " + ln["color"], "brushed_metal", ln["color"])
        gname = "Lantern glass " + ln.get("glass", "#FFD98A")
        glass = bpy.data.materials.get(gname)
        if glass is None:
            glass = token_mat(gname, "ceramic", ln.get("glass", "#FFD98A"))
            bsdf = next(n for n in glass.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            key = "Emission Color" if "Emission Color" in bsdf.inputs else "Emission"
            bsdf.inputs[key].default_value = bsdf.inputs["Base Color"].default_value
            bsdf.inputs["Emission Strength"].default_value = 1.5
        x = ln.get("side", 1) * .80
        z = float(cfg.get("belt", {}).get("z", -.62)) - .30
        g.box("lantern glass", (x, .62, z), (.16, .14, .20), glass, .02)
        for dx in (-.08, .08):
            for dy in (-.07, .07):
                g.box("lantern frame", (x + dx, .62 + dy, z), (.025, .025, .24), metal, .005)
        g.box("lantern cap", (x, .62, z + .13), (.20, .18, .05), metal, .01)
        g.box("lantern base", (x, .62, z - .12), (.20, .18, .04), metal, .01)
        g.tube("lantern hook", [(x, .62, z + .15), (x, .62, z + .26), (x, .58, z + .30)], .012, metal, sides=6)
    ck = cfg.get("cloak")
    if ck:
        _cloak(g, ck)


def _cloak(g, ck):
    """A back cloak from the shoulders. Below the hips it stands well off the body, so a leg swinging back clears
    it (the torso part does not move with the legs)."""
    cloth = fabric("cloak", "cotton", ck["color"], weave=.22)
    lining = fabric("cloak lining", "cotton", ck.get("lining", shade(ck["color"], .7)))
    trim = fabric("cloak trim", "cotton", ck.get("trim", shade(ck["color"], 1.3)))
    low = float(ck.get("length", -1.85))
    # rows of the back panel: (z, half width, y)
    rows = [(1.02, .98, -.53), (.70, 1.06, -.58), (0.0, 1.10, -.62), (-1.0, 1.16, -.72), (low, 1.24, -.98)]
    for k, (z, w, y) in enumerate(rows[:-1]):
        z2, w2, y2 = rows[k + 1]
        fold = [(-w, y, z), (-w * .5, y - .05, z), (0, y, z), (w * .5, y - .05, z), (w, y, z)]
        fold2 = [(-w2, y2, z2), (-w2 * .5, y2 - .08, z2), (0, y2, z2), (w2 * .5, y2 - .08, z2), (w2, y2, z2)]
        g.mesh("cloak panel", fold + fold2 + [(x, yy - .03, zz) for x, yy, zz in fold] +
               [(x, yy - .03, zz) for x, yy, zz in fold2],
               [(i, i + 1, i + 6, i + 5) for i in range(4)] + [(10 + i + 5, 10 + i + 6, 10 + i + 1, 10 + i)
                                                                for i in range(4)], cloth if k else cloth)
    # folds: soft vertical ridges down the back
    for x in (-.62, 0, .62):
        g.tube("cloak fold", [(x, -.60, .60), (x * 1.05, -.66, -.30), (x * 1.08, -.78, -1.10), (x * 1.1, -1.01, low + .04)],
               .03, cloth)
    g.tube("cloak hem", [(-1.24, -.99, low + .01), (-.62, -1.04, low), (0, -1.0, low), (.62, -1.04, low),
                         (1.24, -.99, low + .01)], .022, trim, wide=1.5)
    g.plate("cloak lining edge", [(-1.20, -.94, low + .05), (-1.13, -.70, -1.0), (-1.13, -.66, -.95),
                                  (-1.20, -.92, low + .10)], .02, lining, .006)
    # shoulder drape over each shoulder, into the clasp
    for s in (-1, 1):
        g.plate("cloak shoulder", [(s * .34, .52, 1.02), (s * 1.02, .40, 1.03), (s * 1.06, -.55, 1.03),
                                   (s * 1.06, -.58, .62), (s * 1.04, .45, .74), (s * .42, .58, .86)], .03, cloth, .012)
    clasp = flat("Cloak clasp " + ck.get("clasp", "#C9A35B"), "brushed_metal", ck.get("clasp", "#C9A35B"))
    for s in (-1, 1):
        g.tube("cloak clasp", [(s * .34 + .05 * math.cos(a), .62, .86 + .05 * math.sin(a)) for a in
                               (i * math.pi / 4 for i in range(8))], .016, clasp, cyclic=True, smooth=False, sides=6)
    g.tube("clasp chain", [(-.30, .63, .86), (0, .645, .80), (.30, .63, .86)], .01, clasp, sides=6)
    if ck.get("hood"):
        g.loft("cloak hood", [(.78, .70, -.80, -.42, .16), (1.0, .76, -.86, -.36, .20), (1.22, .62, -.76, -.30, .18),
                              (1.32, .40, -.60, -.34, .10)], cloth)
        g.tube("hood rim", [(-.66, -.40, .98), (-.70, -.34, 1.22), (0, -.32, 1.34), (.70, -.34, 1.22),
                            (.66, -.40, .98)], .03, trim)


# ------------------------------------------------------------------ limbs

def build_sleeve(g, cfg, side, skin):
    sl = cfg["sleeves"]
    mat = fabric("sleeve", sl.get("family", "cotton"), sl["color"])
    cuff = fabric("cuff", sl.get("family", "cotton"), sl.get("cuff", shade(sl["color"], .85)))

    def xs(out, inner):
        return (-inner, out) if side > 0 else (-out, inner)

    w = float(sl.get("width", 0.50))
    top = [(.30, xs(w, .48), -.50, .51, .11), (.79, xs(w + .02, .482), -.522, .525, .12),
           (.922, xs(w, .477), -.495, .495, .12), (1, xs(w - .06, .436), -.428, .431, .092)]
    if sl.get("puff"):
        top = [(.30, xs(w, .48), -.50, .51, .11), (.62, xs(w + .08, .52), -.57, .58, .16),
               (.90, xs(w + .06, .50), -.55, .56, .16), (1, xs(w - .02, .45), -.46, .46, .10)]
    if sl.get("short"):
        low = .24
        g.loft("sleeve", [(low, xs(w + .02, .48), -.50, .51, .11)] + top, mat, (.98, .98, .8))
        g.ring_band("sleeve band", [(low - .05, xs(w + .02, .48), -.50, .51, .10), (low - .03, xs(w + .04, .49), -.52, .53, .11),
                                    (low + .04, xs(w + .04, .49), -.52, .53, .11), (low + .06, xs(w + .02, .48), -.50, .51, .10)], cuff)
        g.loft("forearm", [(-.98, xs(.40, .40), -.40, .41, .08), (-.56, xs(.41, .41), -.415, .42, .08),
                           (low + .02, xs(.44, .44), -.44, .45, .08)], skin)
    elif sl.get("rolled"):
        low = -0.28
        g.loft("sleeve", [(low, xs(w - .01, .46), -.47, .48, .10), (-.05, xs(w, .47), -.49, .50, .10),
                          (.03, xs(w + .01, .474), -.50, .505, .103)] + top, mat, (.98, .98, 1.3))
        g.ring_band("rolled cuff", [(low - .05, xs(w + .01, .47), -.48, .49, .09), (low - .02, xs(w + .03, .48), -.50, .51, .10),
                                    (low + .12, xs(w + .03, .48), -.50, .51, .10), (low + .14, xs(w + .01, .47), -.485, .495, .09)], cuff)
        g.loft("forearm", [(-.98, xs(.40, .40), -.40, .41, .08), (-.56, xs(.41, .41), -.415, .42, .08),
                           (low + .02, xs(.42, .42), -.42, .43, .08)], skin)
    else:
        g.loft("sleeve", [(-.57, xs(w - .06, .41), -.40, .41, .071), (-.46, xs(w - .03, .447), -.443, .449, .081),
                          (-.22, xs(w - .01, .467), -.479, .485, .095), (.03, xs(w, .474), -.501, .505, .103)] + top,
               mat, (.98, .98, 1.57))
        g.ring_band("cuff", [(-.574, xs(w - .05, .416), -.433, .435, .069), (-.552, xs(w - .02, .451), -.457, .464, .077),
                             (-.427, xs(w - .01, .456), -.461, .47, .084), (-.407, xs(w - .04, .438), -.432, .445, .079)],
                    cuff)
    g.loft("hand", [(-1, xs(.365, .369), -.36, .368, .078), (-.961, xs(.408, .411), -.41, .417, .079),
                    (-.598, xs(.410, .412), -.417, .427, .082), (-.55, xs(.385, .39), -.398, .402, .08)], skin)
    _limb_extras(g, cfg, side, w)


def _limb_extras(g, cfg, side, w):
    def xs(out, inner):
        return (-inner, out) if side > 0 else (-out, inner)
    br = cfg.get("bracers")
    if br:
        leather = fabric("bracer", "leather", br["color"])
        g.ring_band("bracer", [(-.56, xs(w - .02, .45), -.47, .48, .09), (-.54, xs(w + .02, .47), -.50, .51, .10),
                               (-.14, xs(w + .03, .48), -.51, .52, .10), (-.12, xs(w - .01, .46), -.48, .49, .09)], leather)
        lace = flat("Bracer lace " + br.get("lace", "#D8C29A"), "cotton", br.get("lace", "#D8C29A"))
        for k in range(3):
            z = -.48 + k * .12
            g.tube("bracer lace", [(-.12, .525, z), (.12, .525, z + .07)], .008, lace, sides=6)
            g.tube("bracer lace", [(.12, .525, z), (-.12, .525, z + .07)], .008, lace, sides=6)
    wc = cfg.get("wrist_cuff")
    if wc and wc.get("side", -1) == side:
        leather = fabric("wrist cuff", "leather", wc["color"])
        g.ring_band("wrist cuff", [(-.60, xs(.43, .43), -.44, .45, .08), (-.58, xs(.45, .45), -.46, .47, .09),
                                   (-.46, xs(.45, .45), -.46, .47, .09), (-.44, xs(.43, .43), -.44, .45, .08)], leather)
        stud = flat("Cuff stud " + wc.get("stud", "#C9A35B"), "brushed_metal", wc.get("stud", "#C9A35B"))
        for z in (-.55, -.49):
            g.box("cuff stud", (side * .30, .47, z), (.045, .03, .035), stud, .01)
    pa = cfg.get("pauldron")
    if pa and pa.get("side", -1) == side:
        leather = fabric("pauldron", "leather", pa["color"])
        trim = flat("Pauldron trim " + pa.get("trim", "#C9A35B"), "brushed_metal", pa.get("trim", "#C9A35B"))
        for k in range(3):
            top = 1.10 - k * .17
            g.ring_band("pauldron plate", [(top - .26, xs(w + .07 + .02 * k, .50), -.58 - .02 * k, .58 + .02 * k, .12),
                                           (top - .22, xs(w + .10 + .02 * k, .52), -.61 - .02 * k, .61 + .02 * k, .14),
                                           (top, xs(w + .06, .46), -.56, .56, .14),
                                           (top + .03, xs(w - .02, .40), -.48, .48, .10)], leather)
            g.tube("pauldron rim", [(side * (w + .10 + .02 * k), y, top - .24) for y in (-.6, 0, .6)], .014, trim,
                   sides=6)
    em = cfg.get("embroidery")
    if em and "cuffs" in em.get("where", []):
        thread = flat("Embroidery " + em["color"], "brushed_metal" if em.get("metal") else "cotton", em["color"])
        vine(g, "cuff embroidery", [(-.30, .535, -.40), (.30, .535, -.40)], thread, every=.12, size=.05,
             motif=em.get("motif", "vine"))


def build_leg(g, cfg, side, skin=None):
    lg = cfg["legs"]
    family = lg.get("family", "cotton")
    mat = skin if lg.get("kind") == "bare" and skin is not None else fabric("legs", family, lg["color"])
    x = lambda w: W._leg_x(w, side)
    slim = lg.get("kind") in ("leggings", "bare")
    bottom = -.60 if not slim else -.70
    ankle, knee, hip = (.44, .46, .49) if slim else (.47, .50, .507)
    rows = [(bottom, x(ankle - .026), -.371, .382, .065), (bottom + .052, x(ankle), -.411, .422, .069),
            (-.26, x(knee), -.442, .466, .082), (-.03, x(knee + .009), -.453, .479, .078),
            (.34, x(knee + .005), -.457, .452, .081), (.76, x(hip), -.473, .485, .082),
            (.947, x(hip), -.485, .484, .071), (1, x(hip - .018), -.450, .452, .062)]
    g.loft("trouser leg", rows, mat, (.98, .98, 1 - bottom))
    if lg.get("hem") and not slim:
        hem = fabric("hem", family, lg["hem"])
        g.ring_band("turned hem", [(bottom - .04, x(ankle - .015), -.406, .419, .060),
                                   (bottom - .021, x(ankle + .022), -.442, .453, .073),
                                   (bottom + .077, x(ankle + .019), -.447, .460, .072),
                                   (bottom + .099, x(ankle + .005), -.426, .438, .067)], hem)
    for key in ("tails", "skirt"):
        if cfg.get(key):
            _thigh_layer(g, cfg, cfg[key], side, key)
    sh = cfg["shoes"]
    kind = sh["kind"]
    colors = (sh["upper"], sh.get("trim", shade(sh["upper"], 1.2)), sh.get("accent", shade(sh["upper"], .8)),
              sh.get("sole", "#2A2422"))
    W._shoe(g, {"boot": "nora", "sneaker": "kai", "dress": "vance", "flat": "vance"}[kind], side,
            custom=dict(colors=colors, kind=kind))


def _thigh_layer(g, cfg, spec, side, key):
    """Coat tails or a skirt built on one thigh (leg z 1 .. length >= 0.02): it swings with the leg instead of the
    leg cutting through it, and stays above the knee cut so the shin never carries it."""
    family = spec.get("family", "cotton")
    cloth = fabric(key, family, spec["color"])
    trim = fabric(key + " trim", family, spec.get("trim", shade(spec["color"], .8)))
    low = max(.02, float(spec.get("length", .10)))
    fl = float(spec.get("flare", .06 if key == "tails" else .14))
    inner = .49 if key == "tails" else .56      # a skirt overlaps at the centre so standing legs show no split
    x = lambda out: W._leg_x(out, side, inward=inner)
    rows = [(low, x(.56 + fl), -.56 - fl * .8, .56 + fl * .8, .12), (low + .05, x(.56 + fl * .95), -.555 - fl * .75,
                                                                      .555 + fl * .75, .12),
            (.55, x(.56 + fl * .4), -.545 - fl * .3, .545 + fl * .3, .11), (1.0, x(.55), -.53, .53, .10)]
    g.loft(key + " panel", rows, cloth, (1.1, 1.1, 1 - low))
    g.ring_band(key + " hem band", [(low - .005, x(.565 + fl), -.565 - fl * .8, .565 + fl * .8, .12),
                                    (low + .05, x(.565 + fl * .95), -.56 - fl * .75, .56 + fl * .75, .12)], trim)
    if key == "tails":                              # the open front edge of the coat, on the inside of each thigh
        g.tube("tails front edge", [(-side * .40, .58, 1.0), (-side * .40, .56 + fl * .8 + .02, low + .02)], .018, trim,
               wide=1.4)
    for k in range(int(spec.get("pleats", 0))):
        xx = -side * .30 + side * k * .9 / max(1, int(spec.get("pleats", 0)) - 1)
        g.tube("pleat", [(xx, .55, .9), (xx * (1 + fl), .57 + fl * .8, low + .06)], .012, cloth, sides=6)
    em = cfg.get("embroidery")
    if em and key in em.get("where", []):
        thread = flat("Embroidery " + em["color"], "brushed_metal" if em.get("metal") else "cotton", em["color"])
        y = .565 + fl * .8
        vine(g, key + " embroidery", [(-side * .42, y, low + .12), (side * (.50 + fl), y, low + .12)], thread,
             every=.15, size=.06, motif=em.get("motif", "vine"))
        vine(g, key + " embroidery back", [(side * (.50 + fl), -y, low + .12), (-side * .42, -y, low + .12)], thread,
             normal=(0, -1, 0), every=.15, size=.06, motif=em.get("motif", "vine"))
    st = cfg.get("stitching")
    if st:
        stitch(g, key + " stitching", [(-side * .44, .565 + fl * .8, low + .07), (side * (.52 + fl), .565 + fl * .8,
                                                                                   low + .07)],
               flat("Stitch " + st["color"], "cotton", st["color"]))


def build(cfg, skin_hex, collection, name):
    skin = W._flat("Skin", "skin", skin_hex)
    torso = W.Garment(collection, "%s Torso" % name)
    build_torso(torso, cfg)
    parts = {"Torso": torso.objects}
    for label, side in (("Left", -1), ("Right", 1)):
        g = W.Garment(collection, "%s %s Arm" % (name, label))
        build_sleeve(g, cfg, side, skin)
        parts["%s Arm" % label] = g.objects
        g = W.Garment(collection, "%s %s Leg" % (name, label))
        build_leg(g, cfg, side, skin)
        parts["%s Leg" % label] = g.objects
    return parts
