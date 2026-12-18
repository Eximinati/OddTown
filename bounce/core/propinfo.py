"""Prop library metadata (no Blender). The geometry lives in render/proplib.py; this file says how big each prop is,
whether it can be held, how a hand holds it, and where the furniture surfaces are in each set.

Use in plan.json:
    "props": [{"prop": "cookie_jar", "on": "dining_table", "x": -3},            # sits on the table top
              {"prop": "lamp_broken", "pos": [1.6, -1.0, 0], "yaw": 30}]        # on the floor
    {"who": "leo", "do": "hold", "item": "controller", "at": "w2", "until": "w9"}   # in the right hand
"""

# name: size (x, y, z studs, base at z=0, front = +y), hand: can be held. Held items use the classic Roblox tool
# hold: the right arm points forward and the item sits upright in the fist, its front (+y) pointing away from the
# body (grip computed by grip()). Optional per-item "grip" (x, y, z in arm space) / "hold_rot" overrides.
PROPS = {
    # the Broom story (render/murim_props.py)
    "blossom": dict(size=(0.95, 0.3, 0.95), hand=True),
    "life_lantern": dict(size=(1.3, 1.3, 3.8)),
    "life_lantern_dead": dict(size=(1.2, 1.2, 2.9)),
    "sky_carp": dict(size=(14.0, 3.0, 6.0)),
    "crane_flock": dict(size=(14.0, 3.0, 3.0)),
    "floating_rock": dict(size=(5.2, 4.0, 6.4)),
    "heaven_sword": dict(size=(1.5, 0.3, 5.7), hand=True),
    "dragon_spear": dict(size=(0.9, 0.7, 6.3), hand=True),
    "founder_broom": dict(size=(0.9, 0.8, 5.05), hand=True),
    "light_pillar": dict(size=(2.7, 2.7, 60.0)),
    "spirit_dragon": dict(size=(5.0, 4.4, 10.0)),
    "leaf_frog": dict(size=(1.7, 1.0, 0.65)),
    "bun": dict(size=(0.9, 0.9, 0.68), hand=True),
    "mooncake": dict(size=(1.1, 0.3, 0.96), hand=True),
    "rice_pot": dict(size=(2.6, 2.1, 1.35)),
    "brick_stove": dict(size=(3.5, 2.7, 1.95)),
    "kitchen_hall": dict(size=(8.2, 5.0, 9.6)),
    "tea_table_set": dict(size=(5.8, 1.9, 2.0)),
    "goose": dict(size=(1.3, 2.4, 2.65)),
    "duster": dict(size=(1.1, 1.1, 2.5), hand=True),
    "paper_tao": dict(size=(3.8, 0.15, 4.1)),
    "spirit_tao": dict(size=(2.4, 1.4, 3.9)),
    "sneeze_fan": dict(size=(11.0, 9.0, 8.0)),
    "dust_puff": dict(size=(9.0, 6.0, 5.0)),
    "dust_ring": dict(size=(10.0, 0.4, 10.0)),
    "moon": dict(size=(8.0, 8.0, 8.0)),
    # The Ninth Streetlight (render/ninth_props.py)
    "tall_post": dict(size=(4.0, 3.0, 15.8)),
    "tall_post_awake": dict(size=(4.0, 3.0, 15.8)),
    "shadow_hand": dict(size=(7.6, 4.0, 0.15)),
    "lamp_eight": dict(size=(1.5, 1.5, 4.5)),
    "lamp_eight_post": dict(size=(2.6, 1.0, 9.2)),
    "red_ball": dict(size=(1.1, 1.1, 1.1), hand=True),
    "warning_board": dict(size=(5.2, 0.3, 2.6)),
    "brass_pole": dict(size=(0.7, 0.7, 7.0), hand=True, grip=(0.0, 0.0, -0.6), hold_rot=(0.0, 0.0, 0.0)),
    "pole_half": dict(size=(3.4, 0.6, 0.5)),
    "shutter_bar": dict(size=(5.6, 0.45, 0.55)),
    "shadow_hand_grip": dict(size=(7.6, 4.0, 2.2)),
    "shadow_wall": dict(size=(7.6, 0.5, 8.0)),
    "trim_lamp_off": dict(size=(1.4, 1.4, 7.0)),
    "trim_lamp_on": dict(size=(1.4, 1.4, 7.0)),
    "grab_arm": dict(size=(5.2, 1.2, 1.4)),
    "shadow_kid_a": dict(size=(4.0, 0.1, 5.4)),
    "shadow_kid_b": dict(size=(4.0, 0.1, 5.4)),
    "shadow_kid_c": dict(size=(4.0, 0.1, 5.4)),
    "num1": dict(size=(2.5, 0.4, 3.4)),
    "num2": dict(size=(2.5, 0.4, 3.4)),
    "num3": dict(size=(2.5, 0.4, 3.4)),
    "num4": dict(size=(2.5, 0.4, 3.4)),
    "num5": dict(size=(2.5, 0.4, 3.4)),
    "num6": dict(size=(2.5, 0.4, 3.4)),
    "num7": dict(size=(2.5, 0.4, 3.4)),
    "num8": dict(size=(2.5, 0.4, 3.4)),
    "num9": dict(size=(2.5, 0.4, 3.4)),
    # the Moon Duty story (render/moon_props.py)
    "long_brush": dict(size=(2.2, 0.7, 5.5), hand=True),
    "blue_pendant": dict(size=(1.05, 0.4, 2.1), hand=True),
    "calendar": dict(size=(2.6, 0.15, 3.2)),
    "small_ship": dict(size=(6.1, 5.4, 4.9)),
    "pip": dict(size=(2.2, 3.0, 2.6)),   # the ladybug (moves on path keys; no mouth)
    "walking_mountain_dirty": dict(size=(32.0, 20.0, 0.1)),
    "walking_mountain_clean": dict(size=(32.0, 20.0, 0.1)),
    "ink_dragon": dict(size=(13.0, 8.0, 16.0)),
    "calligraphy_stroke": dict(size=(46.0, 4.0, 10.0)),
    "eye_window_human": dict(size=(0.1, 0.1, 0.1)),
    "eye_window": dict(size=(0.1, 0.1, 0.1)),      # a frame around the view: it never counts as blocking it
    # hand props
    "controller":   dict(size=(1.4, 0.8, 0.45), hand=True),
    "sword_crystal": dict(size=(0.9, 2.95, 0.24), hand=True, grip=(0.0, 0.14, -1.9)),
    "staff_crystal": dict(size=(1.1, 6.4, 1.1), hand=True, grip=(0.0, 0.0, -0.85), hold_rot=(0.0, 0.0, 0.0)),
    "journal":      dict(size=(0.95, 1.2, 0.3), hand=True, grip=(0.0, 0.24, -1.25)),
    "mug":          dict(size=(0.9, 0.7, 0.9), hand=True),
    "roll_book":    dict(size=(1.1, 1.45, 0.22), hand=True),          # Style 02 class roll register (new 2026-12-05)
    "exam_folder":  dict(size=(1.2, 1.55, 0.18), hand=True, grip=(0.0, 0.56, -1.86), grip_rot=(-140.0, 0.0, 0.0)),  # Style 02 crimson exam folder (new 2026-12-06)
    "library_slip": dict(size=(0.85, 1.15, 0.05), hand=True, grip=(0.0, 0.56, -1.80), grip_rot=(-140.0, 0.0, 0.0)), # Style 02 torn reserve slip (new 2026-12-06)
    "brass_key":    dict(size=(0.48, 0.96, 0.11), hand=True, grip=(0.16, 0.22, -1.58), grip_rot=(-135.0, 0.0, 0.0)), # Style 02 plain brass key (new 2026-12-08)
    "tagged_key":   dict(size=(0.78, 1.38, 0.11), hand=True, grip=(0.0, 0.56, -1.82), grip_rot=(-140.0, 0.0, 0.0)), # Style 02 teal-tagged brass key (new 2026-12-08)
    "dragon_scale": dict(size=(0.85, 0.35, 1.15), hand=True, grip=(0.0, -0.45, -1.65)),
    "dragon_collar": dict(size=(3.2, 3.2, 1.1)),
    "dragon_collar_broken": dict(size=(3.8, 3.4, 1.1)),
    "knife":        dict(size=(0.25, 2.0, 0.12), hand=True),
    "soda":         dict(size=(0.55, 0.55, 1.0), hand=True),
    "toothbrush":   dict(size=(0.18, 1.5, 0.2), hand=True),
    "ticket":       dict(size=(1.0, 0.04, 0.55), hand=True),
    "remote":       dict(size=(0.4, 1.3, 0.18), hand=True),
    "cookie":       dict(size=(0.6, 0.6, 0.15), hand=True),
    "pizza_slice":  dict(size=(1.0, 1.4, 0.15), hand=True),
    "homework":     dict(size=(1.3, 1.7, 0.12), hand=True),
    "phone":        dict(size=(0.55, 0.12, 0.95), hand=True),          # built in blender_render._hand_item
    "camera":       dict(size=(1.0, 0.6, 0.65), hand=True),
    # table / floor props
    "lamp":         dict(size=(1.4, 1.4, 3.2)),
    "lamp_broken":  dict(size=(3.0, 2.4, 0.6)),
    "mud":          dict(size=(4.5, 3.5, 0.06)),
    "cookie_jar":   dict(size=(1.3, 1.3, 1.7)),
    "plates_broken": dict(size=(3.2, 2.6, 0.2)),
    "plate_stack":  dict(size=(1.6, 1.6, 0.7)),
    "pizza_box":    dict(size=(2.4, 2.4, 0.5), hand=True),          # held flat, like a tray
    "nest":         dict(size=(1.8, 1.8, 0.7)),
    "night_light":  dict(size=(0.5, 0.25, 0.7)),
    "homework_desk": dict(size=(2.2, 1.6, 0.2)),
    "console":      dict(size=(3.0, 1.6, 2.6)),
    "skateboard":   dict(size=(0.9, 2.8, 0.45)),
    "bike":         dict(size=(0.7, 4.6, 3.0)),
    "swing_set":    dict(size=(10.0, 4.0, 7.0)),
    "bleachers":    dict(size=(12.0, 6.0, 4.5)),
    "stairs":       dict(size=(5.0, 6.0, 3.0)),
    "remote_floor": dict(size=(0.4, 1.3, 0.18)),
    "tray":         dict(size=(1.8, 1.3, 0.55), hand=True),
    # cooties (2026-11-19)
    "marker":       dict(size=(0.5, 0.5, 2.7), hand=True),
    "chalk":        dict(size=(0.16, 0.16, 0.7), hand=True),
    "pool_noodle":  dict(size=(0.64, 5.0, 0.64), hand=True, grip=(0.0, 0.0, -1.7)),
    "oven_mitt":    dict(size=(0.9, 0.7, 1.0), hand=True),
    "mailbag":      dict(size=(1.5, 0.6, 1.4), hand=True),
    "microphone":   dict(size=(1.2, 1.2, 4.9)),
    "soccer_ball":  dict(size=(1.3, 1.3, 1.3)),
    "cereal_bowl":  dict(size=(1.6, 1.6, 0.7)),
    "wedding_arch": dict(size=(8.0, 1.0, 7.8)),
    "rocking_chair": dict(size=(2.2, 2.8, 4.0)),
    "shelf_photo":  dict(size=(3.0, 0.9, 1.4)),
    "sandbox":      dict(size=(9.0, 8.4, 0.9)),
    "slide":        dict(size=(3.0, 11.0, 6.4)),
    "jungle_gym":   dict(size=(6.4, 3.4, 5.0)),
    "exam_bed":     dict(size=(2.7, 6.1, 3.2)),
    "medical_cabinet": dict(size=(4.1, 1.7, 5.2)),
    # the maze (2026-11-20)
    "maze_door":    dict(size=(7.4, 2.0, 36.0)),
    "maze_slab":    dict(size=(16.0, 3.0, 36.0)),
    "door_leaf":    dict(size=(3.6, 0.4, 5.6)),
    "statue_broken": dict(size=(4.4, 4.4, 8.4)),
    "puddle":       dict(size=(4.4, 4.4, 0.1)),
    "fallen_slab":  dict(size=(9.0, 7.0, 7.5)),
    "map_paper":    dict(size=(1.5, 0.05, 1.15), hand=True),
    "map_stack":    dict(size=(2.6, 2.0, 9.8)),
    "map_pile":     dict(size=(3.0, 2.0, 0.4)),
    "pizza_box_open": dict(size=(2.4, 2.4, 2.6), hand=True),
    "finish_ribbon": dict(size=(8.4, 0.6, 4.8)),
}
HAND = {k for k, v in PROPS.items() if v.get("hand")}

