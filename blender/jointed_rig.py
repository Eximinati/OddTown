"""The jointed body for the storybook designs: each design's own proportions, with elbows and knees that bend.

The engine still animates the same channels as for the block characters (torso, head, shoulders, hips), so walks, jumps
and poses all work. On top of them:
  - elbows and knees bend on their own as a limb swings (pose_frame), and
  - a pose can set them: larm.bend / rarm.bend (degrees), larm.fold / rarm.fold (turns the forearm inward, for folded
    arms or a hand at the chin), lleg.bend / rleg.bend.
Every design is scaled so that its head sits at the same height as a block character's, so cameras still aim at faces.

dims (design units before scaling): thigh, shin, torso, neck, head_half, shoulder_x, shoulder_drop (below the top of the
torso), hip_x, upper (upper arm), fore (forearm with hand).
"""
import math

import bpy
from mathutils import Matrix

from cast_rig import _empty

HEAD_Z = 4.58                       # head centre of the block characters, studs


def scale_of(d):
    return HEAD_Z / (d["thigh"] + d["shin"] + d["torso"] + d["neck"] + d["head_half"])


def assemble(record, name, col, dims, torso, head, upper, fore, thigh, shin, torso_scale=(1.0, 1.0, 1.0), head_scale=1.0):
    """upper/fore/thigh/shin: (left, right) objects, origin at their top joint, hanging down -z.
    torso: origin at its centre. head: origin at its centre."""
    d, k = dims, scale_of(dims)
    tree = [torso] + list(torso.children_recursive)
    heads = [head] + list(head.children_recursive)
    for ob in list(col.objects):
        if ob.type == "MESH":
            sx, sy, sz = torso_scale if ob in tree else (head_scale,) * 3 if ob in heads else (1.0, 1.0, 1.0)
            ob.data.transform(Matrix.Diagonal((sx * k, sy * k, sz * k, 1.0)))
            ob.location *= k
    root = _empty(name + "_root", col)
    lift = _empty(name + "_lift", col)
    lift.parent = root
    half = d["torso"] * k / 2
    hip = (d["thigh"] + d["shin"]) * k
    lift.location = (0.0, 0.0, hip + half - 3.0)          # the engine puts the torso joint at z = 3

    def joint(label, parent, at):
        j = _empty("%s_%s_joint" % (name, label), col)
        j.parent, j.location = parent, at
        return j

    tj = joint("Torso", lift, (0.0, 0.0, 3.0))
    torso.parent = tj
    joints, parts = {"Torso": tj}, {"Torso": torso}
    hj = joint("Head", torso, (0.0, 0.0, half))
    head.parent, head.location = hj, (0.0, 0.0, (d["neck"] + d["head_half"]) * k)
    joints["Head"], parts["Head"] = hj, head
    for i, (side, sx) in enumerate((("Left", -1.0), ("Right", 1.0))):
        shoulder = joint(side + "_Arm", torso, (sx * d["shoulder_x"] * k, 0.0, half - d["shoulder_drop"] * k))
        upper[i].parent = shoulder
        elbow = joint(side + "_Elbow", shoulder, (0.0, 0.0, -d["upper"] * k))
        fore[i].parent = elbow
        # an invisible "arm" that held props attach to: the engine's grips expect the fist 0.8 below this point
        grip = _empty("%s_%s_grip" % (name, side), col)
        grip.parent, grip.location = elbow, (0.0, 0.0, -(d["fore"] - 0.16) * k + 0.8)
        joints[side + " Arm"], joints[side + " Elbow"], parts[side + " Arm"] = shoulder, elbow, grip
        hipj = joint(side + "_Leg", torso, (sx * d["hip_x"] * k, 0.0, -half))
        thigh[i].parent = hipj
        knee = joint(side + "_Knee", hipj, (0.0, 0.0, -d["thigh"] * k))
        shin[i].parent = knee
        joints[side + " Leg"], joints[side + " Knee"], parts[side + " Leg"] = hipj, knee, thigh[i]
    for label in ("Left Elbow", "Right Elbow"):
        joints[label].rotation_mode = "XZY"               # bend first, then turn the bend inward
    root.rotation_mode = "XYZ"
    return dict(root=root, joints=joints, parts=parts, collection=col, height=1.0, type="R6", root_part="Torso",
                jointed=dict(lift=lift, base=lift.location.z, half=half, thigh=d["thigh"] * k, shin=d["shin"] * k),
                data={"name": name, "style": record["style"], "cast_id": record["id"], "record": record})


