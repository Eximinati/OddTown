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


def iron_dragon(k, collared=True, fire=False):
    """Armored manhwa-style Iron Dragon (2026-12-06): gunmetal/obsidian plates, steel dorsal spines,
    glowing ice-blue eyes & mana core, horned skull with fangs, spiked tail, clawed limbs, and wide
    articulated bat wings (`bugwing_L` / `bugwing_R`). Base z=0, faces +y; height ~6.2 studs at scale=1."""
    import bpy
    hull, armor, dark, ridge = "#334155", "#64748B", "#151B24", "#94A3B8"
    belly, wing_mem, wing_rib = "#1E2633", "#1E293B", "#64748B"
    eye = "#38BDF8"
    fire_col = "#60A5FA" if fire else "#38BDF8"
    rune_red = "#EF4444"

    # Torso & chest armor plates
    k.box((2.4, 3.8, 1.85), (0, 0.0, 2.25), hull, rough=0.35, bevel=0.22)
    k.box((2.65, 2.3, 1.5), (0, 0.85, 2.55), armor, rough=0.3, bevel=0.2)
    k.box((2.0, 3.2, 0.55), (0, 0.15, 1.38), belly, rough=0.45, bevel=0.14)
    # Glowing mana chest vents
    for sx in (-1, 1):
        k.box((0.18, 1.15, 0.14), (sx * 0.88, 1.1, 2.55), eye, rot=(0, 0, sx * -8), emit=4.5, bevel=0.02)
        k.box((0.28, 1.3, 0.9), (sx * 1.25, 0.8, 2.65), armor, rot=(0, sx * -15, 0), rough=0.3, bevel=0.1)

    # Four muscular clawed legs (tall stance so body clears the plaza)
    for sx in (-1, 1):
        # Forelegs
        k.box((0.75, 0.9, 1.4), (sx * 1.35, 1.35, 1.55), armor, rot=(12, sx * -8, 0), rough=0.35, bevel=0.12)
        k.box((0.62, 0.72, 1.25), (sx * 1.45, 1.55, 0.68), hull, rot=(-8, 0, 0), rough=0.35, bevel=0.1)
        k.box((0.9, 1.15, 0.34), (sx * 1.45, 1.75, 0.17), dark, rough=0.4, bevel=0.08)
        for tx in (-0.28, 0.0, 0.28):
            k.cyl(0.09, 0.42, (sx * 1.45 + tx, 2.42, 0.14), ridge, rot=(78, 0, 0), r2=0.01, sides=6, bevel=0.0)
        # Hindlegs
        k.box((0.85, 1.15, 1.55), (sx * 1.32, -1.25, 1.65), armor, rot=(-18, sx * -6, 0), rough=0.35, bevel=0.14)
        k.box((0.65, 0.78, 1.25), (sx * 1.38, -1.55, 0.68), hull, rot=(10, 0, 0), rough=0.35, bevel=0.1)
        k.box((0.95, 1.2, 0.34), (sx * 1.38, -1.28, 0.17), dark, rough=0.4, bevel=0.08)
        for tx in (-0.28, 0.0, 0.28):
            k.cyl(0.09, 0.42, (sx * 1.38 + tx, -0.58, 0.14), ridge, rot=(78, 0, 0), r2=0.01, sides=6, bevel=0.0)

    # Curved segmented neck
    for y, z, w, h, p in ((1.95, 3.05, 1.35, 1.15, 22), (2.55, 3.85, 1.18, 1.05, 32), (3.05, 4.65, 1.05, 0.96, 18)):
        k.box((w, 1.15, h), (0, y, z), hull, rot=(p, 0, 0), rough=0.32, bevel=0.16)
        k.cyl(0.18, 0.55, (0, y - 0.35, z + 0.62), ridge, rot=(-25, 0, 0), r2=0.02, sides=6, bevel=0.0)

    # Dorsal back spines
    for y, z in ((1.0, 3.45), (0.2, 3.38), (-0.6, 3.25), (-1.4, 3.10)):
        k.cyl(0.22, 0.72, (0, y, z), ridge, rot=(-20, 0, 0), r2=0.02, sides=6, bevel=0.0)

    # Optional heavy iron restraint collar with glowing red rune lock
    if collared:
        k.torus(0.76, 0.19, (0, 2.52, 3.82), dark, rot=(60, 0, 0), seg=18, ring=8, rough=0.35)
        k.box((0.68, 0.36, 0.52), (0, 3.05, 3.45), ridge, rot=(58, 0, 0), bevel=0.05)
        k.box((0.32, 0.18, 0.28), (0, 3.20, 3.40), rune_red, rot=(58, 0, 0), emit=4.8, bevel=0.02)
        for sx in (-1, 1):
            k.box((0.16, 0.32, 0.24), (sx * 0.78, 2.52, 3.82), rune_red, rot=(58, 0, 0), emit=4.2, bevel=0.02)

    # Sculpted angular Dragon Skull + glowing eyes + fangs + swept horns
    k.box((1.55, 1.55, 1.05), (0, 3.65, 4.95), armor, rough=0.3, bevel=0.18)          # cranium
    k.box((1.12, 1.55, 0.65), (0, 4.78, 4.82), hull, rough=0.32, bevel=0.14)           # upper snout
    k.box((1.22, 0.75, 0.32), (0, 4.85, 5.14), armor, rot=(-8, 0, 0), bevel=0.08)      # nasal crest
    k.box((0.98, 1.45, 0.34), (0, 4.65, 4.24), dark, rot=(-16, 0, 0), bevel=0.08)      # hinged lower jaw
    # Glowing fire maw core + controlled blazing sapphire-cyan dragonfire plume
    k.sphere(0.36, (0, 4.45, 4.55), fire_col, scale=(0.95, 1.45, 0.72), emit=5.2 if fire else 3.8)
    if fire:
        k.cyl(0.42, 2.25, (0, 6.15, 4.38), "#2563EB", rot=(-78, 0, 0), r2=0.14, sides=8, emit=4.2, bevel=0.0)
        k.cyl(0.24, 3.10, (0, 6.60, 4.26), "#38BDF8", rot=(-78, 0, 0), r2=0.04, sides=8, emit=5.4, bevel=0.0)
        k.sphere(0.44, (0, 5.25, 4.50), "#7DD3FC", scale=(0.85, 1.25, 0.75), emit=5.0)
    for sx in (-1, 1):
        # Fangs
        k.cyl(0.08, 0.32, (sx * 0.42, 5.25, 4.48), "#e2e8f0", rot=(180, 0, 0), r2=0.01, sides=6, bevel=0.0)
        k.cyl(0.07, 0.26, (sx * 0.36, 4.72, 4.52), "#e2e8f0", rot=(180, 0, 0), r2=0.01, sides=6, bevel=0.0)
        # Glowing ice-blue eyes & heavy armored brow
        k.box((0.36, 0.45, 0.24), (sx * 0.68, 4.18, 5.08), eye, rot=(0, sx * 12, sx * -15), emit=5.5, bevel=0.04)
        k.box((0.52, 0.75, 0.22), (sx * 0.68, 4.12, 5.26), dark, rot=(6, sx * -16, sx * -10), bevel=0.05)
        # Connected single-piece swept twin horns (no floating detached tips)
        k.cyl(0.24, 2.15, (sx * 0.68, 2.95, 5.82), dark, rot=(-60, sx * -18, 0), r2=0.02, sides=8, bevel=0.0)
        k.cyl(0.26, 0.45, (sx * 0.56, 3.38, 5.52), ridge, rot=(-60, sx * -18, 0), r2=0.22, sides=8, bevel=0.0)

    # Articulated 5-segment spiked tail
    tail_segs = [(-2.3, 2.25, 1.35, 1.0, 8), (-3.3, 2.38, 1.05, 0.8, 14),
                 (-4.3, 2.65, 0.78, 0.62, 18), (-5.2, 3.05, 0.54, 0.44, 15)]
    for y, z, w, h, rot_x in tail_segs:
        k.box((w, 1.25, h), (0, y, z), hull, rot=(rot_x, 0, 0), rough=0.35, bevel=0.1)
        k.cyl(0.15, 0.48, (0, y, z + h * 0.62), ridge, rot=(-22, 0, 0), r2=0.01, sides=6, bevel=0.0)
    k.box((1.15, 0.95, 0.24), (0, -5.9, 3.22), armor, rot=(12, 0, 45), bevel=0.05)    # tail spade

    # Massive bat-like dragon wings on bugwing_L / bugwing_R pivots
    for sx, nm in ((-1, "L"), (1, "R")):
        piv = bpy.data.objects.new("bugwing_" + nm, None)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = k.root
        piv.location = (sx * 0.85, 0.75, 3.15)
        piv["side"] = sx
        wing_parts = [
            k.box((3.2, 0.36, 0.34), (sx * 1.65, 0.0, 0.35), armor, rot=(0, sx * -10, sx * -12), bevel=0.06),
            k.box((3.6, 0.28, 0.26), (sx * 4.5, -0.35, 0.68), ridge, rot=(0, sx * 8, sx * -18), bevel=0.05),
            # Wing claw at elbow
            k.cyl(0.14, 0.65, (sx * 3.1, 0.35, 0.62), ridge, rot=(70, 0, sx * -20), r2=0.01, sides=6, bevel=0.0),
            # Wing membranes (primary + secondary panels + glowing mana veins)
            k.box((3.1, 2.4, 0.07), (sx * 1.75, -1.25, 0.15), wing_mem, rot=(0, sx * -6, sx * -10), rough=0.4, bevel=0.02),
            k.box((3.3, 2.1, 0.06), (sx * 4.4, -1.45, 0.45), wing_mem, rot=(0, sx * 8, sx * -18), rough=0.4, bevel=0.02),
            k.box((2.9, 0.1, 0.09), (sx * 4.1, -1.1, 0.48), eye, rot=(0, sx * 8, sx * -32), emit=2.8, bevel=0.01),
            k.box((2.6, 0.1, 0.09), (sx * 2.2, -1.2, 0.18), wing_rib, rot=(0, sx * -4, sx * -45), bevel=0.01),
        ]
        for ob in wing_parts:
            loc = ob.location.copy()
            ob.parent = piv
            ob.location = loc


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
