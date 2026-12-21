"""Two-person physical interactions for R6-10joint bodies (Phase 3B): the bodies really touch.

Every move places both actors relative to each other, keys the body (approach, lean, weight shift, knees) and adds
contact constraints (bounce/core/contact.py) so hands land on and stay on the partner's body for every frame. The
constraints are solved in Python and baked, so Blender and Three.js draw the same contact.

    hug(S, a, b, t, hold=2.0)                       a's arms over b's shoulders, b's arms around a's waist
    hold_hands(S, a, b, t0, t1)                     standing side by side, inner hands joined
    walk_hand_in_hand(S, a, b, t0, x, y)            hand in hand while walking to (x, y)
    head_on_shoulder(S, a, b, t0, t1)               a rests their head on b's shoulder, b's arm round a's back
    support_walk(S, helper, hurt, t0, x, y)         helper's arm round the hurt one's waist, hurt one's arm over the
                                                    helper's shoulders, a limping walk
    catch_fall(S, catcher, faller, t)               faller faints backwards, catcher steps in and takes the weight
    give(S, giver, taker, t, item)                  an object passes from hand to hand at a shared point
    reach_after(S, a, b, t0, t1)                    a reaches towards b, who walks away (no contact)

Each returns the time it ends. Positions are world studs, yaw degrees (anim conventions: yaw 0 faces +y).
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core"))
import anim  # noqa: E402
import contact as C  # noqa: E402

F = 1 / 24.0


def _need(*actors):
    for a in actors:
        if not a.jointed:
            raise ValueError("%s: physical interactions need an R6-10joint body (elbows and knees)" % a.name)


def _xy(a, t):
    return a.value("root.x", t), a.value("root.y", t)


def _yaw_to(a, b, t):
    ax, ay = _xy(a, t)
    bx, by = _xy(b, t)
    return math.degrees(math.atan2(-(bx - ax), by - ay))


def _ahead(x, y, yaw, d, side=0.0):
    r = math.radians(yaw)
    fx, fy = -math.sin(r), math.cos(r)
    return x + fx * d + fy * side, y + fy * d - fx * side


def face_each_other(a, b, t, dur, gap, offset=0.0):
    """Walk-free settle: a and b turn to face each other and close to `gap` studs between torso centres (both move
    half way). offset shifts them sideways (heads pass beside each other in a hug)."""
    ax, ay = _xy(a, t)
    bx, by = _xy(b, t)
    mx, my = (ax + bx) / 2, (ay + by) / 2
    yaw = math.degrees(math.atan2(-(bx - ax), by - ay))
    for who, sgn, y_ in ((a, -1, yaw), (b, 1, yaw + 180)):
        x, y = _ahead(mx, my, yaw, sgn * gap / 2, side=-sgn * offset / 2)
        who.move(t, dur, {"root.x": x, "root.y": y, "root.yaw": y_}, ease="smooth")
    return t + dur


# ------------------------------------------------------------------ hug

def hug(S, a, b, t, hold=2.0, approach=0.45, release=0.5, face_a="affectionate", face_b="affectionate"):
    """A natural two-person hug. a (usually the taller) wraps over b's shoulders; b holds a round the waist.
    Ends with both stepping back half a stud."""
    _need(a, b)
    sa, sb = C.scale_of(a), C.scale_of(b)
    gap = 0.5 * sa + 0.5 * sb + 0.10                              # torsos touch at the chest
    t1 = face_each_other(a, b, t, approach, gap, offset=0.32)
    lean = dict(a=7.0, b=5.0)
    for who, k, tilt in ((a, "a", -8.0), (b, "b", 9.0)):
        who.move(t + approach * 0.4, approach * 0.8, {"torso.pitch": lean[k], "head.tilt": tilt, "head.turn": -12.0,
                                                      "head.nod": 4.0, "arms.swing": 55.0, "arms.raise": 6.0},
                 ease="smooth")
        who.move(t1 + hold, release, {"torso.pitch": 0.0, "head.tilt": 0.0, "head.turn": 0.0, "head.nod": 0.0,
                                      "arms.swing": 0.0, "arms.raise": 0.0}, ease="smooth")
    # contacts: a's hands on b's upper back corners, b's hands on a's lower back corners
    for side, sx in (("Left Arm", -1.0), ("Right Arm", 1.0)):
        a.contacts.append(C.Contact(side, C.body_point(b, "Torso", (-sx * 1.06, -0.34, 0.55)), t + approach * 0.35,
                                    t1 + hold + release * 0.6, blend_in=approach * 0.7, blend_out=release * 0.6,
                                    avoid=[C.torso_box(b, 0.02)], name="hug " + side))
        b.contacts.append(C.Contact(side, C.body_point(a, "Torso", (-sx * 1.06, -0.30, -0.05)), t + approach * 0.45,
                                    t1 + hold + release * 0.5, blend_in=approach * 0.7, blend_out=release * 0.6,
                                    avoid=[C.torso_box(a, 0.02)], name="hug " + side))
    # the held moment: one slow shared sway, both breathing
    @a.layer
    def _sway_a(actor, tt):
        w = C.smoothstep((tt - t1) / 0.3) * C.smoothstep((t1 + hold - tt) / 0.3)
        return {"torso.roll": 2.2 * w * math.sin(2 * math.pi * (tt - t1) / 2.4)} if w > 0 else {}

    @b.layer
    def _sway_b(actor, tt):
        w = C.smoothstep((tt - t1) / 0.3) * C.smoothstep((t1 + hold - tt) / 0.3)
        return {"torso.roll": -2.2 * w * math.sin(2 * math.pi * (tt - t1) / 2.4)} if w > 0 else {}
    a.face(t + approach * 0.5, face_a)
    b.face(t + approach * 0.5, face_b)
    a.event(t1, "contact", kind="hug", partner=b.name)
    end = t1 + hold
    # step back
    ax, ay = _xy(a, end)
    bx, by = _xy(b, end)
    yaw = math.degrees(math.atan2(-(bx - ax), by - ay))
    for who, sgn in ((a, -1), (b, 1)):
        x, y = _xy(who, end)
        nx, ny = _ahead(x, y, yaw, sgn * 0.45)
        who.move(end + release * 0.3, release, {"root.x": nx, "root.y": ny}, ease="smooth")
    return end + release * 1.3


# ------------------------------------------------------------------ hands

def _join_hands(a, b, t0, t1, la, lb, blend=0.35, lift=0.0):
    """a's limb `la` and b's limb `lb` meet half way between where each hand would be."""
    meet = C.midpoint(C.hand_point(a, la), C.hand_point(b, lb), lift=(0.0, 0.0, lift))
    a.contacts.append(C.Contact(la, meet, t0, t1, blend, blend, name="hands " + la))
    b.contacts.append(C.Contact(lb, meet, t0, t1, blend, blend, name="hands " + lb))


def hold_hands(S, a, b, t0, t1, side_gap=None):
    """Side by side (a on the left of b, both facing the same way), inner hands joined between them."""
    _need(a, b)
    for who, k in ((a, 1), (b, -1)):
        who.move(t0, 0.4, {"rarm.swing" if who is a else "larm.swing": 12.0,
                           "rarm.raise" if who is a else "larm.raise": -6.0}, ease="smooth")
        who.move(t1 - 0.3, 0.4, {"rarm.swing" if who is a else "larm.swing": 0.0,
                                 "rarm.raise" if who is a else "larm.raise": 0.0}, ease="smooth")
    _join_hands(a, b, t0 + 0.1, t1, "Right Arm", "Left Arm", lift=0.15)
    a.event(t0 + 0.4, "contact", kind="hands", partner=b.name)
    return t1


def walk_hand_in_hand(S, a, b, t0, x, y, speed=4.2, lift=0.1):
    """Both walk to (x, y) side by side (a on the left), in step, inner hands joined and swinging together.
    lift: the joined hands' height over the midpoint of the two free hands (negative lowers them)."""
    import basic
    _need(a, b)
    ax, ay = _xy(a, t0)
    bx, by = _xy(b, t0)
    off = math.hypot(bx - ax, by - ay) / 2
    yaw = math.degrees(math.atan2(-(x - (ax + bx) / 2), y - (ay + by) / 2))
    r = math.radians(yaw)
    rx, ry = math.cos(r), math.sin(r)                  # the walkers' right
    ta = basic.walk(a, t0, x - rx * off, y - ry * off, speed=speed)
    tb = basic.walk(b, t0, x + rx * off, y + ry * off, speed=speed)
    end = max(ta, tb)
    _join_hands(a, b, t0, end + 0.6, "Right Arm", "Left Arm", lift=lift)
    return end


