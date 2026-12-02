"""Generate two small Cycles CPU swatch stills with Blender 5.3."""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_art_direction import ROOT, TOKENS, read_json, validate


def linear(hex_color):
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
                 for c in channels) + (1.0,)


def material(name, recipe):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes.get("Principled BSDF")
    color = linear(recipe["base"])
    bsdf.inputs["Base Color"].default_value = color
    for key, socket in {
        "roughness": "Roughness", "metallic": "Metallic",
        "specular_ior_level": "Specular IOR Level", "transmission": "Transmission Weight",
        "anisotropic": "Anisotropic", "emission_strength": "Emission Strength",
    }.items():
        bsdf.inputs[socket].default_value = recipe.get(key, 0)
    bsdf.inputs["Emission Color"].default_value = color
    detail = {"cotton": (55, .015), "denim": (45, .02), "natural_wood": (7, .022),
              "chalkboard": (28, .012), "concrete": (12, .035)}
    if name in detail:
        scale, distance = detail[name]
        noise = tree.nodes.new("ShaderNodeTexNoise")
        coords = tree.nodes.new("ShaderNodeTexCoord")
        mapping = tree.nodes.new("ShaderNodeVectorMath")
        mapping.operation = "MULTIPLY"
        mapping.inputs[1].default_value = (1, .14, 4) if name == "natural_wood" else (1, 1, 1)
        noise.inputs["Scale"].default_value = scale
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .30
        bump.inputs["Distance"].default_value = distance
        tree.links.new(coords.outputs["Object"], mapping.inputs[0])
        tree.links.new(mapping.outputs[0], noise.inputs["Vector"])
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def target(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def area(name, location, energy, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.shape, data.size = energy, "DISK", size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    target(obj, (0, 0, 0))
    return data


def palette_still(scene, config, out):
    for obj in list(scene.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)
    scene.camera.location = (0, 0, 15)
    scene.camera.rotation_euler = (0, 0, 0)
    scene.camera.data.ortho_scale = 12
    scene.render.resolution_y = 720
    for lamp in bpy.data.lights:
        lamp.color = (1, 1, 1)
    for row, (family, roles) in enumerate(config["palettes"].items()):
        for col, (role, rgb) in enumerate(roles.items()):
            bpy.ops.mesh.primitive_plane_add(
                size=.80, location=((col - 5.5) * .93, (4 - row) * .89, 0))
            bpy.context.object.data.materials.append(
                material(f"{family}_{role}", {"base": rgb, "roughness": .8}))
    scene.render.filepath = str(out / "palette_render.png")
    bpy.ops.render.render(write_still=True)


def main():
    config = read_json(TOKENS)
    validate(config)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.compositor_device = "CPU"
    scene.cycles.samples = 20
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 6
    scene.render.resolution_x, scene.render.resolution_y = 960, 500
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    view = config["studio"]["view"]
    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = view["transform"]
    scene.view_settings.look = view["look"]
    scene.view_settings.exposure = view["exposure"]
    scene.view_settings.gamma = view["gamma"]

    scene.world = bpy.data.worlds.new("Neutral studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .21
    bpy.ops.object.camera_add(location=(0, -8, 14))
    scene.camera = bpy.context.object
    target(scene.camera, (0, 0, .28))
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 11.8
    bpy.ops.mesh.primitive_plane_add(size=200)
    bpy.context.object.data.materials.append(material("ground", {"base": "#9BA1A3", "roughness": .86}))

    samples = ("skin", "hair", "cotton", "denim", "natural_wood",
               "chalkboard", "brushed_metal", "glass", "concrete", "magic")
    for index, name in enumerate(samples):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.71,
                                            location=((index % 5 - 2) * 2.15, 1.6 - (index // 5) * 3.2, .72))
        obj = bpy.context.object
        obj.name = name
        obj.data.materials.append(material(name, config["materials"][name]))
        for face in obj.data.polygons:
            face.use_smooth = True
    key = area("Key", (-3, -4, 7), 1500, 5)
    fill = area("Fill", (3, 2, 5), 500, 4)
    out = ROOT / "renders/phase_1_1b"
    out.mkdir(exist_ok=True)
    for label, key_rgb, fill_rgb, fill_power in (
        ("neutral", (1, 1, 1), (1, 1, 1), 500),
        ("window", (1, .79, .60), (.55, .73, 1), 410),
    ):
        key.color, fill.color, fill.energy = key_rgb, fill_rgb, fill_power
        scene.render.filepath = str(out / f"swatches_{label}.png")
        bpy.ops.render.render(write_still=True)
    palette_still(scene, config, out)


if __name__ == "__main__":
    main()
