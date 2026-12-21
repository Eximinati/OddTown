"""Phase 3B previews A and B: physical interactions on the R6-10joint leads (Elio and Iris), staged in the Phase 3B
sets so the faces read (checked by tools/p3b_framing.py before anything is rendered).

    SCENE=hug      Petal Square at sunset, date outfits: Iris faces the camera over Elio's shoulder
    SCENE=hands    Rowan Lane at sunset, casual outfits: walking hand in hand towards the camera
    SCENE=catch    Lanternfall at sunset, fantasy outfits: Iris steps back looking up at a lantern, her heel catches,
                   she falls backwards and Elio catches her and helps her up; their eyes meet
    SCENE=shoulder head on shoulder (plain stage, diagnostic)
Diagnostic only (the leads are not approved yet).
"""
import os
import sys

B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import alive  # noqa: E402
import anim  # noqa: E402
import emote  # noqa: E402
import gaze  # noqa: E402
import interact as I  # noqa: E402

WHICH = os.environ.get("SCENE", "hug")


# faces that must read in each shot (tools/p3b_framing.py fails the scene otherwise): {scene: {(t0, t1): [names]}}
FACES = {"hug": {(0.0, 4.6): ["iris"]}, "catch": {(0.0, 6.4): ["iris"]}, "hands": {(0.0, 5.0): ["elio", "iris"]}}


def build():
    if WHICH == "catch":
        S = anim.Scene("p3b_catch", duration=6.4, set_name="lanternfall")
        S.look = "dusk_clear"
        faller = S.actor("iris", avatar="s02:iris", x=0.4, y=2.6, yaw=0)        # faces the camera, back to Elio
        catcher = S.actor("elio", avatar="s02:elio", x=0.4, y=-2.6, yaw=0)
        faller.outfit = catcher.outfit = "fantasy"
        alive.attach(catcher, 0.0, 6.4, amount=0.6)
        gaze.look(faller, 0.0, "up")                                           # watching a lantern above her
        faller.move(0.0, 0.3, {"head.nod": -22.0}, ease="smooth")
        faller.move(0.2, 0.9, {"root.y": 1.6}, ease="smooth")                   # two slow steps back
        faller.move(0.2, 0.9, {"lleg.swing": -10.0, "rleg.swing": 8.0}, ease="smooth")
        faller.move(0.95, 0.15, {"lleg.swing": 0.0, "rleg.swing": 0.0}, ease="smooth")
        end = I.catch_fall(S, catcher, faller, 1.15, hold=0.9, lean=42.0)
        gaze.eye_contact(S, faller, catcher, 2.3, 6.4)                          # held: she looks up into his eyes
        gaze.eye_contact(S, catcher, faller, 1.2, 6.4)
        emote.perform(faller, end - 0.3, "shy", dur=6.4 - end + 0.3, intensity=0.9, release=False)
        S.cam = anim.Camera(tx=0.4, ty=0.2, tz=3.0, dist=17.0, az=45, el=10, fov=32)    # both faces read
        S.cam.layer(anim.drift(0.0, 6.4, dist=-0.45))
        return S
    if WHICH == "hands":
        S = anim.Scene("p3b_hands", duration=5.0, set_name="rowan_lane")
        S.look = "dusk_clear"
        a = S.actor("elio", avatar="s02:elio", x=-1.3, y=-6.0, yaw=0)
        b = S.actor("iris", avatar="s02:iris", x=1.3, y=-6.0, yaw=0)
        a.outfit = b.outfit = "casual"
        I.walk_hand_in_hand(S, a, b, 0.3, 0.0, 5.0, speed=3.2)
        emote.perform(b, 2.4, "happy", dur=2.6, intensity=0.8, release=False)
        gaze.look(a, 2.0, "left", 1.2)                                          # he glances at her as they walk
        S.cam = anim.Camera(tx=0.0, ty=4.0, tz=3.0, dist=17.0, az=8, el=6, fov=34)
        S.cam.follow(a, weight=0.5)
        S.cam.follow(b, weight=0.5)
        S.cam.ch["ty"].default = 0.0
        S.cam.ch["tx"].default = 0.0
        return S
    if WHICH == "shoulder":
        S = anim.Scene("p3b_shoulder", duration=4.0, set_name="baseplate")
        a = S.actor("elio", avatar="s02:elio", x=-1.2, y=0.0, yaw=0)
        b = S.actor("iris", avatar="s02:iris", x=1.2, y=0.0, yaw=0)
        I.head_on_shoulder(S, a, b, 0.5, 3.5)
        S.cam = anim.Camera(tx=0.0, ty=0.0, tz=3.4, dist=13.0, az=10, el=5, fov=32)
        return S
    S = anim.Scene("p3b_hug", duration=4.6, set_name="petal_square")
    S.look = "dusk_clear"
    a = S.actor("elio", avatar="s02:elio", x=0.2, y=3.6, yaw=180)              # his back to the camera
    b = S.actor("iris", avatar="s02:iris", x=0.2, y=0.0, yaw=0)                # she faces the camera
    a.outfit = b.outfit = "date"
    alive.attach(a, 0.0, 0.5, amount=0.6)
    alive.attach(b, 0.0, 0.5, amount=0.6)
    I.hug(S, a, b, 0.4, hold=2.2)
    S.cam = anim.Camera(tx=-0.2, ty=1.8, tz=3.9, dist=11.5, az=-48, el=6, fov=30)   # her face clears his shoulder
    S.cam.layer(anim.drift(0.0, 4.6, dist=-0.35))
    return S
