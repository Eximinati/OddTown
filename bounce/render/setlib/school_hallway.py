"""Style 02 Oakridge School Hallway: hero locker bank (open Kai #104 & Marcus #112 shelves), notice board, arches, benches."""
import math
import bpy
from mathutils import Vector

import lighting_presets
import school_props as p
import sets
from style02_materials import palette, shade

LOCKER_XS = tuple(-9.9 + 1.8 * i for i in range(12))   # -9.9 .. +9.9; i=3 (-4.5) & i=8 (+4.5) are open
OPEN_LOCKERS = {3: ("Kai", -1, 104), 8: ("Marcus", 1, 112)}   # index -> (label, hinge_side, number)


def _materials(dim):
    school = palette("school")
    f = p.surface
    return {
        "wall": p.grain(f("painted_wall", school["background"]), school["background"], (1.8, 1.8, 1.8), .024, .003),
        "lower": p.grain(f("painted_wall", "#385B5E"), "#385B5E", (2.4, 2.4, 2.4), .032, .003),
        "oak": p.grain(f("natural_wood", "#9B7149"), "#9B7149", (.6, 16, 16), .12, .010),
        "dark_oak": p.grain(f("natural_wood", "#6E4B2F"), "#6E4B2F", (.6, 16, 16), .12, .010),
        "locker": p.grain(f("painted_metal", "#455966", roughness=.46), "#455966", (8, 8, 8), .02, .002),
        "locker_alt": p.grain(f("painted_metal", "#3B4C58", roughness=.48), "#3B4C58", (8, 8, 8), .02, .002),
        "locker_in": f("painted_metal", "#2A363F", roughness=.58),
        "chrome": f("brushed_metal", "#C6CBCF"),
        "brass": f("brushed_metal", "#C9A154"),
        "slate": f("concrete", "#343E46"),
        "trim": f("painted_wood", school["foreground"]),
        "cream": f("paper", "#EDE8DF"),
        "crimson": f("painted_wood", "#A33944"),
        "teal": f("painted_wood", "#407B78"),
        "glass": f("painted_metal", "#72949A", roughness=.22),
        "light": f("painted_wood", "#FFF2DA", emission_strength=1.2),
        "exit_glow": f("painted_wood", "#6AD19E", emission_strength=1.4),
        "sky": f("painted_wall", "#3D5574" if dim else "#B8D0D8", emission_strength=0.55),
    }


def _floor(m, rng):
    sub = p.surface("flooring", "#8E7A62")
    sets.plane("Hall subfloor", -22.5, -7.8, 22.5, 7.8, -0.02, sub)
    tiles = [p.grain(p.surface("flooring", c), c, (8, 8, 8), .05, .005)
             for c in ("#C9B9A2", "#C0AE95", "#B7A389", "#D0C1AB")]
    # Exterior floor aprons so cutaway wide/high/side shots never expose empty void
    sets.cutaway([sets.plane("Hall apron +Y", -48.0, 7.6, 48.0, 46.0, -0.022, tiles[1])], (0, 7.6, 0), (0, 1, 0))
    sets.cutaway([sets.plane("Hall apron -Y", -48.0, -46.0, 48.0, -7.6, -0.022, tiles[1])], (0, -7.6, 0), (0, -1, 0))
    sets.cutaway([sets.plane("Hall apron -X", -48.0, -46.0, -22.2, 46.0, -0.022, tiles[2])], (-22.2, 0, 0), (-1, 0, 0))
    sets.cutaway([sets.plane("Hall apron +X", 22.2, -46.0, 48.0, 46.0, -0.022, tiles[2])], (22.2, 0, 0), (1, 0, 0))
    batch = sets.Batch("Terrazzo hall tiles")
    for ix in range(28):
        x = (ix - 13.5) * 1.55
        for iy in range(9):
            y = (iy - 4.0) * 1.62
            checker = tiles[3] if (ix + iy) % 2 == 0 else tiles[(ix * 3 + iy) % 3]
            batch.box((x, y, -0.015), (1.53, 1.60, 0.03), checker)
    # Center inlaid corridor runner stripe
    for seg in range(-18, 19, 3):
        batch.box((seg, 0.0, -0.008), (2.7, 0.22, 0.022), m["lower"])
    batch.build()