def head_on_shoulder(S, a, b, t0, t1):
    """a, on b's left, rests their head on b's shoulder; b's left arm comes round a's back."""
    _need(a, b)
    a.move(t0, 0.7, {"root.yaw": b.value("root.yaw", t0), "head.tilt": 22.0, "head.nod": 6.0, "torso.roll": 7.0,
                     "torso.pitch": 2.0}, ease="smooth")
    a.move(t1, 0.7, {"head.tilt": 0.0, "head.nod": 0.0, "torso.roll": 0.0, "torso.pitch": 0.0}, ease="smooth")
    a.face(t0 + 0.4, "affectionate")
    b.contacts.append(C.Contact("Left Arm", C.body_point(a, "Torso", (-1.06, -0.30, 0.45)), t0 + 0.2, t1 + 0.4,
                                0.6, 0.5, avoid=[C.torso_box(a, 0.02)], name="arm round"))
    b.move(t0 + 0.2, 0.6, {"larm.swing": 20.0, "head.tilt": -7.0}, ease="smooth")
    b.move(t1, 0.6, {"larm.swing": 0.0, "head.tilt": 0.0}, ease="smooth")
    return t1 + 0.7


# ------------------------------------------------------------------ support

def support_walk(S, helper, hurt, t0, x, y, speed=2.4):
    """The helper (on the hurt one's right) holds them round the waist; the hurt one's arm goes over the helper's
    shoulders; they limp together to (x, y)."""
    import basic
    _need(helper, hurt)
    hurt.move(t0, 0.5, {"torso.roll": -6.0, "torso.pitch": 7.0, "head.nod": 10.0, "rleg.bend": 18.0}, ease="smooth")
    helper.move(t0, 0.5, {"torso.roll": 5.0, "torso.pitch": 3.0}, ease="smooth")
    hurt.face(t0, "sad")
    th = basic.walk(helper, t0 + 0.4, *_shift(helper, hurt, t0, x, y), speed=speed)
    tu = basic.walk(hurt, t0 + 0.4, x, y, speed=speed)
    end = max(th, tu)
    helper.contacts.append(C.Contact("Left Arm", C.body_point(hurt, "Torso", (1.06, -0.25, -0.15)), t0, end + 0.5,
                                     0.4, 0.4, avoid=[C.torso_box(hurt, 0.02)], name="waist"))
    hurt.contacts.append(C.Contact("Right Arm", C.body_point(helper, "Torso", (-0.75, -0.30, 1.12)), t0, end + 0.5,
                                   0.4, 0.4, avoid=[C.torso_box(helper, 0.02)], name="over shoulder"))
    hurt.move(end, 0.6, {"torso.roll": 0.0, "torso.pitch": 0.0, "head.nod": 0.0, "rleg.bend": 0.0}, ease="smooth")
    helper.move(end, 0.6, {"torso.roll": 0.0, "torso.pitch": 0.0}, ease="smooth")
    return end + 0.6


