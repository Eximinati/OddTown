"""Oddtown Studio — Motivated Classroom & Stylized Interior Lighting Presets (Phase 1B).

Supports:
- bright_daytime_classroom: Motivated warm window sunlight + cool sky fill + crisp shadows.
- dramatic_mystery_classroom: Cool twilight exterior + motivated magic blackboard glow + readable room fill.
- previous_standard_baseline: Legacy Standard view transform baseline for fair 3-way lighting comparison.

Phase 1B story presets (one per mood; a beat picks one with "lighting": "<name>" in plan.json, which reaches the set as
lk["lighting"]); every preset may also carry a "look" dict (saturation, contrast, lift, bloom) merged into the render look:
  bright_everyday    clean daytime room, soft shadows (the opening)
  warm_afternoon     low warm sun through the windows, golden room (calm payoff)
  comedy             high-key, even, a little more colour, almost no shadow drama
  magical_discovery  cool-violet room, warm gold magic from the board, rim in teal (wonder)
  supernatural_mystery  twilight blue with a teal board glow (the old dramatic_mystery)
  suspense           dim cool fill, one hard window key, desaturated, readable faces
  dramatic_confrontation  hard warm key from the board side, cold fill, red-amber board glow (authority, threat)
  emotional_closeup  wide soft warm wrap, low contrast, gentle bloom
  night_interior     lights off: moonlight through the windows, warm desk lamp
`board_fill` (watts, default 0) adds a soft shadowless "BoardWash" area light in front of the teaching wall. Why: the board is a
dark vertical surface facing +Y; the ceiling fills point straight down and the window light and sun run along the wall, so under
the dim presets nothing lit it and it rendered black (measured, docs/phase_2/diagnosis_board_black.md). The bright presets
reach the board through ambient + window light and keep 0, so their look does not change.
Mid-beat accents (a pulse of light at an event) are effects: bounce/render/fx.py kind "light_pulse".
"""
import math
import bpy
from mathutils import Vector

PRESETS = {
    "bright_daytime_classroom": {
        "view_transform": "AgX",
        "look": "AgX - Medium High Contrast",
        "exposure": 0.45,
        "world_color": (0.74, 0.84, 0.96),
        "world_strength": 0.65,
        "sun_energy": 5.5,
        "sun_angle": 0.06,
        "sun_color": (1.0, 0.94, 0.82),
        "sun_dir": (0.68, 0.22, -0.70),  # Angled from West windows (+X, -Z) across desks
        "window_energy": 280.0,
        "window_color": (0.90, 0.96, 1.0),
        "ceiling_energy": 75.0,
        "ceiling_color": (1.0, 0.97, 0.92),
        "rim_energy": 110.0,
        "rim_color": (0.88, 0.94, 1.0),
        "board_glow": 0.0,
    },
    "dramatic_mystery_classroom": {
        "view_transform": "AgX",
        "look": "AgX - Medium High Contrast",
        "exposure": 0.05,
        "world_color": (0.20, 0.28, 0.42),
        "world_strength": 0.45,
        "sun_energy": 1.6,
        "sun_angle": 0.12,
        "sun_color": (0.56, 0.72, 1.0),
        "sun_dir": (0.68, 0.20, -0.70),  # Cool moonlight/twilight through West windows
        "window_energy": 135.0,
        "window_color": (0.55, 0.74, 1.0),
        "ceiling_energy": 34.0,           # Soft fill so desks, back wall & faces stay clearly readable!
        "ceiling_color": (0.76, 0.84, 0.98),
        "rim_energy": 130.0,
        "rim_color": (0.45, 0.96, 0.85),  # Supernatural rim fill separating silhouettes
        "board_glow": 165.0,              # Motivated area light radiating from magic blackboard
    },
    "previous_standard_baseline": {
        "view_transform": "Standard",
        "look": "None",
        "exposure": 0.0,
        "world_color": (0.55, 0.58, 0.62),
        "world_strength": 0.35,
        "sun_energy": 0.0,
        "sun_angle": 0.05,
        "sun_color": (1.0, 1.0, 1.0),
        "sun_dir": (0.5, 0.3, -0.8),
        "window_energy": 0.0,
        "window_color": (1.0, 1.0, 1.0),
        "ceiling_energy": 240.0,
        "ceiling_color": (1.0, 1.0, 1.0),
        "rim_energy": 0.0,
        "rim_color": (1.0, 1.0, 1.0),
        "board_glow": 0.0,
    },
}


def _p(base, **kw):
    d = dict(PRESETS[base])
    look = dict(d.get("look_mix", {}))
    look.update(kw.pop("look_mix", {}))
    d.update(kw)
    d["look_mix"] = look
    return d


