"""Render the Style 02 hair evidence in Blender, then lay out sheets with host Pillow."""
import argparse
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "renders" / "phase_1a" / "hairstyles"
KAI = "hair-s02-kai-layered"
STYLES = [
    (KAI, "Kai layered", "#493229"),
    ("hair-s02-long-layered", "Nora long layered", "#704335"),
    ("hair-s02-teacher", "Vance swept-back", "#423A37"),
    ("hair-s02-short-textured", "Short textured", "#503B31"),
    ("hair-s02-side-part", "Side part", "#513B34"),
]
LINEUP = [(0, 7, "Front"), (-38, 9, "Three-quarter"), (-90, 6, "Profile"), (180, 8, "Back")]
TURN = [*LINEUP[:3], (-138, 8, "Rear three-quarter"), LINEUP[3],
        (125, 10, "Opposite rear"), (44, 8, "Opposite three-quarter"), (-12, 90, "Crown")]
# the story's head range (persona.py / walk.py keys stay within about 12 deg of pitch)
POSES = [(0, 0, 0, "Neutral"), (-25, -12, -7, "Turn left / look down"),
         (25, 10, 6, "Turn right / look up")]


def _settings(qa, bpy, engine):
    from style02_materials import TOKENS

    scene = bpy.context.scene
    studio = TOKENS["studio"]["view"]
    scene.view_settings.view_transform = studio["transform"]
    scene.view_settings.look = studio["look"]
    scene.view_settings.exposure = studio["exposure"]
    scene.view_settings.gamma = studio["gamma"]
    scene.render.engine = engine
    if engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = 14
        scene.cycles.use_denoising = True
        scene.render.compositor_device = "CPU"
    else:
        scene.eevee.taa_render_samples = 64
    scene.render.resolution_x = 320
    scene.render.resolution_y = 320
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    world = scene.world
    world.node_tree.nodes["Background"].inputs[0].default_value = (.20, .205, .21, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .75
    scene.render.film_transparent = True
    for name, location, power, size in (
        ("Soft key", (-3.8, 4.5, 5.6), 760, 5.0),
        ("Soft fill", (3.1, -3.7, 2.8), 325, 4.5),
    ):
        lamp = bpy.data.lights.new(name, "AREA")
        lamp.energy = power
        lamp.shape = "DISK"
        lamp.size = size
        obj = bpy.data.objects.new(name, lamp)
        qa.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (-obj.location).to_track_quat("-Z", "Y").to_euler()
    camera = bpy.data.objects.new("Study camera", bpy.data.cameras.new("Study camera"))
    qa.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.73
    scene.camera = camera
    return scene, camera


def _camera(camera, yaw, pitch, long_hair, pose):
    from mathutils import Vector

    yaw, pitch = map(math.radians, (yaw, pitch))
    camera.data.ortho_scale = (3.46 if pose else 3.16) if long_hair else 2.73
    target = Vector((0, 0, (-.51 if long_hair else -.38) if pitch < 1.4 else 0))
    direction = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    camera.location = target + 8 * direction
    camera.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()


def _test(bpy, build, collection):
    from mathutils import Euler, Vector
    from mathutils.bvhtree import BVHTree
    from style02_import import _make_capsule_head

    def bvh(mesh):
        return BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices for p in mesh.polygons])

    toward_back = Vector((0, -1, 0))
    torso_bounds = [Vector((x, y, z)) for z in (-2.58, -.58)
                    for x, y in ((-1, -.5), (1, -.5), (1, .5), (-1, .5))]
    torso = BVHTree.FromPolygons(torso_bounds,
                                [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)])
    for variant in ("H1", "H2"):
        head = _make_capsule_head("Geometry test", collection, None, variant)
        skin = bvh(head.data)
        bpy.data.objects.remove(head, do_unlink=True)
        for hair_id, _, color in STYLES:
            objects = build(hair_id, color, collection, variant, name=hair_id)
            count = 0
            for obj in objects:
                assert obj.parent is None and obj.matrix_basis.is_identity
                assert list(obj.users_collection) == [collection] and obj.type == "MESH"
                obj.data.calc_loop_triangles()
                count += len(obj.data.loop_triangles)
                assert all(math.isfinite(v) for vertex in obj.data.vertices for v in vertex.co)
                for vertex in obj.data.vertices:
                    x, y, z = vertex.co
                    if abs(x) < .42 and y > 0 and -.68 < z < .32:
                        hit = skin.ray_cast(Vector((x, 2, z)), toward_back)[0]
                        assert hit and y <= hit.y + .001, (hair_id, variant, "face", tuple(vertex.co))
            assert 0 < count <= 30000, (hair_id, variant, count)
            # Sample the real scalp across the crown, upper sides and rear.
            hair = bvh(objects[0].data)
            for degrees in range(0, 360, 7):
                a = math.radians(degrees)
                for z in (.54, .58, .609, .619, .628, .637):
                    origin = Vector((2 * math.sin(a), 2 * math.cos(a), z))
                    ray = Vector((-origin.x, -origin.y, 0)).normalized()
                    skin_dist = skin.ray_cast(origin, ray)[3]
                    hair_dist = hair.ray_cast(origin, ray)[3]
                    if skin_dist is not None:
                        assert hair_dist is not None and hair_dist < skin_dist, (hair_id, variant, degrees, z)
            if hair_id == STYLES[1][0]:
                mesh = objects[0].data
                coords = [v.co for v in mesh.vertices]
                polys = [p.vertices for p in mesh.polygons]
                deep = [v for v in coords if v.z < -.58]
                depth = min(v.z for v in deep)
                assert -1.48 < depth < -1.30, (variant, depth)      # shoulder-blade length
                assert all(abs(v.y) > .52 for v in deep), (hair_id, variant, "rest clearance")
                for yaw, pitch, roll, label in POSES:
                    matrix = Euler(tuple(map(math.radians, (pitch, roll, yaw)))).to_matrix()
                    posed = [matrix @ v for v in coords]
                    # Hair lies close to the neck (readable long hair); a shallow graze under 0.2 stud into the
                    # top of the torso is accepted when the head tips back, anything deeper is a failure.
                    depth_in = max((min(1 - abs(x), .5 - abs(y), -.58 - z) for x, y, z in posed
                                    if abs(x) < 1 and abs(y) < .5 and z < -.58), default=0.0)
                    assert depth_in < .2, (variant, label, round(depth_in, 3))
                    print(f"DRAPE {variant} {label}: torso graze {depth_in:.2f} (rest tip {depth:.2f})", flush=True)
            print(f"FIT {variant}  {hair_id}  {count:,} triangles", flush=True)
            for obj in objects:
                bpy.data.objects.remove(obj, do_unlink=True)
    try:
        build("hair-unknown", "#493229", collection)
    except ValueError:
        print("Unknown id raises ValueError.", flush=True)
    else:
        raise AssertionError("Expected ValueError for unknown hairstyle")