def auto_elbow(swing):
    """Degrees an elbow bends by itself for a shoulder swing (degrees)."""
    return 8.0 + 0.22 * max(0.0, min(swing, 120.0)) if swing < 140.0 else 10.0


def auto_knee(swing):
    """A leg swung forward folds at the knee (a full sit at 90); swung back, the heel lifts."""
    if swing >= 0:
        s = min(swing, 90.0)
        return s * min(1.0, 0.4 + s / 150.0)
    return min(-swing, 60.0) * 0.7


CLEAR = 34.0      # degrees a shoulder comes forward for a fully folded forearm
FOOT = 0.45       # how far a boot or shoe reaches below the ankle line when the leg lies forward


def pose_frame(rig, joints, root_z=0.0):
    """joints: the engine's {part: (x, y, z) radians}, already applied to the shoulder/hip joints. Returns the joints
    this changed, for keyframing: elbows, knees, a folded arm's shoulder and the height correction that keeps the feet on the floor."""
    j = rig["jointed"]
    deg = math.degrees
    changed = []
    drop, sits = [], []
    for side, sx in (("Left", -1.0), ("Right", 1.0)):
        arm = joints.get(side + " Arm", (0.0, 0.0, 0.0))
        extra = joints.get(side + " Elbow", (0.0, 0.0, 0.0))
        elbow = rig["joints"][side + " Elbow"]
        # an arm folded across the body stays in front of the chest, even when a walk or a landing drops the shoulder
        clear = math.radians(CLEAR) * min(1.0, abs(deg(extra[2])) / 70.0) * min(1.0, max(0.0, deg(extra[0])) / 70.0)
        if arm[0] < clear:
            shoulder = rig["joints"][side + " Arm"]
            shoulder.rotation_euler[0] = clear
            changed.append(shoulder)
        elbow.rotation_euler = (math.radians(auto_elbow(deg(arm[0])) + deg(extra[0])), 0.0, sx * extra[2])
        leg = joints.get(side + " Leg", (0.0, 0.0, 0.0))
        bend = auto_knee(deg(leg[0])) + deg(joints.get(side + " Knee", (0.0,))[0])
        seated = min(1.0, max(0.0, (deg(leg[0]) - 45.0) / 35.0))
        if seated > 0.0:                      # sitting low (on the floor): open the knee until the foot clears the ground
            clear = ((2.0 + root_z - FOOT) / max(0.2, math.cos(leg[1])) - j["thigh"] * math.cos(leg[0])) / j["shin"]
            if clear < 1.0:
                bend = min(bend, max(0.0, deg(leg[0] - math.acos(max(-1.0, clear)))))
        knee = rig["joints"][side + " Knee"]
        knee.rotation_euler = (math.radians(-bend), 0.0, 0.0)
        drop.append(math.cos(leg[1]) * (j["thigh"] * math.cos(leg[0]) + j["shin"] * math.cos(leg[0] - math.radians(bend))))
        sits.append(seated)
        changed += [elbow, knee]
    hip = j["thigh"] + j["shin"]
    lead = max(abs(joints.get(s + " Leg", (0.0, 0.0, 0.0))[0]) for s in ("Left", "Right"))
    # the engine grounds the body as if it had block legs 2 long and 1 deep (anim.lowest_point); undo that part
    block = 2.0 - (2.0 * math.cos(lead) + 0.5 * math.sin(lead)) if lead < math.radians(50) else 0.0
    standing = j["base"] - (hip - max(drop)) + block
    sitting = j["half"] - 1.0                             # hips at the height a block character sits at
    sit = min(sits)
    j["lift"].location.z = standing * (1.0 - sit) + sitting * sit
    return changed
