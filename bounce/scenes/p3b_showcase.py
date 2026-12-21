"""Phase 3B design showcase for the owner's review of iteration 2 (Elio and Iris). Diagnostic only: the leads are
NOT approved, so these never go through the commercial path.

    SCENE=portrait CHAR=elio|iris OUTFIT=casual|date|fantasy     each lead alone: full body, then a medium close-up
    SCENE=duo                                                     side by side in Petal Square at sunset: a glance,
                                                                  then they turn to each other and hold hands
    SCENE=dialogue                                                a 9 s exchange: facial transitions, breathing,
                                                                  gestures and eye contact across four shots
    SCENE=env SET=rowan_lane|rowan_home|petal_square|lanternfall LOOK=day|dusk_clear|moonlit|room
                                                                  an establishing still of each environment
Rendered on Colab by tools/colab/oddtown_phase3b_colab.ipynb (tools/p3b_preview.py does the bake and the drawing).
"""
import os
import sys

B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import alive  # noqa: E402
import contact as C  # noqa: E402
import anim  # noqa: E402
import emote  # noqa: E402
import gaze  # noqa: E402
import interact as I  # noqa: E402

WHICH = os.environ.get("SCENE", "portrait")
WHERE = {"casual": ("rowan_lane", "dusk_clear"), "date": ("petal_square", "moonlit"),
         "fantasy": ("lanternfall", "dusk_clear")}


def portrait():
    cid, outfit = os.environ.get("CHAR", "elio"), os.environ.get("OUTFIT", "date")
    set_name, look = WHERE[outfit]
    S = anim.Scene("p3b_portrait_%s_%s" % (cid, outfit), duration=4.2, set_name=set_name)
    S.look = look
    a = S.actor(cid, avatar="s02:" + cid, x=0.0, y=2.0, yaw=-8)
    a.outfit = outfit
    alive.attach(a, 0.0, 4.2, amount=0.8)
    # a relaxed stance, not the block body's straight-down arms: weight on one leg, a hand resting on the hip
    a.move(0.0, 0.01, {"rarm.raise": 28.0, "rarm.swing": 6.0, "torso.roll": 2.0, "head.tilt": -3.0})
    a.contacts.append(C.Contact("Right Arm", C.body_point(a, "Torso", (1.02, 0.05, -0.72)), 0.0, 4.2, 0.01, 0.01,
                                avoid=[C.torso_box(a, 0.02)], reg=0.03, name="hand on hip"))
    emote.perform(a, 0.5, "happy", dur=1.6, intensity=0.7)
    emote.perform(a, 2.3, "affection", dur=1.9, intensity=0.8, release=False)
    S.cam = anim.Camera(tx=0.0, ty=2.0, tz=2.7, dist=17.0, az=16, el=5, fov=30)
    S.cam.layer(anim.drift(0.0, 2.1, dist=-0.6, az=-1.5))
    c = S.cut(2.1, tx=0.0, ty=2.0, tz=4.3, dist=9.5, az=10, el=2, fov=24)
    c.layer(anim.drift(2.1, 4.2, dist=-0.5))
    return S


def duo():
    S = anim.Scene("p3b_duo", duration=5.4, set_name="petal_square")
    S.look = "dusk_clear"
    e = S.actor("elio", avatar="s02:elio", x=-1.5, y=2.0, yaw=0)
    i = S.actor("iris", avatar="s02:iris", x=1.5, y=2.0, yaw=0)
    e.outfit = i.outfit = "date"
    alive.attach(e, 0.0, 5.4, amount=0.7)
    alive.attach(i, 0.0, 5.4, amount=0.7)
    gaze.look(e, 0.6, "left", 0.5)                   # he glances at her first, she catches him looking
    gaze.look(i, 1.0, "right", 0.4)
    emote.perform(i, 1.0, "shy", dur=1.2, intensity=0.8)
    e.move(1.8, 0.6, {"root.yaw": 35.0}, ease="smooth")
    i.move(1.9, 0.6, {"root.yaw": -35.0}, ease="smooth")
    emote.perform(e, 1.9, "affection", dur=3.5, intensity=0.8, toward=i, release=False)
    emote.perform(i, 2.3, "affection", dur=3.1, intensity=0.9, toward=e, release=False)
    I.hold_hands(S, e, i, 2.6, 5.4)
    gaze.eye_contact(S, e, i, 2.2, 5.4)
    gaze.eye_contact(S, i, e, 2.4, 5.4)
    S.cam = anim.Camera(tx=0.0, ty=2.0, tz=3.6, dist=14.0, az=-10, el=4, fov=30)
    S.cam.layer(anim.drift(0.0, 5.4, dist=-0.5, az=3.0))
    return S