PRESETS["bright_everyday"] = _p("bright_daytime_classroom", look_mix=dict(sat=1.03, contrast=0.03))
PRESETS["warm_afternoon"] = _p("bright_daytime_classroom", exposure=0.35, world_color=(0.96, 0.80, 0.64),
                               world_strength=0.5, sun_energy=7.0, sun_color=(1.0, 0.78, 0.52), sun_dir=(0.80, 0.18, -0.42),
                               window_color=(1.0, 0.86, 0.66), window_energy=300.0, ceiling_energy=45.0,
                               ceiling_color=(1.0, 0.90, 0.78), rim_color=(1.0, 0.78, 0.55), rim_energy=140.0,
                               look_mix=dict(sat=1.08, contrast=0.05, lift=(0.012, 0.004, 0.0)))
PRESETS["comedy"] = _p("bright_daytime_classroom", exposure=0.55, world_strength=0.85, sun_energy=4.2, ceiling_energy=105.0,
                       rim_energy=70.0, look_mix=dict(sat=1.14, contrast=0.0, bloom=0.22))
PRESETS["magical_discovery"] = _p("bright_daytime_classroom", exposure=0.1, world_color=(0.52, 0.50, 0.86), world_strength=0.5,
                                  sun_energy=2.0, sun_color=(0.78, 0.78, 1.0), window_energy=150.0, window_color=(0.7, 0.72, 1.0),
                                  ceiling_energy=48.0, ceiling_color=(0.86, 0.86, 1.0), rim_color=(0.35, 0.95, 0.9),
                                  rim_energy=150.0, board_glow=130.0, board_glow_color=(1.0, 0.82, 0.38),
                                  look_mix=dict(sat=1.1, contrast=0.07, bloom=0.5, lift=(0.0, 0.0, 0.012)))
PRESETS["supernatural_mystery"] = _p("dramatic_mystery_classroom", board_fill=300.0,
                                     look_mix=dict(sat=0.96, contrast=0.08, bloom=0.5))
PRESETS["suspense"] = _p("dramatic_mystery_classroom", exposure=-0.02, world_color=(0.16, 0.22, 0.30), world_strength=0.34,
                         sun_energy=5.2, sun_angle=0.03, sun_color=(0.7, 0.82, 1.0), sun_dir=(0.74, 0.08, -0.42),
                         window_energy=70.0, ceiling_energy=24.0, ceiling_color=(0.72, 0.82, 0.92), rim_energy=90.0,
                         rim_color=(0.5, 0.78, 0.95), board_glow=40.0, board_glow_color=(0.5, 0.9, 0.8), board_fill=520.0,
                         look_mix=dict(sat=0.9, contrast=0.12, bloom=0.3))
PRESETS["dramatic_confrontation"] = _p("dramatic_mystery_classroom", exposure=0.0, world_color=(0.20, 0.22, 0.34),
                                       world_strength=0.36, sun_energy=2.4, sun_color=(0.62, 0.74, 1.0),
                                       window_energy=100.0, ceiling_energy=30.0, ceiling_color=(0.8, 0.82, 0.95),
                                       rim_energy=170.0, rim_color=(1.0, 0.55, 0.32), board_glow=200.0,
                                       board_glow_color=(1.0, 0.42, 0.22), board_fill=520.0,
                                       look_mix=dict(sat=1.02, contrast=0.14, bloom=0.5))
PRESETS["emotional_closeup"] = _p("bright_daytime_classroom", exposure=0.3, world_color=(0.98, 0.88, 0.80), world_strength=0.7,
                                  sun_energy=3.2, sun_color=(1.0, 0.88, 0.72), ceiling_energy=85.0,
                                  ceiling_color=(1.0, 0.93, 0.86), rim_energy=90.0, rim_color=(1.0, 0.86, 0.72),
                                  look_mix=dict(sat=1.0, contrast=-0.02, bloom=0.5, lift=(0.015, 0.006, 0.004)))
PRESETS["night_interior"] = _p("dramatic_mystery_classroom", exposure=0.15, world_color=(0.08, 0.12, 0.26), world_strength=0.4,
                               sun_energy=3.0, sun_color=(0.5, 0.64, 1.0), window_energy=95.0, window_color=(0.45, 0.6, 1.0),
                               ceiling_energy=6.0, rim_energy=60.0, rim_color=(0.5, 0.7, 1.0), board_glow=0.0, board_fill=400.0,
                               look_mix=dict(sat=1.0, contrast=0.1, bloom=0.5, lift=(0.0, 0.0, 0.01)))
ALIASES = {"bright_daytime": "bright_daytime_classroom", "dramatic_mystery": "dramatic_mystery_classroom",
           "mystery": "supernatural_mystery"}


def resolve(name):
    """Preset name (or alias) -> (canonical name, settings). Unknown names are an error, never a silent fallback."""
    name = ALIASES.get(name, name)
    if name not in PRESETS:
        raise ValueError("unknown lighting preset %r (have: %s)" % (name, ", ".join(sorted(PRESETS))))
    return name, PRESETS[name]