# Furniture tops per set: name -> (x0, y0, x1, y1, z). A prop "on" one gets z = top and x/y clamped inside.
SURFACES = {
    "dining_room": {"dining_table": (-10.0, -8.4, 10.0, -3.6, 3.05)},
    "bedroom": {"desk": (8.7, -0.5, 11.6, 5.3, 3.15), "bed": (-11.4, -8.0, -5.4, 2.0, 2.5)},
    "cafeteria": {"caf_table_l": (-26.0, 3.8, -17.0, 6.2, 3.1), "caf_table_r": (17.0, 3.8, 26.0, 6.2, 3.1)},
    "map_room": {"desk": (-4.0, -4.4, 4.0, -1.6, 3.1)},
    "school_library": {
        "study_table": (-5.8, -2.5, -0.8, -0.1, 2.45),
        "reserve_counter": (6.0, -6.4, 9.8, -4.6, 2.65),
    },
    "classroom": {
        "desk": (6.2, -5.0, 9.4, -3.4, 2.55),
        "student_desk_front": (-0.9, 0.2, 0.9, 1.4, 2.387),
        "student_desk_west": (-7.5, 0.2, -5.7, 1.4, 2.387),
    },
    "school_hallway": {
        "kai_locker_shelf": (-5.1, -6.9, -3.9, -6.1, 3.20),
        "marcus_locker_shelf": (3.9, -6.9, 5.1, -6.1, 3.20),
        "hall_bench_west": (-6.6, 5.5, -3.4, 6.7, 1.55),
    },
}


