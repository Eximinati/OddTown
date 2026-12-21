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
    if style in ("dress", "tunic") and hem > -1.0:
        hem = -1.25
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
    if sl.get("rolled"):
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
    sh = cfg["shoes"]
    kind = sh["kind"]
    colors = (sh["upper"], sh.get("trim", shade(sh["upper"], 1.2)), sh.get("accent", shade(sh["upper"], .8)),
              sh.get("sole", "#2A2422"))
    W._shoe(g, {"boot": "nora", "sneaker": "kai", "dress": "vance", "flat": "vance"}[kind], side,
            custom=dict(colors=colors, kind=kind))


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