def _render(args):
    import bpy
    from mathutils import Euler

    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT / "blender"))
    from style02_hair import build
    from style02_import import _build_fluffy_hair, _head_material, _make_capsule_head, _solid_material
    from style02_materials import token_mat

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    collection = bpy.context.collection
    if args.mode in ("test", "full"):
        _test(bpy, build, collection)
    if args.mode == "test":
        return
    frames = OUTPUT / "frames" / args.take
    frames.mkdir(parents=True, exist_ok=True)
    scene, camera = _settings(collection, bpy, args.engine)
    face = ROOT / "assets" / "style02" / "faces_v11" / "F1" / "neutral.png"
    skin = _head_material("F1 neutral", "#BE957B", str(face))
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -1.58))
    torso = bpy.context.object
    torso.name = "Neutral study torso"
    torso.dimensions = 2, 1, 2
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    torso.data.materials.append(token_mat("Neutral torso", "cotton", "#777675"))
    bevel = torso.modifiers.new("Shoulder break", "BEVEL")
    bevel.width, bevel.segments = .035, 4
    torso.modifiers.new("Face normals", "WEIGHTED_NORMAL")

    def bust(style, variant="H1", legacy=False):
        for obj in list(collection.objects):
            if obj.type == "MESH" and obj != torso:
                bpy.data.objects.remove(obj, do_unlink=True)
        hair_id, _, color = style
        head = _make_capsule_head("Study head " + variant, collection, skin, variant)
        if legacy:
            material = _solid_material("Original hair response", color, roughness=.52, specular=.38)
            parts = [_build_fluffy_hair("Legacy fluffy", collection, material)]
        else:
            parts = build(hair_id, color, collection, variant)
        for part in parts:
            part.parent = head
        return head

    def snap(name, yaw, pitch, long_hair=False, pixels=320, pose=False):
        _camera(camera, yaw, pitch, long_hair, pose)
        scene.render.resolution_x = scene.render.resolution_y = pixels
        scene.render.filepath = str(frames / (name + ".png"))
        bpy.ops.render.render(write_still=True)

    bust(STYLES[0])
    angles = TURN if args.mode != "quick" else [TURN[i] for i in (0, 1, 2, 4, 7)]
    for i, (yaw, pitch, _) in enumerate(angles):
        snap(f"kai_{i}", yaw, pitch)
    if args.mode != "full":
        return
    for j, style in enumerate(STYLES[1:], start=1):
        bust(style)
        for i, (yaw, pitch, _) in enumerate(LINEUP):
            snap(f"style_{j}_{i}", yaw, pitch, long_hair=j == 1)
    bust(STYLES[0], "H2")
    for i, (yaw, pitch, _) in enumerate(LINEUP):
        snap(f"h2_{i}", yaw, pitch)
    bust(STYLES[0], legacy=True)
    snap("old", *LINEUP[1][:2], pixels=600)
    bust(STYLES[0])
    snap("new", *LINEUP[1][:2], pixels=600)
    for name, style in (("kai", STYLES[0]), ("nora", STYLES[1])):
        head = bust(style)
        if name == "nora":
            snap("pose_nora_0", *LINEUP[1][:2], long_hair=True, pose=True)
            snap("pose_nora_rear_0", 145, 7, long_hair=True, pose=True)
        for i, (yaw, pitch, bank, _) in enumerate(POSES[1:], start=1):
            head.rotation_euler = Euler(tuple(map(math.radians, (pitch, bank, yaw))))
            snap(f"pose_{name}_{i}", *LINEUP[1][:2], long_hair=name == "nora", pose=True)
            if name == "nora":
                snap(f"pose_nora_rear_{i}", 145, 7, long_hair=True, pose=True)


