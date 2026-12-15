"""Render the classroom and matched studies through the production set entry."""
import argparse
import importlib.util
import json
import math
from pathlib import Path
import sys
import time
from unittest.mock import patch

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
RENDER = ROOT / "bounce/render"
OUT = ROOT / "renders/phase_1a"
sys.path[:0] = [str(ROOT / "blender"), str(RENDER)]
sys.dont_write_bytecode = True

import lighting_presets
import proplib
import school_props as props
import sets

# Names, camera, target, focal length. Comparison stations are framed relative to their anchors.
VIEWS = {
    "entrance": ((10.39,-6.55,5.60), (-3.8,-2.20,3.47), 19),
    "teaching": ((2.6,11.5,5.6), (0,-6.9,4.3), 25),
    "reverse": ((-4,-9.1,6.3), (2,6,3.8), 24),
    "windows": ((4.1,-4.6,6.75), (-10.1,.8,4.9), 23),
    "teacher": ((10.60,.03,4.85), (7.78,-4.18,1.72), 35),
    "student": ((-3.10,4.47,3.77), (-6.65,1.52,1.51), 32),
    "story": ((-4.06,3.41,4.02), (-6.62,1.04,1.72), 36),
    "board": ((-5.83,-6.65,4.62), (-3.43,-9.61,3.84), 41),
    "clock": ((-.45,-6.48,8.77), (0,-9.68,8.45), 44),
    "door": ((6.0,-4.43,4.37), (11,-6.78,3.72), 23),
    "floor_plan": ((1.25,-.32,38), (1.25,-.32,0), 0),
    "phone": ((3.5,4.5,5.7), (0,-7.8,4.4), 24),
    "furniture": ((-3.16,4.97,3.68), (-6.6,1.46,1.34), 30),
    "mug": ((7.24,-1.78,4.18), (6.76,-3.83,2.94), 45),
    "pizza": ((9.58,.40,5.87), (8.0,-4.46,3.72), 35),
    "pizza_landing": ((10.23,.65,5.24), (7.80,-4.36,3.25), 32),
    "lineup": ((.25,2.51,8.67), (0,-.70,2.70), 32),
}
VIEWS["teaching_match"] = VIEWS["teaching"]
VIEWS["pizza_empty"] = VIEWS["pizza"]
PROPS = {"mug", "pizza", "pizza_empty", "lineup"}
HERO_PROPS = PROPS - {"lineup"}


def build_set(scene, old):
    if not old:
        return sets.build("classroom", scene)
    snapshot = OUT / "classroom/_old_set"
    original = importlib.util.spec_from_file_location
    loader = original("old_class_lights", snapshot / "lighting_presets.py")
    lights = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(lights)

    def from_path(name, path):
        spec = original(name, snapshot / "classroom.py" if name == "setlib_classroom" else path)
        if name == "setlib_classroom":
            execute = spec.loader.exec_module
            def execute_at_original_root(module):
                module.__file__ = str(RENDER / "setlib/classroom.py")
                execute(module)
            spec.loader.exec_module = execute_at_original_root
        return spec

    with patch.object(importlib.util, "spec_from_file_location", from_path), \
            patch.dict(sys.modules, lighting_presets=lights):
        return sets.build("classroom", scene)


def studio(scene, target, old=False, scale=1):
    for ob in scene.objects:
        if ob.type == "LIGHT":
            ob.hide_render = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.world = bpy.data.worlds.get("Neutral study world") or bpy.data.worlds.new("Neutral study world")
    scene.world.use_nodes = True
    bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (.44, .44, .44, 1)
    bg.inputs[1].default_value = .35
    x, y, z = target
    sign = -1 if old else 1
    for name, delta, watts, size in (
        ("Study key", (-2.4, 1.8, 5.2), 640, 3.7),
        ("Study fill", (3.2, -2.0, 3.2), 155, 3.6),
    ):
        dx, dy, dz = delta
        lighting_presets.add_area_light(scene, scene.collection, name,
            (x + dx*scale, y + dy*scale*sign, z + dz*scale), target,
            watts*scale**2, size*scale)