def look_mix(name):
    """The render-look keys (sat, contrast, lift, bloom ...) a preset wants merged into the set's look."""
    return dict(resolve(name)[1].get("look_mix", {}))


def apply_color_management(scene, preset_name="bright_daytime_classroom"):
    _, cfg = resolve(preset_name)
    try:
        scene.view_settings.view_transform = cfg["view_transform"]
    except TypeError:                      # Blender 3.6 has no AgX: Standard is what the render script sets anyway
        scene.view_settings.view_transform = "Standard"
    try:
        scene.view_settings.look = cfg["look"]
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = cfg["exposure"]

    if scene.world is None:
        scene.world = bpy.data.worlds.new("OddtownWorld")
    w = scene.world
    w.use_nodes = True
    bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs[0].default_value = (*cfg["world_color"], 1.0)
        bg.inputs[1].default_value = cfg["world_strength"]


def configure_eevee_quality(scene, samples=32):
    eevee = getattr(scene, "eevee", None)
    if not eevee:
        return
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = samples
    if hasattr(eevee, "use_gtao"):
        eevee.use_gtao = True
    if hasattr(eevee, "use_shadows"):
        eevee.use_shadows = True
    if hasattr(eevee, "shadow_resolution_scale"):
        eevee.shadow_resolution_scale = 0.75


def add_area_light(scene, col, name, loc, target, energy, size_x, size_y=None, color=(1, 1, 1), cast_shadow=True):
    if energy <= 0:
        return None
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.shape = "RECTANGLE" if size_y else "SQUARE"
    ld.size = size_x
    if size_y:
        ld.size_y = size_y
    if hasattr(ld, "use_shadow"):
        ld.use_shadow = cast_shadow
    ob = bpy.data.objects.new(name, ld)
    col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_classroom_lights(scene, col, preset_name="bright_daytime_classroom"):
    _, cfg = resolve(preset_name)
    apply_color_management(scene, preset_name)

    # 1. Motivated Sun / Moonlight streaming through West Bay Windows (x = -11)
    if cfg["sun_energy"] > 0:
        sd = bpy.data.lights.new("ClassSun", type="SUN")
        sd.energy = cfg["sun_energy"]
        sd.angle = cfg["sun_angle"]
        sd.color = cfg["sun_color"]
        so = bpy.data.objects.new("ClassSun", sd)
        col.objects.link(so)
        so.location = (-18.0, -3.0, 12.0)
        so.rotation_euler = Vector(cfg["sun_dir"]).to_track_quat("-Z", "Y").to_euler()

    # 2. Cool/Daylight Sky Portals just outside West Windows
    for idx, wy in enumerate((-6.3, 0.0, 6.3)):
        add_area_light(
            scene, col, f"WindowPortal_{idx}",
            (-10.4, wy, 5.8), (2.0, wy, 2.2),
            cfg["window_energy"], 3.4, 3.2, cfg["window_color"], cast_shadow=(idx == 0)
        )

    # 3. Soft Overhead Ceiling Bounce (no shadow spam -> keeps RX 590 fast and room readable)
    for idx, (cx, cy) in enumerate(((-4.5, -4.5), (4.5, -4.5), (-4.5, 3.5), (4.5, 3.5))):
        add_area_light(
            scene, col, f"CeilingFill_{idx}",
            (cx, cy, 9.8), (cx, cy, 0.0),
            cfg["ceiling_energy"], 4.2, 2.2, cfg["ceiling_color"], cast_shadow=False
        )

    # 4. Motivated Magic Blackboard Glow (for Mystery preset)
    if cfg["board_glow"] > 0:
        add_area_light(
            scene, col, "BlackboardMagicGlow",
            (0.0, -9.1, 5.2), (0.0, -1.0, 2.6),
            cfg["board_glow"], 7.5, 2.6, cfg.get("board_glow_color", (0.35, 0.96, 0.85)), cast_shadow=True
        )
        # Subtle warm teacher desk lamp accent on mystery beat
        add_area_light(
            scene, col, "TeacherDeskAccent",
            (7.8, -4.2, 5.2), (7.8, -4.2, 2.55),
            45.0, 1.6, 1.6, (1.0, 0.84, 0.58), cast_shadow=False
        )

    # 4b. Board wash: a soft shadowless light in front of the teaching wall (see the module docstring)
    if cfg.get("board_fill", 0) > 0:
        add_area_light(
            scene, col, "BoardWash",
            (0.0, -3.5, 9.4), (0.0, -9.8, 5.2),
            cfg["board_fill"], 9.0, 3.0, cfg.get("board_fill_color", (1.0, 0.97, 0.92)), cast_shadow=False
        )

    # 5. Subtle Rim Separation Light
    add_area_light(
        scene, col, "ActorRim",
        (0.0, -9.0, 7.8), (0.0, -2.0, 3.2),
        cfg["rim_energy"], 7.5, 1.8, cfg["rim_color"], cast_shadow=False
    )