def _sheets(args):
    from PIL import Image, ImageDraw, ImageFont

    folder = OUTPUT / "frames" / args.take
    font = ImageFont.load_default(size=17)
    title_font = ImageFont.load_default(size=26)
    small_font = ImageFont.load_default(size=14)
    neutral = (159, 161, 164)

    def sheet(filename, title, subtitle, rows, tile_size=310):
        cols = max(map(len, rows))
        step = min(tile_size, 1240 // cols)
        height = step + 32
        width = 24 + cols * step
        board = Image.new("RGB", (width, 91 + height * len(rows)), "#22252B")
        draw = ImageDraw.Draw(board)
        draw.text((16, 14), title, fill="#F5F2EC", font=title_font)
        draw.text((17, 51), subtitle, fill="#BDC2C9", font=small_font)
        for j, row in enumerate(rows):
            for i, (file, label) in enumerate(row):
                xy = (14 + i * step, 75 + j * height)
                with Image.open(folder / (file + ".png")) as raw:
                    raw = raw.convert("RGBA")
                    bg = Image.new("RGBA", raw.size, neutral + (255,))
                    tile = Image.alpha_composite(bg, raw).convert("RGB")
                tile = tile.resize((step - 6, step - 6), Image.Resampling.LANCZOS)
                board.paste(tile, xy)
                draw.text((xy[0], xy[1] + step + 2), label, fill="#E9E6E0", font=font)
        board.save(OUTPUT / (filename + ".png"))

    if args.mode == "quick":
        angles = [TURN[i] for i in (0, 1, 2, 4, 7)]
        labels = [(f"kai_{i}", angle[2]) for i, angle in enumerate(angles)]
        sheet(args.take, "Kai | hair development", "H1 / F1 neutral", [labels[:3], labels[3:]])
        return
    labels = [(f"kai_{i}", angle[2]) for i, angle in enumerate(TURN)]
    sheet("kai_turnaround", "Kai | swept layered crop", "H1 / F1 neutral", [labels[:4], labels[4:]])
    if args.mode == "hero":
        return
    lineup = [[(f"kai_{i}", f"Kai / {TURN[i][2]}") for i in (0, 1, 2, 4)]]
    lineup.extend([(f"style_{j}_{i}", f"{name} / {('Front', '3/4', 'Side', 'Back')[i]}")
                   for i in range(4)] for j, (_, name, _) in enumerate(STYLES[1:], 1))
    sheet("lineup", "Style 02 | hairstyle lineup", "H1 / F1 neutral  |  Front, three-quarter, profile and back",
          lineup)
    sheet("before_after", "Kai | the same shot, two hair builds", "H1 / F1 neutral  |  Matched pose, camera and lights",
          [[("old", "Before / legacy fluffy"), ("new", "After / layered sweep")]], tile_size=600)
    sheet("kai_h2_fit", "Kai | H2 fit", "H2 soft block with the same F1 neutral face",
          [[(f"h2_{i}", angle[2]) for i, angle in enumerate(LINEUP)]])
    sheet("head_tilt_turn", "Hair | head tilt and turn", "H1 / F1 neutral  |  Torso stays fixed",
          [[(neutral, f"{name} / neutral"), *[(f"pose_{key}_{i}", pose[3])
            for i, pose in enumerate(POSES[1:], 1)]]
           for key, neutral, name in (("kai", "kai_1", "Kai"), ("nora", "pose_nora_0", "Nora"),
                                      ("nora_rear", "pose_nora_rear_0", "Nora rear"))])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("quick", "hero", "full", "test"))
    parser.add_argument("--sheets", action="store_true")
    parser.add_argument("--take", default="final")
    parser.add_argument("--engine", choices=("BLENDER_EEVEE", "CYCLES"), default="BLENDER_EEVEE")
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    (_sheets if options.sheets else _render)(options)