def triangles(objects):
    count, unique = 0, set()
    for ob in objects:
        if ob.type not in {"MESH", "CURVE", "FONT"}:
            continue
        if ob.type == "MESH":
            unique.add(ob.original.data.name)
        me = ob.to_mesh()
        me.calc_loop_triangles()
        count += len(me.loop_triangles)
        ob.to_mesh_clear()
    return count, len(unique)


def check_build(scene, old):
    dg = bpy.context.evaluated_depsgraph_get()
    count, unique = triangles(item.object for item in dg.object_instances)
    print(f"SET_TRIANGLES {count} / {unique} unique mesh datablocks", flush=True)
    if old:
        return
    assert count < 400_000
    clock = scene.objects["Clock_Hand_Second"]
    assert clock.parent.name == "Classroom clock"
    assert len(sets.OCCLUDERS) == 22
    assert all(any(g["n"] == n for g in sets.CUTAWAYS)
               for n in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,-1)))
    for name in ("Student desk","Student chair"):
        first = scene.objects[f"{name} 1"]
        prev = {o.data for o in first.children if o.type == "MESH"}
        for i in range(2,10):
            assert {o.data for o in scene.objects[f"{name} {i}"].children if o.type == "MESH"} == prev
        count, _ = triangles(o.evaluated_get(dg) for o in first.children if o.type == "MESH")
        print(f"{name.upper()}_TRIANGLES {count}", flush=True)
    metadata = json.loads((RENDER / "setlib/classroom.json").read_text(encoding="utf8"))
    bounds = metadata["stage"]
    for ob in metadata["obstacles"]:
        assert any(ob[axis][0] >= bounds[axis][1] or ob[axis][1] <= bounds[axis][0] for axis in ("x","y")), ob
    for side in range(1,10,3):
        desk_row = metadata["obstacles"][(side-1)*2:side*2+4:2]
        assert len(desk_row) == 3
        for a,b in zip(desk_row,desk_row[1:]):
            assert abs(b["x"][0] - a["x"][1] - 4.15) < 1e-6
    print("LAYOUT 22 occluders, clear stage, 4.15-stud main aisles and linked desk/chair parts", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("views", nargs="*", choices=list(VIEWS) + ["all"])
    parser.add_argument("--old", action="store_true")
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--suffix", default="")
    parser.add_argument("--width", type=int, default=920)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not 1 <= args.width <= 1280:
        parser.error("width must be between 1 and 1280")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    build_set(scene, args.old)
    check_build(scene, args.old)
    scene.render.engine = "CYCLES" if args.cpu else "BLENDER_EEVEE"
    if args.cpu:
        scene.cycles.device = "CPU"
        scene.cycles.samples = 7
        scene.cycles.use_denoising = True
        scene.render.compositor_device = "CPU"
    else:
        lighting_presets.configure_eevee_quality(scene, 24)
    cam_data = bpy.data.cameras.new("Classroom study")
    cam = bpy.data.objects.new("Classroom study", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.image_settings.file_format = "PNG"
    views = list(VIEWS) if not args.views or "all" in args.views else args.views
    if args.old and (not args.views or "all" in args.views):
        views = ["entrance","teaching","reverse","windows","furniture","teaching_match"]
    original = {ob:ob.hide_render for ob in scene.objects}
    baseline = (scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure)
    production_world = scene.world
    cam_data.clip_end = 1500
    for name in views:
        if not args.old:
            chair = bpy.data.objects["Student chair 1"]
            chair.location.y, chair.rotation_euler.z = 2.58, math.radians(14)
        for ob, hide in original.items():
            ob.hide_render = hide
        scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure = baseline
        scene.world = production_world
        loc, at, focal = VIEWS[name]
        if args.old:
            loc, at = [(x, -y, z) for x, y, z in (loc, at)]
            if name == "furniture":
                loc, at = [(x+.8, y+3, z) for x, y, z in (loc, at)]
        cam.location = loc
        cam.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat("-Z", "Y").to_euler() if focal else (0,0,0)
        cam_data.type = "PERSP" if focal else "ORTHO"
        cam_data.lens = focal or 35
        cam_data.ortho_scale = 29.5
        sets.update_cutaways(loc)
        study_objects = floor_plan(scene) if not focal else []
        if name == "furniture" or name in PROPS:
            study_objects = stage_study(name, scene, at, args.old)
        if name == "teaching_match":
            before = set(scene.objects)
            studio(scene, (0, 1.5 if args.old else -1.5, 3.6), args.old, 1.20)
            study_objects = set(scene.objects) - before
        if name == "pizza_landing":
            before = set(scene.objects)
            drop = proplib.build("pizza_box")
            drop.location, drop.rotation_euler.z = (8,-4.4,2.55), math.radians(-35)
            study_objects = set(scene.objects) - before
        if name in HERO_PROPS:
            dg = bpy.context.evaluated_depsgraph_get()
            count, _ = triangles(o.evaluated_get(dg) for o in study_objects if o.type in {"MESH","FONT","CURVE"})
            print(f"{name.upper()}_TRIANGLES {count-2}", flush=True)
        w = 540 if name == "phone" else args.width
        scene.render.resolution_x = w
        scene.render.resolution_y = 960 if name == "phone" else round(w * (1.0 if not focal else .74 if name in {"furniture","pizza","pizza_empty"} else .68))
        scene.render.resolution_percentage = 100
        folder = "furniture" if name == "furniture" else "props" if name in PROPS else "classroom"
        path = OUT / folder / f"{name}{'_before' if args.old else ''}{args.suffix}.png"
        path.parent.mkdir(exist_ok=True, parents=True)
        scene.render.filepath = str(path)
        t = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        print(f"STUDY {name} {time.perf_counter()-t:.2f}s", flush=True)
        for ob in study_objects:
            bpy.data.objects.remove(ob, do_unlink=True)


def diagram_text(body, x, y, z, size, mat):
    label = props.label(body, (x,y,z), size, mat)
    label.rotation_euler.z = 0
    return label


def floor_plan(scene):
    before = set(scene.objects)
    for ob in before:
        if ob.get("classroom_exterior"):
            ob.hide_render = True
    # Leave the entry wall and leaf visible. Hide ceiling, doorway dressing above the plan and corridor return.
    d = json.loads((RENDER / "setlib/classroom.json").read_text(encoding="utf8"))
    scene.objects["ClassSun"].hide_render = True
    lighting_presets.add_area_light(scene,scene.collection,"Plan soft light",(0,0,17),(0,0,0),
                                      2600,19,19,cast_shadow=False)
    gold = props.surface("painted_metal","#9B5B22",emission_strength=.43)
    cyan = props.surface("painted_metal","#25756C",emission_strength=.52)
    white = props.surface("painted_metal","#F7EBD7",emission_strength=.67)
    ink = props.surface("painted_metal","#283941",emission_strength=.42)
    marks = sets.Batch("Plan linework")

    def outline(x0,x1,y0,y1,z,color):
        for x in (x0,x1):
            marks.box((x,(y0+y1)/2,z),(.035,y1-y0+.035,.013),color)
        for y in (y0,y1):
            marks.box(((x0+x1)/2,y,z),(x1-x0+.035,.035,.013),color)

    for obstacle in d["obstacles"]:
        h = obstacle["h"]
        outline(*obstacle["x"],*obstacle["y"],h+.03,gold)
    outline(*d["stage"]["x"],*d["stage"]["y"],.06,cyan)
    for x0,x1 in ((-5.375,-1.225),(1.225,5.375)):
        for x in (x0,x1):
            marks.box((x,4.2,2.61),(.045,.48,.018),ink)
        marks.box(((x0+x1)/2,4.2,2.61),(x1-x0,.043,.018),ink)
        marks.box(((x0+x1)/2,4.54,2.64),(2.10,.46,.02),ink)
        diagram_text("4.15 studs", (x0+x1)/2,4.54,2.661,.28,white)
    marks.box((-1.5,-5.9,.057),(4.34,.56,.028),ink)
    diagram_text("CLEAR ACTOR STAGE",-1.5,-5.9,.083,.281,white)
    for x in (5.16,6.7,8.24,9.78,11.30,12.84):
        marks.box((x,-6.5,.048),(.82,.031,.019),cyan)
    marks.box((13.69,-6.5,.048),(1.0,.031,.019),cyan)
    diagram_text("ENTRY  /  +X",13.44,-5.96,.079,.26,ink)
    diagram_text("TEACHING WALL  /  -Y",0,-10.85,.091,.34,ink)
    diagram_text("WINDOWS  /  -X",-11.72,3.45,.052,.31,ink).rotation_euler.z = math.pi/2
    diagram_text("REAR WALL  /  +Y",0,10.85,.077,.34,ink)
    marks.box((-.45,12.13,.08),(6.76,.61,.027),ink)
    diagram_text("ROOM 204  /  FLOOR PLAN",-.45,12.13,.101,.34,white)
    diagram_text("Gold outlines  /  obstacle footprints",0,-12.02,.077,.28,ink)
    marks.build()
    return set(scene.objects) - before


def stage_study(name, scene, target, old):
    before = set(scene.objects)
    studio(scene, target, old, .36 if name in HERO_PROPS else 1)
    keep = set()
    if name == "furniture":
        if old:
            keep.update(ob for ob in before if ob.name.split(".")[0] == "DeskUnit_0"
                        and ob.data.materials[0].name in {"CR_Oak","CR_Steel","CR_ChairSage"})
        else:
            chair = bpy.data.objects["Student chair 1"]
            chair.location.y, chair.rotation_euler.z = 2.02, 0
            for name_ in ("Student desk 1","Student chair 1"):
                root = bpy.data.objects[name_]
                keep.update([root,*root.children_recursive])
            # Inventory, shell and rack remain legible in the matched furniture study.
            for kind in ("Open notebook","Pencil","Zip pencil case","Water bottle","Canvas backpack"):
                for ob in tuple(keep):
                    if ob.name.split(".")[0] == kind:
                        keep.difference_update([ob,*ob.children_recursive])
    for ob in before:
        ob.hide_render = ob not in keep

    ground_z = 0 if name == "furniture" else 2.55
    ground = props.surface("painted_wall","#C7BCAF")
    sets.plane("Neutral study sweep",-1000,-1000,1000,1000,ground_z-.007,ground)
    if name == "mug":
        mug = proplib.build("mug")
        mug.location = (6.75,-3.83,ground_z)
        mug.rotation_euler.z = math.radians(-15)
    elif name in {"pizza","pizza_empty"}:
        pizza = proplib.build("pizza_box" if name == "pizza" else "pizza_box_open")
        pizza.location = (8,-4.4,ground_z)
        pizza.rotation_euler.z = math.radians(-14)
    elif name == "lineup":
        prop_lineup(ground_z)
    return set(scene.objects) - before


def prop_lineup(z):
    ink = props.surface("paper",props.INK)
    displays = [
        ("TEXTBOOK",-2.35,-1.64,.68,lambda loc: props.textbook(loc,title="FIELD LAB",yaw=-16)),
        ("OPEN NOTEBOOK",-.77,-1.64,.67,lambda loc: props.notebook(loc,yaw=173)),
        ("PENCIL CASE",.82,-1.64,.36,lambda loc: props.pencil_case(loc,yaw=155)),
        ("WATER BOTTLE",2.30,-1.64,.61,props.bottle),
        ("BACKPACK",-2.35,.20,.50,lambda loc: props.backpack(loc,yaw=-15)),
        ("PENCIL + PEN",-.8,.19,.41,lambda loc: (
            props.writing_tool((loc[0]-.15,loc[1],loc[2]),38),
            props.writing_tool((loc[0]+.13,loc[1],loc[2]),39,True))),
        ("FELT ERASER + CHALK",.73,.19,.41,lambda loc: (
            props.eraser((loc[0]-.15,loc[1],loc[2])),
            lay_chalk((loc[0]+.06,loc[1]-.14,loc[2]+.058)))),
        ("GLOBE",2.28,.18,.50,props.globe),
    ]
    for title,x,y,label_offset,build in displays:
        build((x,y,z))
        diagram_text(title,x,y+label_offset,z+.004,.113,ink).rotation_euler.z = math.pi


def lay_chalk(loc):
    chalk = proplib.build("chalk")
    chalk.location = loc
    chalk.rotation_euler.y = math.pi/2
    return chalk


if __name__ == "__main__":
    main()
