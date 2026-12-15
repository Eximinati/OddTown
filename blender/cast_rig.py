"""Put studio-made part meshes onto the six joints bounce/core/anim.py animates (same pivots as style02_cast).

parts: {"Torso"|"Left Arm"|"Right Arm"|"Left Leg"|"Right Leg": object with its origin at the part box centre}
head:  object with its origin at the head centre
"""
import bpy

from style02_cast import _empty, load_record  # noqa: F401  (re-exported for the builders)

PARTS = ("Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg")


def new_collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def assemble(record, name, col, meshes, head):
    root = _empty(name + "_root", col)
    joints, parts = {}, {}
    for part in PARTS:
        ob = meshes[part]
        joint = _empty("%s_%s_joint" % (name, part), col)
        ob.parent = joint
        if part == "Torso":
            joint.parent, joint.location = root, (0.0, 0.0, 3.0)
        else:
            sx = 1.0 if part.startswith("Right") else -1.0
            joint.parent = parts["Torso"]
            if part.endswith("Arm"):
                joint.location, ob.location = (sx * 1.0, 0.0, 0.5), (sx * 0.5, 0.0, -0.5)
            else:
                joint.location, ob.location = (sx * 0.5, 0.0, -1.0), (0.0, 0.0, -1.0)
        joints[part], parts[part] = joint, ob
    head_joint = _empty(name + "_Head_joint", col)
    head_joint.parent = parts["Torso"]
    head_joint.location = (0.0, 0.0, 1.0)
    head.parent = head_joint
    head.location = (0.0, 0.0, 0.58)
    joints["Head"], parts["Head"] = head_joint, head
    root.rotation_mode = "XYZ"
    return dict(root=root, joints=joints, parts=parts, collection=col, height=1.0, type="R6", root_part="Torso",
                data={"name": name, "style": record["style"], "cast_id": record["id"], "record": record})