def _shift(helper, hurt, t0, x, y):
    hx, hy = _xy(helper, t0)
    ux, uy = _xy(hurt, t0)
    return x + (hx - ux), y + (hy - uy)


# ------------------------------------------------------------------ catch

def catch_fall(S, catcher, faller, t, hold=1.6, lift=True, lean=34.0, stand_off=3.2, knees=22.0):
    """faller (facing away from the catcher, catcher behind them) faints backwards. The catcher steps in, bends the
    knees and takes the weight with both hands under the upper back; the faller's fall slows to a stop exactly on
    the catcher's hands (the hands are held on the faller's back every frame), the catcher dips with the weight and
    recovers, then (lift=True) raises the faller back to standing. knees: how far the faller's knees give (degrees).
    Returns the end time."""
    _need(catcher, faller)
    # the faint: knees go, the body tips back about the feet, accelerating
    faller.pivot_z = -3.0
    faller.face(t, "scared")
    faller.move(t, 0.18, {"lleg.bend": knees, "rleg.bend": knees, "head.nod": -6.0, "arms.raise": 10.0}, ease="smooth")
    t_hit = t + 0.55
    faller.key(t + 0.12, {"root.pivot": 1.0, "torso.pitch": 0.0})
    faller.ch["torso.pitch"].key(t_hit, -lean * 0.88, "in")           # gravity: speeding up until the hands
    faller.ch["torso.pitch"].key(t_hit + 0.22, -lean, "out")          # the catch absorbs the last few degrees
    faller.ch["torso.pitch"].key(t_hit + 0.45, -lean * 0.96, "smooth")
    faller.move(t_hit, 0.3, {"head.nod": -18.0, "arms.swing": -12.0, "arms.raise": 22.0, "lleg.swing": 8.0,
                             "rleg.swing": 4.0}, ease="out")
    faller.face(t_hit + 0.1, "tired")
    # the catcher: sees it, steps in, braces, takes the weight
    catcher.face(t - 0.05, "surprised")
    cx, cy = _xy(catcher, t)
    fx, fy = _xy(faller, t)
    d = math.hypot(fx - cx, fy - cy)
    k = max(0.0, (d - stand_off * C.scale_of(catcher)) / max(d, 1e-6))
    catcher.move(t + 0.05, 0.35, {"root.x": cx + (fx - cx) * k, "root.y": cy + (fy - cy) * k}, ease="pop")
    catcher.move(t + 0.05, 0.30, {"lleg.swing": 26.0, "rleg.swing": -8.0, "lleg.bend": 30.0, "rleg.bend": 34.0,
                                  "torso.pitch": 14.0, "arms.swing": 70.0, "head.nod": 12.0}, ease="pop")
    catcher.move(t_hit + 0.02, 0.16, {"lleg.bend": 50.0, "rleg.bend": 54.0, "torso.pitch": 20.0}, ease="out")  # weight
    catcher.move(t_hit + 0.18, 0.4, {"lleg.bend": 40.0, "rleg.bend": 42.0, "torso.pitch": 16.0}, ease="smooth")
    catcher.face(t_hit + 0.2, "worried")
    for side, sx in (("Left Arm", -1.0), ("Right Arm", 1.0)):
        catcher.contacts.append(C.Contact(side, C.body_point(faller, "Torso", (sx * 0.78, -0.62, 0.45)),
                                          t_hit - 0.18, t_hit + hold + (0.6 if lift else 0.8), 0.18,
                                          0.5, avoid=[C.torso_box(faller, 0.02)], name="catch " + side))
    catcher.event(t_hit, "contact", kind="catch", partner=faller.name)
    end = t_hit + hold
    faller.ch["torso.pitch"].key(end, -lean * 0.95, "smooth")         # held in the catcher's arms
    if lift:                                                           # back on their feet, the catcher still holding
        faller.ch["torso.pitch"].key(end + 1.2, 0.0, "smooth")
        faller.move(end + 0.6, 0.6, {"lleg.bend": 0.0, "rleg.bend": 0.0, "head.nod": 0.0, "arms.swing": 0.0,
                                     "arms.raise": 0.0, "lleg.swing": 0.0, "rleg.swing": 0.0}, ease="smooth")
        faller.face(end + 0.9, "relieved")
        cx, cy = _xy(catcher, end)
        fx, fy = _xy(faller, end)
        d = max(1e-6, math.hypot(fx - cx, fy - cy))
        step = min(1.0, d - 1.6)                                       # follows her up, hands still on her back
        catcher.move(end + 0.1, 1.0, {"root.x": cx + (fx - cx) / d * step, "root.y": cy + (fy - cy) / d * step},
                     ease="smooth")
        catcher.move(end + 0.1, 1.1, {"lleg.swing": 0.0, "rleg.swing": 0.0, "lleg.bend": 0.0, "rleg.bend": 0.0,
                                      "torso.pitch": 2.0, "head.nod": 0.0}, ease="smooth")
        catcher.move(end + 1.1, 0.6, {"arms.swing": 0.0, "torso.pitch": 0.0}, ease="smooth")
        catcher.face(end + 1.0, "relieved")
        end += 1.7
    return end


