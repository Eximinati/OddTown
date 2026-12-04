# diagnostic wrapper: runs the unmodified renderer, optionally tweaks the board material right before the draw
import os, sys, runpy, bpy
REPO = os.environ["REPO"]
@bpy.app.handlers.persistent
def tweak(*a):
    for m in bpy.data.materials:
        if "chalkboard" not in m.name or not m.use_nodes: continue
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        if os.environ.get("PRINT") and not getattr(tweak, "done", False):
            print("BOARDMAT", m.name, {k: (tuple(b.inputs[k].default_value) if hasattr(b.inputs[k].default_value, "__len__") else b.inputs[k].default_value) for k in ("Base Color","Roughness","Specular","Metallic") if k in b.inputs})
            tweak.done = True
        if os.environ.get("SPEC0"):
            for k in ("Specular", "Specular IOR Level"):
                if k in b.inputs: b.inputs[k].default_value = 0.0
            b.inputs["Roughness"].default_value = 1.0
        if os.environ.get("ALBEDO"):
            v = float(os.environ["ALBEDO"]); b.inputs["Base Color"].default_value = (0.02*v, 0.07*v, 0.06*v, 1)
@bpy.app.handlers.persistent
def fill(*a):
    e=float(os.environ.get("BOARD_FILL","0"))
    if e>0 and "BoardFill" not in bpy.data.objects:
        from mathutils import Vector
        ld=bpy.data.lights.new("BoardFill","AREA"); ld.energy=e; ld.shape="RECTANGLE"; ld.size=9.0; ld.size_y=3.0
        ld.color=(1.0,0.97,0.92)
        ld.use_shadow=False
        ob=bpy.data.objects.new("BoardFill",ld); bpy.context.scene.collection.objects.link(ob)
        ob.location=(0,-3.5,9.4); ob.rotation_euler=(Vector((0,-9.8,5.2))-Vector(ob.location)).to_track_quat("-Z","Y").to_euler()
bpy.app.handlers.render_pre.append(tweak)
bpy.app.handlers.render_pre.append(fill)
runpy.run_path(os.path.join(REPO, "bounce/render/blender_render.py"), run_name="__main__")
