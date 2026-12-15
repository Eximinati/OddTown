"""Build and render Phase 1A wardrobe evidence, or compose saved study frames."""
import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders/phase_1a/wardrobe"
CAST = ("kai","nora","vance")
PARTS = ("Torso","Left Arm","Right Arm","Left Leg","Right Leg")
VIEWS = {"front":(0,9),"three_quarter":(31,12),"side":(90,9),"back":(180,11)}
DETAILS = {
    "collar": ((0,.12,3.92),1.46,24,15),
    "cuff": ((1.50,.07,2.43),1.15,33,14),
    "pocket": ((.50,.26,2.51),1.19,26,14),
    "shoe": ((.49,.23,.24),1.26,35,25),
}
ACC = {
    "backpack": ("kai", (154,15), (24,11)),
    "satchel": ("nora", (-35,10), (24,11)),
    "glasses": ("vance", (12,8), (72,8)),
    "headphones-neck": ("vance", (-22,21), (142,23)),
}


def compose(directory, stage):
    from PIL import Image, ImageDraw, ImageFont

    def sheet(output, title, rows, cell):
        w,h = cell
        head, label, gap = 45, 24, 8
        cols = max(map(len,rows))
        board = Image.new("RGB",(gap+cols*(w+gap),head+len(rows)*(h+label+gap)), "#222527")
        draw = ImageDraw.Draw(board)
        draw.text((gap+3,12),title,fill="#F2EFE8",font=ImageFont.load_default(size=20))
        for r,row in enumerate(rows):
            for c,(file,caption) in enumerate(row):
                with Image.open(directory / f"{file}.png") as src:
                    im = src.convert("RGB")
                im.thumbnail(cell,Image.Resampling.LANCZOS)
                x,y = gap+c*(w+gap),head+r*(h+label+gap)
                board.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
                draw.text((x+2,y+h+4),caption,fill="#D9D4CA",font=ImageFont.load_default(size=14))
        board.save(directory / f"{output}.png")

    if stage == "final":
        sheet("before_after","KAI  /  matched wardrobe comparison",
              [[("kai_before","Legacy atlas"),("kai_three_quarter","Phase 1A")]],(510,660))
        sheet("phone_check","WARDROBE  /  phone-scale lineup",
              [[(f"{who}_three_quarter",who.title()) for who in CAST]],(148,180))
        sheet("turnarounds","WARDROBE  /  turnarounds",
              [[(f"{who}_{view}",f"{who.title()}  /  {view.replace('_',' ')}")
                for view in VIEWS] for who in CAST],(302,338))
        sheet("details","WARDROBE  /  construction details",
              [[(f"{who}_{view}",f"{who.title()}  /  {view}")
                for view in DETAILS] for who in CAST],(302,276))
        sheet("poses","WARDROBE  /  rigid joint checks",
              [[(f"{who}_{view}",f"{who.title()}  /  {view.replace('_',' ')}")
                for who in CAST] for view in ("arms_raised","stride")],(310,338))
    else:
        sheet("review","WARDROBE  /  construction review",
          [[(f"{who}_{view}",f"{who.title()}  /  {view.replace('_',' ')}")
            for view in ("three_quarter","back","pocket","shoe")] for who in CAST],(302,318))
    if stage in ("round3","final"):
        sheet("accessories_review","ACCESSORIES  /  placement and finish",
              [[(f"{a}_{angle}",f"{a.replace('-',' ').title()}  /  {angle}")
                for a in ACC] for angle in ("main","alternate")],(302,300))