# Seats per set: name -> (x, y, yaw, h). yaw = the way the sitter faces (0 = toward the camera side +y).
SEATS = {
    "dining_room": {"chair%d" % (i + 1): (x, -10.0, 0.0, 1.55) for i, x in enumerate((-8, -4, 0, 4, 8))},
    "park": {"bench%d" % (i + 1): (x, -4.6, 0.0, 1.45) for i, x in enumerate((-22.0, -6.0, 10.0, 34.0))},
    "school_front": {"bench": (30.0, 3.9, 0.0, 1.6)},
    "bedroom": {"bed": (-5.9, -3.0, -90.0, 2.5)},
    "map_room": {"chair": (0.0, -6.4, 0.0, 1.6)},
    "school_library": {
        "chair_kai": (-3.3, -3.5, 0.0, 1.55),
        "chair_west": (-5.0, -3.5, 0.0, 1.55),
        "chair_east": (-1.6, -3.5, 0.0, 1.55),
    },
}
SWING_SEATS = ((-2.2, 0.0), (2.2, 0.0))       # seat offsets inside a swing_set prop; seat top 1.66


def seat(set_name, name, props=()):
    """-> dict(x, y, yaw, h) for a named seat in the set, or "swing1"/"swing2" on a swing_set prop in the beat."""
    import math
    if name.startswith("swing"):
        k = int(name[5:] or 1) - 1
        for p in props:
            if p.get("prop") == "swing_set":
                ox, oy = SWING_SEATS[k]
                c, s = math.cos(math.radians(p.get("yaw", 0))), math.sin(math.radians(p.get("yaw", 0)))
                x, y = p["pos"][0] + ox * c - oy * s, p["pos"][1] + ox * s + oy * c
                return dict(x=x, y=y, yaw=p.get("yaw", 0), h=1.66)
        raise ValueError("sit on %r: the beat has no swing_set prop" % name)
    x, y, yaw, h = SEATS[set_name][name]
    return dict(x=x, y=y, yaw=yaw, h=h)


def grip(name):
    """-> (loc, rot_deg) of a held item in the right arm's space (arm local -z runs shoulder -> fist, arm local +y
    = world up when the arm points forward)."""
    info = PROPS.get(name, {})
    sx, sy, sz = info.get("size", (0.5, 0.5, 0.5))
    loc = info.get("grip", (0.0, -sz * 0.5 + 0.25, -1.6 - max(0.0, sy / 2 - 0.35)))
    return loc, info.get("hold_rot", (-90.0, 0.0, 0.0))


def size(name):
    return PROPS[name]["size"]


def place_on(set_name, on, x=None, y=None):
    """-> (x, y, z) on top of furniture `on` in `set_name` (x/y default to its middle, clamped inside)."""
    x0, y0, x1, y1, z = SURFACES[set_name][on]
    x = (x0 + x1) / 2 if x is None else min(max(x, x0 + 0.5), x1 - 0.5)
    y = (y0 + y1) / 2 if y is None else min(max(y, y0 + 0.5), y1 - 0.5)
    return x, y, z
