"""Reusable stylized AgX lighting & render-quality presets for Oddtown Studio.

Designed for Blender 5.3 EEVEE (host GPU) and Cycles CPU (diagnostics),
avoiding washed-out Standard view transform and harsh ceiling overexposure.
"""
import bpy
from mathutils import Vector


PRESETS = {
    "bright_daytime_classroom": {
        "view_transform": "AgX",
        "look": "AgX - Medium High Contrast",
        "exposure": 0.55,
        "world_color": (0.78, 0.86, 0.96),
        "world_strength": 0.65,
        "sun_energy": 5.0,
        "sun_angle": 0.08,
        "sun_color": (1.0, 0.96, 0.88),
        "sun_dir": (0.55, 0.35, -0.76),
        "window_energy": 260.0,
        "window_color": (0.94, 0.97, 1.0),
        "ceiling_energy": 85.0,
        "ceiling_color": (1.0, 0.96, 0.90),
        "rim_energy": 110.0,
        "rim_color": (0.85, 0.92, 1.0),
    },
    "dramatic_mystery_classroom": {
        "view_transform": "AgX",
        "look": "AgX - High Contrast",
        "exposure": -0.25,
        "world_color": (0.12, 0.16, 0.26),
        "world_strength": 0.25,
        "sun_energy": 1.4,
        "sun_angle": 0.04,
        "sun_color": (0.68, 0.80, 1.0),
        "sun_dir": (0.65, 0.25, -0.72),
        "window_energy": 110.0,
        "window_color": (0.65, 0.78, 1.0),
        "ceiling_energy": 14.0,
        "ceiling_color": (0.85, 0.90, 1.0),
        "rim_energy": 135.0,
        "rim_color": (0.55, 0.95, 0.75),  # supernatural board/rim accent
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
    """Tune EEVEE settings safely for RX 590 / Blender 5.3 without crashing unsupported flags."""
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

    # 1. Directional Sun through east windows (x = -12)
    sd = bpy.data.lights.new("ClassSun", type="SUN")
    sd.energy = cfg["sun_energy"]
    sd.angle = cfg["sun_angle"]
    sd.color = cfg["sun_color"]
    so = bpy.data.objects.new("ClassSun", sd)
    col.objects.link(so)
    so.location = (-16.0, -4.0, 14.0)
    so.rotation_euler = Vector(cfg["sun_dir"]).to_track_quat("-Z", "Y").to_euler()

    # 2. Soft window bounce area lights (east wall x=-11.5)
    for idx, wy in enumerate((-5.0, 2.0)):
        add_area_light(
            scene, col, f"WindowFill_{idx}",
            (-11.2, wy, 6.2), (0.0, wy, 2.5),
            cfg["window_energy"], 4.8, 3.6, cfg["window_color"], cast_shadow=(idx == 0)
        )

    # 3. Soft ceiling fixture fills (no shadow spam -> keeps RX 590 fast and clean)
    for idx, (cx, cy) in enumerate(((-4.5, -2.5), (4.5, -2.5), (-4.5, 4.5), (4.5, 4.5))):
        add_area_light(
            scene, col, f"CeilingFill_{idx}",
            (cx, cy, 11.1), (cx, cy, 0.0),
            cfg["ceiling_energy"], 3.8, 1.4, cfg["ceiling_color"], cast_shadow=False
        )

    # 4. Subtle blackboard / character rim light from front-top
    add_area_light(
        scene, col, "HeroRim",
        (0.0, 10.6, 8.2), (0.0, 2.0, 3.2),
        cfg["rim_energy"], 8.0, 1.8, cfg["rim_color"], cast_shadow=False
    )