def _wall_span(name, x0, y0, x1, y1, z0, z1, m, axis="y"):
    parts = []
    w = abs(x1 - x0) if axis == "y" else 0.42
    d = 0.42 if axis == "y" else abs(y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    for za, zb, role in ((max(z0, 0.0), min(z1, 2.75), "lower"), (max(z0, 2.75), z1, "wall")):
        if zb > za:
            parts.append(p.box(name, (cx, cy, (za + zb) / 2), (w, d, zb - za), m[role], .01))
    return parts


def _locker_bay(idx, cx, m):
    """Build either a closed locker unit or a recessed open locker with a z=3.20 hero shelf."""
    bw, bd, bh = 1.72, 1.56, 6.50
    plinth_h = 0.16
    y_back = -7.30
    y_front = y_back + bd   # -5.74
    parts = [
        p.box("Locker plinth", (cx, (y_back + y_front) / 2, plinth_h / 2), (bw, bd, plinth_h), m["slate"], .012),
    ]
    mat_door = m["locker"] if idx % 2 == 0 else m["locker_alt"]
    if idx not in OPEN_LOCKERS:
        # Closed tall hallway locker with louvers, chrome latch & number plate
        parts += [
            p.box("Locker carcass", (cx, (y_back + y_front) / 2, plinth_h + bh / 2),
                  (bw - 0.04, bd - 0.06, bh), mat_door, .02),
            p.box("Locker door inset", (cx, y_front + 0.02, plinth_h + bh / 2),
                  (bw - 0.16, 0.06, bh - 0.22), m["locker_alt"] if idx % 2 == 0 else m["locker"], .014),
            p.box("Locker trim seam", (cx, y_front + 0.04, plinth_h + bh / 2),
                  (bw - 0.08, 0.02, 0.05), m["slate"], .004),
            p.box("Locker handle", (cx + 0.56, y_front + 0.07, 3.25), (0.10, 0.09, 0.44), m["chrome"], .016),
            p.box("Locker plate", (cx, y_front + 0.05, 5.75), (0.34, 0.03, 0.18), m["brass"], .006),
        ]
        for vz in (5.15, 5.00, 4.85, 1.35, 1.20, 1.05):
            parts.append(p.box("Locker vent", (cx, y_front + 0.05, vz), (0.82, 0.03, 0.06), m["slate"], .004))
        return p.group(f"Locker closed {idx}", parts)

    # Open Hero Locker (idx 3 = Kai #104 at x=-4.5; idx 8 = Marcus #112 at x=+4.5)
    who, hinge_side, number = OPEN_LOCKERS[idx]
    shell_t = 0.09
    z_bot = plinth_h
    z_top = plinth_h + bh
    cy = (y_back + y_front) / 2
    parts += [
        p.box(f"{who} locker back", (cx, y_back + shell_t / 2, (z_bot + z_top) / 2),
              (bw - 0.04, shell_t, bh), m["locker_in"], .01),
        p.box(f"{who} locker floor", (cx, cy, z_bot + 0.05), (bw - 0.06, bd - 0.08, 0.10), m["locker_in"], .01),
        p.box(f"{who} locker roof", (cx, cy, z_top - 0.06), (bw - 0.04, bd - 0.06, 0.12), mat_door, .015),
        p.box(f"{who} locker side L", (cx - bw / 2 + shell_t / 2, cy, (z_bot + z_top) / 2),
              (shell_t, bd - 0.06, bh), mat_door, .012),
        p.box(f"{who} locker side R", (cx + bw / 2 - shell_t / 2, cy, (z_bot + z_top) / 2),
              (shell_t, bd - 0.06, bh), mat_door, .012),
        # Main middle shelf: TOP SURFACE EXACTLY AT z = 3.20 (matching propinfo SURFACES!)
        p.box(f"{who} hero shelf", (cx, cy - 0.04, 3.13), (bw - 0.16, bd - 0.18, 0.14), m["oak"], .016),
        # Upper cubby shelf at z = 5.15 with props so locker reads richly lived-in
        p.box(f"{who} top shelf", (cx, cy - 0.05, 5.10), (bw - 0.16, bd - 0.22, 0.10), m["oak"], .012),
        p.textbook((cx - 0.35, cy - 0.12, 5.55), p.BLUE if who == "Kai" else p.RUST, yaw=4, size=(0.68, 0.90, 0.22), upright=90),
        p.textbook((cx - 0.05, cy - 0.12, 5.52), p.TEAL if who == "Kai" else p.GOLD, yaw=-3, size=(0.64, 0.85, 0.20), upright=90),
        # Floor backpack/book in lower cubby (z=0.28)
        p.storage_box((cx + 0.18, cy - 0.08, 0.28), color=p.TEAL if who == "Kai" else p.RUST, yaw=12 if who == "Kai" else -8),
    ]
    # Hinged open locker door swinging outward ~142 deg away from shelf center so camera has clean line of sight!
    door_w = bw - 0.14
    hinge_x = cx + hinge_side * (bw / 2 - 0.07)
    hinge_y = y_front
    span_dir = -hinge_side   # inward edge from hinge toward locker center
    door_yaw = math.radians(142.0 * (-hinge_side))
    door_parts = [
        p.box(f"{who} open door slab", (span_dir * door_w / 2, 0.0, (z_bot + z_top) / 2),
              (door_w, 0.08, bh - 0.12), mat_door, .014),
        p.box(f"{who} open door latch", (span_dir * (door_w - 0.20), 0.06, 3.25),
              (0.10, 0.08, 0.42), m["chrome"], .012),
        p.box(f"{who} open door num", (span_dir * door_w / 2, 0.05, 5.75),
              (0.36, 0.03, 0.18), m["brass"], .006),
        p.label(str(number), (span_dir * door_w / 2, 0.07, 5.75), .12, m["slate"], True),
    ]
    for vz in (5.05, 4.90, 1.30, 1.15):
        door_parts.append(p.box(f"{who} door vent", (span_dir * door_w / 2, 0.05, vz),
                                (0.78, 0.025, 0.055), m["slate"], .004))
    door_grp = p.group(f"{who} locker door", door_parts, (hinge_x, hinge_y, 0.0))
    door_grp.rotation_euler.z = door_yaw
    sets.occluder([door_grp], body=True)
    parts.append(door_grp)
    grp = p.group(f"Locker open {who} {number}", parts)
    return grp


def _north_wall(m):
    """Hero -Y wall with 12 lockers (Kai #104 & Marcus #112 open), oak cornice, and hall notices."""
    parts = _wall_span("Hall north wall", -22.0, -7.5, 22.0, -7.5, 0.0, 10.6, m, "y")
    parts += [
        p.box("North baseboard", (0, -7.28, 0.18), (43.6, 0.14, 0.36), m["dark_oak"], .012),
        p.box("North chair rail", (0, -7.28, 2.75), (43.6, 0.14, 0.14), m["oak"], .010),
        p.box("North crown", (0, -7.25, 10.35), (43.6, 0.24, 0.42), m["dark_oak"], .016),
        p.box("Locker top cap", (0, -6.52, 6.76), (22.0, 1.72, 0.20), m["dark_oak"], .02),
    ]
    for i, cx in enumerate(LOCKER_XS):
        parts.append(_locker_bay(i, cx, m))
    # Bulletin notice board on wall above lockers (-1.6..1.6) & side oak notice cases
    parts += [
        p.box("Hero bulletin frame", (0, -7.26, 8.25), (6.4, 0.14, 2.1), m["oak"], .025),
        p.box("Hero bulletin board", (0, -7.17, 8.25), (6.0, 0.06, 1.75), m["dark_oak"], .012),
        p.label("OAKRIDGE HIGH  //  FINALS WEEK", (0, -7.05, 8.38), .30, m["cream"], True),
        p.label("HONOR ROLL & LOCKER CHECK", (0, -7.05, 7.82), .18, m["brass"], True),
        p.noticeboard((-16.2, -7.22, 4.9), width=4.6, yaw=180),
        p.box("Hall trophy case back", (16.4, -7.18, 4.2), (4.4, 0.55, 5.2), m["dark_oak"], .03),
        p.box("Hall trophy shelf", (16.4, -6.88, 3.8), (4.1, 0.52, 0.12), m["oak"], .02),
        p.box("Hall trophy cup", (15.6, -6.85, 4.25), (0.34, 0.34, 0.65), m["brass"], .04),
        p.box("Hall plaque", (17.2, -6.85, 4.20), (0.68, 0.12, 0.85), m["crimson"], .02),
        p.clock((11.5, -7.26, 8.35)),
    ]
    sets.cutaway(parts, (0, -7.30, 5), (0, 1, 0))


def _end_walls(m):
    """West (-X) glass exit doors + East (+X) archway corridor extension so side angles never see void."""
    west = _wall_span("West hall wall", -22.0, -7.5, -22.0, 7.5, 0.0, 10.6, m, "x")
    # Exit door frame + double glass leaf + EXIT sign
    west += [
        p.box("West exit frame", (-21.78, 0.0, 3.6), (0.34, 6.2, 7.2), m["dark_oak"], .03),
        p.box("West exit L", (-21.82, -1.42, 3.3), (0.18, 2.7, 6.4), m["teal"], .02),
        p.box("West exit R", (-21.82, 1.42, 3.3), (0.18, 2.7, 6.4), m["teal"], .02),
        p.box("West glass L", (-21.80, -1.42, 4.35), (0.20, 1.85, 2.9), m["glass"], .01),
        p.box("West glass R", (-21.80, 1.42, 4.35), (0.20, 1.85, 2.9), m["glass"], .01),
        p.box("West pushbar L", (-21.66, -1.42, 2.75), (0.14, 2.1, 0.18), m["chrome"], .02),
        p.box("West pushbar R", (-21.66, 1.42, 2.75), (0.14, 2.1, 0.18), m["chrome"], .02),
        p.box("West exit glow", (-21.66, 0.0, 7.75), (0.24, 1.8, 0.65), m["exit_glow"], .02),
    ]
    exit_lbl = p.label("EXIT", (-21.52, 0.0, 7.75), .24, m["slate"], True)
    exit_lbl.rotation_euler.z = math.radians(-90)
    west.append(exit_lbl)
    sets.cutaway(west, (-21.80, 0, 5), (1, 0, 0))

    east = _wall_span("East hall wall", 22.0, -7.5, 22.0, 7.5, 0.0, 10.6, m, "x")
    east += [
        p.box("East arch surround", (21.78, 0.0, 3.65), (0.36, 6.4, 7.3), m["oak"], .03),
        p.box("East double door", (21.82, 0.0, 3.35), (0.18, 5.6, 6.5), m["dark_oak"], .02),
        p.box("East transom", (21.78, 0.0, 7.55), (0.24, 5.6, 1.15), m["glass"], .02),
        p.box("East brass bar L", (21.64, -0.5, 2.85), (0.14, 0.45, 0.14), m["brass"], .02),
        p.box("East brass bar R", (21.64, 0.5, 2.85), (0.14, 0.45, 0.14), m["brass"], .02),
    ]
    sets.cutaway(east, (21.80, 0, 5), (-1, 0, 0))


def _south_and_ceiling(m):
    """South +Y cutaway wall + two oak hall benches + beamed ceiling with recessed panels."""
    south = _wall_span("Hall south wall", -22.0, 7.5, 22.0, 7.5, 0.0, 10.6, m, "y")
    south += [
        p.box("South baseboard", (0, 7.28, 0.18), (43.6, 0.14, 0.36), m["dark_oak"], .012),
        p.box("South chair rail", (0, 7.28, 2.75), (43.6, 0.14, 0.14), m["oak"], .010),
        p.noticeboard((0.0, 7.20, 5.4), width=5.6, yaw=0),
    ]
    sets.cutaway(south, (0, 7.30, 5), (0, -1, 0))

    # Oak hall benches along south wall (cleanly out of y in [-4.5, +4.5] center walk lane)
    for bx in (-5.0, 5.0):
        bench = [
            p.box("Bench seat", (0, 0, 1.50), (3.4, 1.35, 0.16), m["oak"], .025),
            p.box("Bench leg L", (-1.35, 0, 0.72), (0.22, 1.15, 1.44), m["slate"], .02),
            p.box("Bench leg R", (1.35, 0, 0.72), (0.22, 1.15, 1.44), m["slate"], .02),
        ]
        bgrp = p.group(f"Hall bench {bx:+.0f}", bench, (bx, 6.1, 0.0))
        sets.occluder([bgrp], body=True)

    ceil = [
        sets.plane("Hall ceiling", -22.4, -7.8, 22.4, 7.8, 10.5, m["cream"]),
    ]
    for rx in (-12.5, 0.0, 12.5):
        ceil.append(p.box("Hall ceiling beam", (rx, 0, 10.18), (0.65, 15.2, 0.55), m["oak"], .02))
    for lx in (-15.5, -7.5, 0.0, 7.5, 15.5):
        ceil.append(p.box("Hall light housing", (lx, 0, 10.36), (3.6, 2.0, 0.18), m["slate"], .02))
        ceil.append(p.box("Hall light diffuser", (lx, 0, 10.26), (3.3, 1.75, 0.06), m["light"], .01))
    sets.cutaway(ceil, (0, 0, 10.3), (0, 0, -1))


def _add_hallway_lights(scene, col, variant):
    _, cfg = lighting_presets.resolve(variant)
    lighting_presets.apply_color_management(scene, variant)

    for idx, cx in enumerate((-13.0, -4.5, 4.5, 13.0)):
        lighting_presets.add_area_light(
            scene, col, f"HallCeiling_{idx}", (cx, 0.0, 10.1), (cx, -1.5, 0.0),
            max(22.0, cfg["ceiling_energy"] * 0.85), 4.6, 2.8, cfg["ceiling_color"], cast_shadow=(idx == 1)
        )

    # Subtle warm interior highlights above Kai #104 (-4.5) and Marcus #112 (+4.5) shelves so keys read crisply
    for label, x in (("KaiLockerKeyLight", -4.5), ("MarcusLockerKeyLight", 4.5)):
        pl = bpy.data.lights.new(label, type="POINT")
        pl.energy = 18.0
        pl.color = (1.0, 0.90, 0.76)
        pl.shadow_soft_size = 0.40
        pl.use_shadow = False
        pob = bpy.data.objects.new(label, pl)
        col.objects.link(pob)
        pob.location = (x, -5.85, 4.35)

    # Actor front fill + strong north rim separation so characters stay vibrant and clear across presets
    lighting_presets.add_area_light(
        scene, col, "HallActorFill", (0.0, 5.2, 5.8), (0.0, -2.0, 3.4),
        max(56.0, cfg["ceiling_energy"] * 1.15), 9.0, 2.6, (0.97, 0.95, 0.93), cast_shadow=False
    )
    lighting_presets.add_area_light(
        scene, col, "HallActorRim", (0.0, -5.0, 7.6), (0.0, -1.5, 3.4),
        max(85.0, cfg["rim_energy"] * 0.95), 9.5, 2.0, cfg["rim_color"], cast_shadow=False
    )


def build(rng, lk, variant="bright_everyday"):
    variant = (lk or {}).get("lighting") or variant
    dim = variant in ("supernatural_mystery", "night_interior", "suspense", "dramatic_confrontation")
    m = _materials(dim)
    _floor(m, rng)
    _north_wall(m)
    _end_walls(m)
    _south_and_ceiling(m)
    scene = bpy.context.scene
    _add_hallway_lights(scene, scene.collection, variant)
    return scene.collection