def dialogue():
    """Four shots, each built so the speaking face reads (tools/p3b_framing.py, FACES below): both stand turned
    three-quarters to the camera, and the singles are taken from in front of the speaker, beside the listener."""
    S = anim.Scene("p3b_dialogue", duration=9.0, set_name="petal_square")
    S.look = "dusk_clear"
    e = S.actor("elio", avatar="s02:elio", x=-1.6, y=2.0, yaw=-55)        # yaw -90 would face Iris square on
    i = S.actor("iris", avatar="s02:iris", x=1.6, y=2.0, yaw=55)
    e.outfit = i.outfit = "date"
    alive.attach(e, 0.0, 9.0, amount=0.9, listen_to=i)
    alive.attach(i, 0.0, 9.0, amount=0.9, listen_to=e)
    # shot 1, two-shot: she starts, nervous; he listens
    emote.perform(i, 0.2, "nervous", dur=2.3, intensity=0.8)                    # lets go of the nerves at 2.5
    i.speech.append((0.4, 2.2))
    i.move(0.8, 0.4, {"rarm.swing": 35.0, "rarm.bend": 40.0}, ease="smooth")        # a small open-hand gesture
    i.move(1.8, 0.5, {"rarm.swing": 0.0, "rarm.bend": 0.0}, ease="smooth")
    # shot 2, single on him: surprise, then warmth as he answers
    emote.sequence(e, 2.5, [("surprise", 0.7), ("affection", 2.0)], intensity=0.8, toward=i)   # surprise lets go
    e.speech.append((3.4, 4.8))
    e.move(3.5, 0.4, {"larm.swing": 30.0, "larm.bend": 45.0}, ease="smooth")         # hand opens toward her
    e.move(4.5, 0.5, {"larm.swing": 0.0, "larm.bend": 0.0}, ease="smooth")
    # shot 3, single on her: embarrassed, then a real smile
    emote.sequence(i, 5.0, [("shy", 1.2), ("happy", 1.2)], intensity=0.9, toward=e)
    i.speech.append((5.9, 6.9))
    # shot 4, two-shot: they step closer, still turned to the camera, and smile at each other
    for who in (e, i):                                                          # arms soft at the sides
        who.move(6.9, 0.4, {"arms.swing": 0.0, "arms.raise": 0.0, "arms.twist": 0.0, "larm.bend": 0.0,
                            "rarm.bend": 0.0}, ease="smooth")
    e.move(7.2, 0.7, {"root.x": -1.0, "root.yaw": -45.0}, ease="smooth")         # open to the camera
    i.move(7.25, 0.7, {"root.x": 1.0, "root.yaw": 45.0}, ease="smooth")

    @e.layer
    def _chin_up(actor, tt):                                                    # his chin stays above the scarf
        w = C.smoothstep((tt - 7.2) / 0.5)
        return {"head.nod": -6.0 * w} if w > 0 else {}
    emote.perform(e, 7.3, "affection", dur=1.7, intensity=1.0, release=False)
    emote.perform(i, 7.3, "affection", dur=1.7, intensity=1.0, release=False)
    S.cam = anim.Camera(tx=0.0, ty=2.0, tz=3.8, dist=14.0, az=0, el=5, fov=30)
    S.cam.layer(anim.drift(0.0, 2.5, dist=-0.4))
    S.cut(2.5, tx=-1.6, ty=2.0, tz=4.4, dist=8.5, az=-30, el=3, fov=26)
    S.cut(5.0, tx=1.6, ty=2.0, tz=4.3, dist=8.5, az=30, el=3, fov=26)
    c = S.cut(7.2, tx=0.0, ty=2.0, tz=3.8, dist=12.5, az=0, el=5, fov=30)
    c.layer(anim.drift(7.2, 9.0, dist=-0.6))
    gaze.eye_contact(S, e, i, 0.0, 9.0)
    gaze.eye_contact(S, i, e, 0.0, 9.0)
    return S


def env():
    set_name, look = os.environ.get("SET", "petal_square"), os.environ.get("LOOK", "dusk_clear")
    S = anim.Scene("p3b_env_%s_%s" % (set_name, look), duration=1.0, set_name=set_name)
    S.look = look
    for cid, x, yaw in (("elio", -1.4, 20), ("iris", 1.4, -20)):        # the leads for scale
        a = S.actor(cid, avatar="s02:" + cid, x=x, y=3.0, yaw=yaw)
        a.outfit = "fantasy" if set_name == "lanternfall" else ("casual" if set_name.startswith("rowan") else "date")
        alive.attach(a, 0.0, 1.0, amount=0.5)
    S.cam = anim.Camera(tx=0.0, ty=-2.0, tz=4.5, dist=26.0, az=0, el=9, fov=40)
    return S


# faces that must read (tools/p3b_framing.py): {scene: {(t0, t1): [names]}}
FACES = {"dialogue": {(0.0, 2.5): ["iris", "elio"], (2.5, 5.0): ["elio"], (5.0, 7.2): ["iris"],
                      (7.2, 9.0): ["iris", "elio"]},
         "duo": {(0.0, 5.4): ["iris", "elio"]}, "portrait": {(0.0, 4.2): [os.environ.get("CHAR", "elio")]}}


def build():
    return {"portrait": portrait, "duo": duo, "dialogue": dialogue, "env": env}[WHICH]()
