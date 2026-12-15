"""Measure original and current Nora hair against the posed outfit, without rendering."""
from collections import Counter
from math import radians
from pathlib import Path
import os
import subprocess
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "fbe36194edf543ddc6d9474bb6f40ae1903e5f9b"
LIMIT = .02
sys.dont_write_bytecode = True


def poses():
    import act
    import aim
    import anim
    import persona
    import style02_cast
    import walk

    nora = anim.Actor("Nora")
    persona.attach(nora, style02_cast.load_record("nora"), 3.)
    end = walk.walk(nora, 0., 0., 8., gait=persona.walk_gait(nora, "walk"), stop_at_end=False)
    point = aim.solve_point(anim.Actor("Nora"), 0., (0., 5., 5.), side="r")
    return {
        "neutral": {}, "walk mid-stride": nora.sample(end / 2),
        "head turn -45": {"head.turn": -45}, "head turn +45": {"head.turn": 45},
        "head turn -90": {"head.turn": -90}, "head turn +90": {"head.turn": 90},
        "head down 25": {"head.nod": 25}, "head up 25": {"head.nod": -25},
        "both arms raised": act.POSES["both_arms_up"],
        "right arm point": point["channels"] | {"head.turn": point["head.turn"], "head.nod": point["head.nod"]},
    }


def shells(obj, graph):
    from mathutils.bvhtree import BVHTree

    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh()
    try:
        verts = [v.co.copy() for v in mesh.vertices]
        adjacent = [set() for _ in verts]
        for edge in mesh.edges:
            first, second = edge.vertices
            adjacent[first].add(second)
            adjacent[second].add(first)
        components = {}
        for index in range(len(verts)):
            if index in components:
                continue
            pending = [index]
            components[index] = index
            while pending:
                for other in adjacent[pending.pop()]:
                    if other not in components:
                        components[other] = index
                        pending.append(other)
        polygons = {}
        for poly in mesh.polygons:
            face = tuple(poly.vertices)
            polygons.setdefault(components[face[0]], []).append(face)
        for faces in polygons.values():
            ids = sorted({i for face in faces for i in face})
            remap = {old: new for new, old in enumerate(ids)}
            points = [verts[i] for i in ids]
            edges = Counter(tuple(sorted((face[i - 1], v))) for face in faces for i, v in enumerate(face))
            closed = all(count == 2 for count in edges.values())
            yield (BVHTree.FromPolygons(points, [tuple(remap[i] for i in f) for f in faces]),
                   tuple(min(p[d] for p in points) for d in range(3)),
                   tuple(max(p[d] for p in points) for d in range(3)), closed)
    finally:
        evaluated.to_mesh_clear()


def depth(point, colliders):
    from mathutils import Vector

    deepest = 0.
    for tree, low, high, closed in colliders:
        if not all(lo <= v <= hi for v, lo, hi in zip(point, low, high)):
            continue
        hit, normal, _, distance = tree.find_nearest(point)
        if hit is None or distance <= deepest:
            continue
        if not closed:
            inside = (point - hit).dot(normal) < 0
        else:
            direction = Vector((.317, .819, .479)).normalized()
            start, count = point, 0
            while True:
                hit, _, _, _ = tree.ray_cast(start, direction)
                if hit is None:
                    break
                count += 1
                start = hit + direction * 1e-5
            inside = count % 2
        if inside:
            deepest = distance
    return deepest


def measure(rig, hair_objects, samples, diagnose=False):
    import anim
    import bpy

    results = {}
    graph = bpy.context.evaluated_depsgraph_get()
    garments = [rig["parts"][name] for name in ("Torso", "Left Arm", "Right Arm")]
    for garment in tuple(garments):
        garments.extend(child for child in garment.children if child.type == "MESH" and child not in hair_objects)
    colliders = [(obj, list(shells(obj, graph))) for obj in garments]
    for label, channels in samples.items():
        pose = dict.fromkeys(anim.ALL, 0.) | anim._expand(channels)
        for name, euler in anim.joint_eulers(pose).items():
            joint = rig["joints"][name]
            joint.rotation_mode = anim.JOINT_ORDER[name]
            joint.rotation_euler = euler
        bpy.context.view_layer.update()
        worst, details = 0., None
        for obj in hair_objects:
            hair = obj.evaluated_get(graph)
            for garment, volumes in colliders:
                to_local = garment.matrix_world.inverted() @ hair.matrix_world
                value, index = max((depth(to_local @ vertex.co, volumes), vertex.index) for vertex in hair.data.vertices)
                if value > worst:
                    worst, details = value, (obj.name, index, tuple(obj.data.vertices[index].co), garment.name)
        if diagnose and worst > LIMIT:
            print(f"Over limit ({label}): {details}")
        results[label] = worst
    return results


def check():
    from unittest.mock import patch

    sys.path[:0] = [str(ROOT / sub) for sub in ("blender", "bounce/core", "bounce/moves")]
    import style02_cast

    source = subprocess.check_output(["git", "cat-file", "blob", BASELINE], cwd=ROOT)
    baseline = types.ModuleType("baseline_hair")
    exec(compile(source, f"git:{BASELINE}", "exec"), vars(baseline))
    samples = poses()
    face = ROOT / "assets/style02/faces_v11/F1/neutral.png"

    def build_and_measure(name, verify_binding=False):
        import bpy

        rig = style02_cast.import_cast("nora", name=name, face_path=str(face), accessories=[])
        hair = [obj for obj in rig["parts"]["Head"].children if obj.type == "MESH"]
        fall = next(obj for obj in hair if obj.name == name + "_hair")
        rear_edge = min(v.co.y for v in fall.data.vertices if v.co.z < -.60)
        if verify_binding:
            graph = bpy.context.evaluated_depsgraph_get()
            neck = rig["joints"]["Head"]
            tip = min(fall.data.vertices, key=lambda v: v.co.z).index

            def tip_world():
                bpy.context.view_layer.update()
                mesh = fall.evaluated_get(graph)
                return mesh.matrix_world @ mesh.data.vertices[tip].co

            neutral = tip_world()
            if (neutral - fall.matrix_world @ fall.data.vertices[tip].co).length > 1e-4:
                raise RuntimeError("Binding shifts the authored rest shape")
            neck.rotation_euler.z = radians(90)
            if (tip_world() - neutral).length > 1e-4:
                raise RuntimeError("Lower fall tip does not follow the torso")
            neck.rotation_euler.z = 0.
            bpy.context.view_layer.update()
        return measure(rig, hair, samples, diagnose=verify_binding), rear_edge

    with patch.object(style02_cast, "style02_hair", baseline):
        before, old_edge = build_and_measure("Nora baseline")
    after, new_edge = build_and_measure("Nora current", verify_binding=True)
    print(f"{'Pose':<20} {'Before':>8} {'After':>8}  (studs)")
    for label in samples:
        print(f"{label:<20} {before[label]:8.4f} {after[label]:8.4f}")
    print(f"Rear edge below head-local z=-0.60: {old_edge:.4f} -> {new_edge:.4f} stud (head-local Y)")
    if max(after.values()) > LIMIT:
        raise RuntimeError(f"Hair penetration exceeds {LIMIT:.2f} stud")


if __name__ == "__main__":
    if "bpy" in sys.modules or "--python" in sys.argv:
        check()
    else:
        sys.path.insert(0, str(ROOT))
        from settings import blender_exe

        command = [blender_exe(), "-b", "--factory-startup", "--python-exit-code", "1", "--python", __file__]
        raise SystemExit(subprocess.call(command, cwd=ROOT, env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"}))
