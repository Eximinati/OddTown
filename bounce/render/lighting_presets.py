"""Oddtown Studio — Motivated Classroom & Stylized Interior Lighting Presets (Phase 1B).

Supports:
- bright_daytime_classroom: Motivated warm window sunlight + cool sky fill + crisp shadows.
- dramatic_mystery_classroom: Cool twilight exterior + motivated magic blackboard glow + readable room fill.
- previous_standard_baseline: Legacy Standard view transform baseline for fair 3-way lighting comparison.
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


def apply_color_management(scene, preset_name="bright_daytime_classroom"):
    cfg = PRESETS.get(preset_name, PRESETS["bright_daytime_classroom"])
    scene.view_settings.view_transform = cfg["view_transform"]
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
    cfg = PRESETS.get(preset_name, PRESETS["bright_daytime_classroom"])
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
            cfg["board_glow"], 7.5, 2.6, (0.35, 0.96, 0.85), cast_shadow=True
        )
        # Subtle warm teacher desk lamp accent on mystery beat
        add_area_light(
            scene, col, "TeacherDeskAccent",
            (7.8, -4.2, 5.2), (7.8, -4.2, 2.55),
            45.0, 1.6, 1.6, (1.0, 0.84, 0.58), cast_shadow=False
        )

    # 5. Subtle Rim Separation Light
    add_area_light(
        scene, col, "ActorRim",
        (0.0, -9.0, 7.8), (0.0, -2.0, 3.2),
        cfg["rim_energy"], 7.5, 1.8, cfg["rim_color"], cast_shadow=False
    )