def blender(directory, stage, engine):
    import bpy
    from mathutils import Vector
    sys.dont_write_bytecode = True
    sys.path.insert(0,str(ROOT / "blender"))
    import style02_import as legacy
    import style02_wardrobe as wardrobe
    from style02_materials import TOKENS,token_mat

    scene = bpy.context.scene
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    counts = {}
    rigs = {}

    def triangle_count(ob):
        evaluated = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        evaluated.data.calc_loop_triangles()
        return len(evaluated.data.loop_triangles)

    def verify_part(part, objects):
        assert objects and all(ob.type == "MESH" and ob.parent is None for ob in objects)
        assert all(not ob.location.length and not any(ob.rotation_euler)
                   and tuple(ob.scale)==(1,1,1) for ob in objects)
        for ob in objects:
            mesh = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            for vert in mesh.vertices:
                x,y,z = vert.co
                valid = abs(y) <= (.6201 if part=="Torso" else .6101)
                if part == "Torso":
                    below = z < -.9999
                    valid &= abs(x) <= 1.0001 and -1.2001 <= z <= 1.1201
                    if below and any(key in ob.name for key in ("longline","knit binding")):
                        valid &= abs(y) >= .465
                else:
                    side = 1 if part.startswith("Right") else -1
                    valid &= -.4901 <= side*x <= .6101 and -1.0001 <= z <= 1.0001
                assert valid, (part,ob.name,tuple(vert.co))
        if part.endswith("Leg"):
            assert min(v.co.z for ob in objects for v in ob.data.vertices) == -1

    def empty(col, name, parent=None, location=(0,0,0)):
        obj = bpy.data.objects.new(name,None)
        col.objects.link(obj)
        obj.parent, obj.location = parent, location
        return obj

    def actor(who):
        rec = json.loads((ROOT / f"assets/style02/cast/{who}.json").read_text(encoding="utf-8"))
        collection = bpy.data.collections.new(who)
        scene.collection.children.link(collection)
        root = empty(collection,who)
        objects = wardrobe.build(rec["outfit"]["asset_id"],rec["skin"]["color"],collection,who)
        assert tuple(objects) == PARTS
        joints, primary = {}, {}
        for part, members in objects.items():
            verify_part(part,members)
            for ob in members:
                assert ob.name in collection.objects
            primary[part] = ob = members[0]
            if part == "Torso":
                p, at, offset = root, (0,0,3), (0,0,0)
            else:
                s = 1 if part.startswith("Right") else -1
                p = primary["Torso"]
                at, offset = ((s,0,.5),(s*.5,0,-.5)) if part.endswith("Arm") else ((s*.5,0,-1),(0,0,-1))
            joints[part] = empty(collection,part,p,at)
            ob.parent, ob.location = joints[part],offset
            for extra in members[1:]:
                extra.parent = ob
        counts[who] = {part:sum(map(triangle_count,members)) for part,members in objects.items()}
        face = ROOT / "assets/style02/faces_v11/F1/neutral.png"
        head_mat = legacy._head_material(who+" placeholder face",rec["skin"]["color"],str(face))
        head = legacy._make_capsule_head(who+" head",collection,head_mat,head_variant="H1")
        head.parent,head.location = primary["Torso"],(0,0,1.58)
        primary["Head"] = head
        return collection,root,joints,primary

    for who in CAST:
        rigs[who] = actor(who)
    accessory_objects = {}
    for key,(who,_,_) in ACC.items():
        col,_,_,primary = rigs[who]
        asset_id = "acc-s02-"+key
        part,members = wardrobe.build_accessory(asset_id,col,key)
        assert part == wardrobe.ACCESSORIES[asset_id]["part"] and members
        assert all(ob.type=="MESH" and ob.parent is None and ob.name in col.objects
                   and not ob.location.length and not any(ob.rotation_euler)
                   and tuple(ob.scale)==(1,1,1) for ob in members)
        counts[asset_id] = sum(map(triangle_count,members))
        for ob in members:
            ob.parent = primary[part]
            ob.hide_render = True
        accessory_objects[key] = members
    for build,args in ((wardrobe.build,("typo","#DDAA99",rigs["kai"][0],"check")),
                       (wardrobe.build_accessory,("typo",rigs["kai"][0],"check"))):
        try:
            build(*args)
        except ValueError:
            pass
        else:
            raise AssertionError("Unknown ID was accepted")
    print("Wardrobe contract passed",json.dumps(counts),flush=True)
    if stage == "test":
        return

    scene.render.engine = engine
    if engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = 12
        scene.cycles.use_denoising = True
        scene.render.compositor_device = "CPU"
    else:
        scene.eevee.taa_render_samples = 24
    view = TOKENS["studio"]["view"]
    scene.view_settings.view_transform = view["transform"]
    scene.view_settings.look = view["look"]
    scene.view_settings.exposure = view["exposure"]
    scene.view_settings.gamma = view["gamma"]
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (.26,.25,.24,1)
    bg.inputs["Strength"].default_value = .35
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.resolution_percentage = 100
    directory.mkdir(parents=True,exist_ok=True)

    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.006))
    floor = bpy.context.object
    floor.name = "Neutral cyclorama"
    floor.data.materials.append(token_mat("Neutral backdrop","concrete","#9E9B94"))
    camera = bpy.data.objects.new("Study camera",bpy.data.cameras.new("Study camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera

    def area(name,location,power,size):
        data = bpy.data.lights.new(name,"AREA")
        data.energy,data.shape,data.size = power,"DISK",size
        obj = bpy.data.objects.new(name,data)
        scene.collection.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (Vector((0,0,2.4))-obj.location).to_track_quat("-Z","Y").to_euler()

    area("Soft key",(-3.5,6,9),1860,6)
    area("Soft fill",(4,-4.7,6.3),1050,6.5)

    baseline = legacy.import_style02_character("legacy hoodie",{
        "face":"neutral","face_family":"F1","faces_subdir":"faces_v11",
        "head_variant":"H1","accessory":None,
        "atlas_path":str(ROOT / "assets/style02/outfits/kai_hoodie.png")})
    keep = set(baseline["parts"].values())
    for ob in baseline["collection"].objects:
        if ob.type=="MESH" and ob not in keep:
            ob.hide_render = True
    baseline["parts"]["Head"].data.materials[0] = rigs["kai"][3]["Head"].data.materials[0]
    baseline["collection"].hide_render = True

    def show(*actors):
        for who,(col,_,_,_) in rigs.items():
            col.hide_render = who not in actors
        baseline["collection"].hide_render = "legacy" not in actors

    def render(name, center, scale, yaw, elevation, size):
        yaw,pitch = math.radians(yaw),math.radians(elevation)
        camera.location = Vector(center)+16*Vector((math.sin(yaw)*math.cos(pitch),
                    math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
        camera.rotation_euler = (Vector(center)-camera.location).to_track_quat("-Z","Y").to_euler()
        camera.data.type,camera.data.ortho_scale = "ORTHO",scale
        scene.render.resolution_x,scene.render.resolution_y = size
        scene.render.filepath = str(directory / (name+".png"))
        bpy.ops.render.render(write_still=True)

    if stage != "final":
        for who in CAST:
            show(who)
            for v in ("three_quarter","back"):
                render(f"{who}_{v}",(0,0,2.64),6.08,*VIEWS[v],(480,560))
            for detail in ("pocket","shoe"):
                render(f"{who}_{detail}",*DETAILS[detail],(430,390))
        if stage != "round3":
            return
    if stage == "final":
        for who,(_,root,joints,_) in rigs.items():
            show(who)
            for label,angles in VIEWS.items():
                render(f"{who}_{label}",(0,0,2.64),6.08,*angles,(660,790))
            for label,framing in DETAILS.items():
                render(f"{who}_{label}",*framing,(640,550))
            joints["Left Arm"].rotation_euler.x = math.radians(128)
            joints["Right Arm"].rotation_euler.x = math.radians(121)
            render(f"{who}_arms_raised",(0,.14,2.77),6.47,33,13,(660,740))
            joints["Left Arm"].rotation_euler = (-.32,0,0)
            joints["Right Arm"].rotation_euler = (.30,0,0)
            joints["Left Leg"].rotation_euler.x = .36
            joints["Right Leg"].rotation_euler.x = -.32
            root.location.z = .08
            render(f"{who}_stride",(0,0,2.67),6.28,46,8,(660,740))
            root.location.z = 0
            for joint in joints.values():
                joint.rotation_euler = (0,0,0)
    for key,(who,main,alternate) in ACC.items():
        show(who)
        for ob in accessory_objects[key]:
            ob.hide_render = False
        target,scale = {"backpack":((0,-.22,3.3),3.65),"satchel":((-.17,.15,2.9),3.62),
                        "glasses":((0,0,4.62),1.94),"headphones-neck":((0,0,3.94),2.20)}[key]
        size = (630,595) if stage == "final" else (448,424)
        render(f"{key}_main",target,scale,*main,size)
        render(f"{key}_alternate",target,scale,*alternate,size)
        for ob in accessory_objects[key]:
            ob.hide_render = True
    if stage != "final":
        return
    show("legacy")
    render("kai_before",(0,0,2.64),6.08,*VIEWS["three_quarter"],(660,790))
    show(*CAST)
    for x,who in zip((4.58,0,-4.58),CAST):
        rigs[who][1].location.x = x
    framing = ((0,0,2.66),14.1,0,8,(1280,620))
    render("lineup_colour",*framing)
    floor.hide_render = True
    bg.inputs["Color"].default_value = (.77,.76,.73,1)
    bg.inputs["Strength"].default_value = 1
    black = bpy.data.materials.new("Flat black")
    nodes = black.node_tree.nodes
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (0,0,0,1)
    black.node_tree.links.new(emission.outputs[0],nodes["Material Output"].inputs["Surface"])
    bpy.context.view_layer.material_override = black
    render("lineup_silhouette",*framing)


def main():
    args = (sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("test","round1","round2","round3","final"))
    parser.add_argument("--engine",choices=("BLENDER_EEVEE","CYCLES"),default="BLENDER_EEVEE")
    parser.add_argument("--compose",action="store_true")
    opts = parser.parse_args(args)
    directory = OUT if opts.stage in ("test","final") else OUT / opts.stage
    if opts.compose:
        compose(directory,opts.stage)
    else:
        blender(directory,opts.stage,opts.engine)


if __name__ == "__main__":
    main()