# ------------------------------------------------------------------ objects

def give(S, giver, taker, t, item=None, side_g="Right Arm", side_t="Right Arm"):
    """giver holds out an object, taker reaches, both hands meet at one point for a beat, then the taker draws it in.
    item: a held-prop id (anim Actor.held conventions) moved from giver to taker at the hand-over."""
    _need(giver, taker)
    gx, gy = _xy(giver, t)
    tx, ty = _xy(taker, t)
    mid = ((gx + tx) / 2, (gy + ty) / 2)
    hx, hy = C.scale_of(giver), C.scale_of(taker)
    point = (mid[0], mid[1], 2.4 * (hx + hy) / 2)
    gs, ts = ("rarm" if side_g.startswith("Right") else "larm"), ("rarm" if side_t.startswith("Right") else "larm")
    giver.move(t, 0.4, {gs + ".swing": 60.0}, ease="smooth")
    taker.move(t + 0.25, 0.4, {ts + ".swing": 60.0}, ease="smooth")
    giver.contacts.append(C.Contact(side_g, point, t + 0.1, t + 1.0, 0.35, 0.3, name="give"))
    taker.contacts.append(C.Contact(side_t, point, t + 0.35, t + 1.0, 0.3, 0.2, name="take"))
    t_swap = t + 0.75
    giver.move(t + 1.0, 0.4, {gs + ".swing": 0.0}, ease="smooth")
    taker.move(t + 1.0, 0.45, {ts + ".swing": 35.0, ts + ".bend": 50.0}, ease="smooth")   # brings it to the chest
    if item:
        giver.held = [h for h in getattr(giver, "held", []) or []] + [dict(item=item, t0=t, t1=t_swap,
                                                                             hand="r" if gs == "rarm" else "l")]
        taker.held = [h for h in getattr(taker, "held", []) or []] + [dict(item=item, t0=t_swap, t1=1e9,
                                                                             hand="r" if ts == "rarm" else "l")]
    giver.event(t_swap, "contact", kind="hand-over", partner=taker.name)
    return t + 1.5


def reach_after(S, a, b, t0, t1, side="Right Arm"):
    """a reaches out towards b's back as b walks away: the hand aims at b and stops at full stretch."""
    _need(a)
    g = "rarm" if side.startswith("Right") else "larm"
    a.move(t0, 0.35, {g + ".swing": 70.0, "torso.pitch": 8.0, "head.nod": -4.0}, ease="pop")
    a.contacts.append(C.Contact(side, C.body_point(b, "Torso", (0.0, -0.6, 0.5)), t0 + 0.1, t1, 0.4, 0.4,
                                reg=0.02, name="reach"))
    a.move(t1, 0.6, {g + ".swing": 0.0, "torso.pitch": 0.0, "head.nod": 0.0}, ease="smooth")
    a.face(t0, "sad")
    return t1 + 0.6
