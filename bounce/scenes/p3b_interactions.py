"""Phase 3B diagnostic: physical interactions on the R6-10joint leads (Elio and Iris), plain stage, side camera.

    SCENE=hug|catch|hands|shoulder python bounce/run.py bounce/scenes/p3b_interactions.py --fps 24 --res 360x640
Diagnostic only (the leads are not approved yet).
"""
import os
import sys

B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim  # noqa: E402
import interact as I  # noqa: E402

WHICH = os.environ.get("SCENE", "hug")


def build():
    if WHICH == "catch":
        S = anim.Scene("p3b_catch", duration=5.6, set_name="baseplate")
        faller = S.actor("iris", avatar="s02:iris", x=0.0, y=1.4, yaw=0)      # faces +y, back towards the catcher
        catcher = S.actor("elio", avatar="s02:elio", x=0.0, y=-2.4, yaw=0)
        I.catch_fall(S, catcher, faller, 0.6)
        S.cam = anim.Camera(tx=0.0, ty=0.0, tz=2.6, dist=15.0, az=90, el=6, fov=32)
        return S
    if WHICH == "hands":
        S = anim.Scene("p3b_hands", duration=5.0, set_name="baseplate")
        a = S.actor("elio", avatar="s02:elio", x=-1.3, y=0.0, yaw=0)
        b = S.actor("iris", avatar="s02:iris", x=1.3, y=0.0, yaw=0)
        I.walk_hand_in_hand(S, a, b, 0.3, 0.0, 9.0, speed=3.2)
        S.cam = anim.Camera(tx=0.0, ty=4.0, tz=2.8, dist=17.0, az=20, el=8, fov=36)
        S.cam.follow(a, weight=0.5)
        S.cam.follow(b, weight=0.5)
        S.cam.ch["ty"].default = 0.0
        S.cam.ch["tx"].default = 0.0
        return S
    S = anim.Scene("p3b_hug", duration=4.4, set_name="baseplate")
    a = S.actor("elio", avatar="s02:elio", x=0.0, y=-1.8, yaw=0)
    b = S.actor("iris", avatar="s02:iris", x=0.0, y=1.8, yaw=180)
    I.hug(S, a, b, 0.4, hold=2.0)
    S.cam = anim.Camera(tx=0.0, ty=0.0, tz=3.0, dist=15.0, az=70, el=7, fov=32)
    return S
