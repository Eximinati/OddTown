"""ACTING move family: pose-to-pose gestures, reactions, loops and weight.

    pose(a, t, name_or_dict)     snap to a named pose (2-fr travel, the spring lands it)
    point(a, t, at_xy, angry)    whip an arm at a world point; angry = sustained wobble
    wave(a, t)                   hi-wave
    shock(a, t)                  face swap, sink + arms down/out, hands to head, body bounce
    slap(a, t, side)             wind-up, 150 deg strike in 1.5 fr, held follow-through  (slap_contact(t) = hit time)
    weight(a, t) / lift(a, t)    0.06-0.1 stud dip on a load change; lift into a carry / sag out of it
    loop(a, t0, t1, kind)        scrub | headscrub | swat | tantrum (trapezoid waves, not sines)
    nod(a, t) / look(a, t, ...)  head acting

Timing source: STYLE.md (sections 2, 3), analysis/motion_6Bl1NGISmJQ_b.md (Mom arm switches f166-204, Kid shock
f372-381), motion_0IlYrGYWQTM.md (scrub loops, flinch, push loop), motion_wQiOezOSMAM_a.md / _b.md (slap f9-f28,
hit reaction, tantrum, turn-and-point f180-197). Frame counts are 30 fps reference frames (fr).

How it is built
- Keys are TARGETS; the actor's default springs (arms 5 fr / zeta 0.45, head 5 fr / 0.4, torso 5 fr / 0.5) make
  the overshoot and the settle. Measured on the bake: a 2-fr key gives visible travel ~2 fr, +15-17 % overshoot
  1 fr after arrival, -3 % undershoot, still 4-5 fr after the peak = Mom's arm switch (STYLE 2).
- Arm/head lags (+1 fr) come from the engine (a.lag). Pose-to-pose order: face (t) -> torso (t+1 fr) ->
  arms/head (+1 fr, engine) -> second, rising arm (+0.5 fr).
- Everything that must be exact (wobbles, loop waves, bounces) is KEYED, never a layer, so a later pose() simply
  takes over. No function leaves keys after the time it returns, except loop() which ends exactly at t1.
- Arm geometry (R6, straight arms): swing = elevation forward (0 down, 90 horizontal forward, 180 up),
  raise = sideways out, twist = azimuth of a forward arm: twist + = across the chest, - = out to the side
  (same sign for both arms). See aim.py. Joint order = Roblox CFrame.Angles(raise, twist, swing) in the
  shoulder frame (anim.JOINT_ORDER): swing first, then twist about the vertical (= the arm's own long axis on
  a hanging or raised arm), then raise about the body's forward axis through the shoulder pivot.
- ARMS ABOVE THE SHOULDER: the R6 shoulder pivot is the arm's INNER edge (torso side, 0.5 below the top), so a
  pure sideways raise past ~100 deg swings the arm's root up over the torso top / behind the head (detached
  look). Roblox raises arms high by SWING (the jump pose is shoulder swing 180) and tilts them out with raise:
  use overhead(out, fwd) -> swing 180 - fwd, raise -out. Same hand direction as the old (swing fwd,
  raise 180 - out), but the arm's inner face stays against the torso side and its inner top corner tucks into
  the torso's top corner (Roblox Studio wave). Above the shoulder, raise MORE NEGATIVE = further out.
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core"))
import anim  # noqa: E402
if __package__:
    from . import aim
else:
    import aim

F = 1 / 30.0  # one reference frame

P = dict(
    # ---- pose-to-pose (Mom f178.5-187.5: 2 fr travel, 15 % overshoot +0.5-1 fr, -5 % undershoot, still +3.5 fr)
    travel_fr=2.0,
    leg_comp=1.0,            # legs swing with torso.pitch so the feet stay planted (R6 torso = root)
    face_lead_fr=1.0,        # face swap this long before the body keys
    arm2_lag_fr=0.5,         # the rising arm starts this much after the dropping arm
    switch_dip=0.09,         # root.z key depth on an arm switch -> ~0.06 stud visible dip (Mom 0.06)
    dip_down_fr=1.0, dip_up_fr=2.0,
    dip_delay_fr=0.5,        # dip keys start 0.5 fr after the torso keys: bottom ~1 fr after the arms start (6B f179.5)
    gravity_k=0.25,          # arm ending hanging down: 2 fr to 25 % short of the target, then 3 fr ease "out"
    gravity_tail_fr=3.0,     #   -> 3 fr visible travel, ~4 % overshoot (6B bag drop 3 %)
    # ---- point (wQ f184-197): 1.5 fr whip, +20-35 % overshoot peaking ~2.5 fr after arrival, slow sink 6 fr
    point_fr=1.5,
    point_over=0.15,         # keyed overshoot past the target (fraction of the move); spring adds the rest
    point_hold_fr=1.0,       # the keyed overshoot is held this long
    point_sink_fr=5.0,
    point_elev=6.0,          # final elevation above horizontal
    angry_amp=9.5,           # keyed wobble amplitude (deg) -> ~+-10 deg after the spring
    angry_period_fr=10.5,
    angry_decay=0.97,        # per half cycle (zeta ~0.05: "almost no damping")
    # ---- wave
    # Roblox R6 wave: arm up by swing (180 - wave_fwd), tilted out wave_out from vertical, rocked +-wave_amp
    # about the body's forward axis at the shoulder (raise), slight turn about its own axis (twist)
    wave_period_fr=8.0, wave_amp=15.0, wave_out=25.0, wave_fwd=18.0, wave_twist=6.0,
    # ---- shock (Kid f372-381)
    shock_sink=-0.28,        # key; visible ~-0.22
    shock_antic_fr=1.5,
    shock_up_fr=2.5,
    shock_arm_lead_fr=2.0,   # arm keys start this long before the face swap (spring + arm lag ~1.5-2 fr)
    # ---- slap (CAMO f9.5-f28)
    slap_wind_fr=1.5, slap_hold_fr=1.5, slap_fr=1.0,
    slap_back=-150.0,        # arm azimuth at wind-up (deg, - = behind the side)
    slap_end=28.0,           # keyed end azimuth (follow-through, held); the spring carries it ~+40
    slap_contact_fr=3.2,     # strike start -> visible contact (arm crosses the front)
    slap_rise=0.06,          # root.z key above rest as the body pulls up (spring -> ~+0.07 peak)
    slap_crouch=-0.4,
    slap_elev=104.0,         # arm elevation during the strike (hand at the victim's head height)
    slap_lunge=26.0,         # torso pitch into the hit
    slap_slide=0.5,          # root slides this far toward the victim on the strike (studs)
    slap_follow_fr=12.0,
    # ---- weight (Mom: 0.06 stud per switch; lift up 2 fr, sag 6-7 fr)
    weight_dip=0.12, lift_fr=2.0, sag_fr=6.5,
    # ---- loops
    scrub_period_fr=8.0, swat_period_fr=5.0, tantrum_period_fr=11.0,
    loop_travel_fr=2.0,
    # ---- nod (Dad f223-232: 2 fr down 12 deg, hold 3, 3 up, +25 % above start)
    nod_deg=12.0, nod_down_fr=2.0, nod_hold_fr=3.0, nod_up_fr=3.0,
)

UPPER = ["larm.swing", "larm.raise", "larm.twist", "rarm.swing", "rarm.raise", "rarm.twist",
         "torso.pitch", "torso.roll", "torso.twist", "head.nod", "head.turn", "head.tilt"]

# Named poses. Values are (left, right) for "arms.*". A named pose is a FULL upper body: channels it does not list
# go back to 0. Measured/eyeballed from the references noted.
POSES = {
    "neutral": {},
    "rest": {"arms.raise": (4, 4)},
    # wQ f185-197: arm straight out at the side-front, ~5 deg above horizontal; head tilted, angry lean
    "point": {"rarm.swing": 96, "rarm.twist": -40, "torso.twist": -6, "torso.roll": 4, "head.tilt": 8,
              "head.turn": -10},
    # tantrum V / "ta-da" (wQ f84, 6B kid hop): arms 120-150 deg in a V
    "both_arms_up": {"arms.swing": (168, 168), "arms.raise": (-45, -45), "torso.pitch": -5, "head.nod": -10},
    # Kid shock f378: arms nearly vertical beside the head, hands at the crown (overhead, tilted 10 deg in)
    "hands_on_head": {"arms.swing": (175, 175), "arms.raise": (10, 10), "head.nod": -4},
    # wQ f17-f28 / f69-f71: hands pressed to the face, head bowed, shoulders hunched
    "hands_on_face": {"arms.swing": (140, 140), "arms.twist": (34, 34), "head.nod": 22, "torso.pitch": 12},
    "shrug": {"arms.raise": (43.6, 43.6), "arms.swing": (-1.3, -1.3), "arms.twist": (-26.9, -26.9), "head.tilt": 14,
              "head.nod": -4},
    "arms_crossed": {"arms.swing": (72, 80), "arms.twist": (62, 58), "head.tilt": -6, "head.nod": -5,
                     "torso.roll": -3},
    # 6B Mom/kid carry: arms locked forward at chest height
    "hold_forward": {"arms.swing": (80, 80), "arms.twist": (10, 10)},
    # 0Il f1-21 torso scrub (mid pose of the loop), f27-46 head scrub
    "scrub": {"arms.swing": (65, 85), "arms.twist": (40, 55), "head.nod": 4},
    "headscrub": {"arms.swing": (162.2, 162.2), "arms.twist": (27.7, 27.7), "arms.raise": (9, 9)},
    # 0Il f165 cover pose: arms folded high across the chest, head rolled
    "cover": {"arms.swing": (100, 92), "arms.twist": (60, 55), "head.tilt": 22, "head.nod": 10, "torso.pitch": 8},
    "hips": {"arms.raise": (26.2, 26.2), "arms.swing": (-5.3, -5.3), "arms.twist": (22.7, 22.7), "torso.roll": 4,
             "head.tilt": 6},
    "facepalm": {"rarm.swing": 142, "rarm.twist": 32, "head.nod": 20, "torso.pitch": 6},
    "think": {"rarm.swing": 118, "rarm.twist": 42, "head.tilt": 12, "head.turn": 8},
    # for the jointed storybook characters (elbows bend); on block characters only the shoulder part shows
    "fold_arms": {"arms.swing": (32, 40), "arms.raise": (8, 8), "arms.bend": (80, 92), "arms.fold": (74, 74), "head.nod": -5},
    "chin_hand": {"rarm.swing": 42, "rarm.raise": -4, "rarm.bend": 122, "rarm.fold": 34, "larm.swing": 14, "larm.bend": 82,
                  "larm.fold": 76, "head.tilt": 8, "head.nod": 4},
    "hand_on_hip": {"larm.raise": 34, "larm.bend": 96, "larm.fold": 86, "head.tilt": 6, "torso.roll": 3},
    # 6B Mom poses B / C (f184.5 / f194): one arm out horizontal, the other raised high; head toward the high arm
    "flex_r": {"rarm.raise": -42, "rarm.swing": 160, "larm.raise": 84, "larm.swing": 25, "head.tilt": 12,
               "head.turn": -10},
    "flex_l": {"larm.raise": -42, "larm.swing": 160, "rarm.raise": 84, "rarm.swing": 25, "head.tilt": -12,
               "head.turn": 10, "torso.twist": 25},
    "wave": {"rarm.raise": -25, "rarm.swing": 162, "head.tilt": 10},
    # Grounded dramatic acting poses (no overhead flailing)
    "recoil": {"larm.swing": 38, "larm.twist": 32, "rarm.swing": -14, "rarm.raise": 10,
               "torso.pitch": -9, "torso.twist": -10, "head.nod": -4, "head.tilt": 6},
    "guard_chest": {"arms.swing": (68, 56), "arms.twist": (48, 42), "torso.pitch": 8,
                    "head.nod": 10, "head.tilt": 6},
    "lean_inspect": {"arms.swing": (24, 24), "arms.raise": (8, 8), "torso.pitch": 16,
                     "head.nod": 14, "head.tilt": -4},
    "turn_away": {"arms.raise": (5, 5), "arms.swing": (-6, -6), "torso.twist": 14,
                  "head.nod": 10, "head.turn": 16},
    # ---- emotion and everyday acting (production/direction/performance.md says when to use which)
    "slump": {"arms.raise": (2, 2), "arms.swing": (12, 12), "torso.pitch": 15, "head.nod": 30},
    "cower": {"arms.swing": (150, 138), "arms.twist": (26, 30), "torso.pitch": 20, "torso.twist": 16, "head.nod": 16,
              "head.tilt": 12},
    "fists": {"arms.swing": (-16, -16), "arms.raise": (19, 19), "torso.pitch": 11, "head.nod": 9},
    "proud": {"arms.raise": (25, 25), "arms.swing": (-13, -13), "torso.pitch": -9, "head.nod": -15},
    "shout": {"rarm.swing": 161, "rarm.raise": 8, "rarm.twist": -7, "larm.raise": 26, "larm.swing": -12, "torso.pitch": 10,
              "head.nod": -7},
    "whisper": {"rarm.swing": 156, "rarm.raise": 10, "rarm.twist": -8, "torso.roll": 8, "head.tilt": 14, "torso.pitch": 8},
    "gasp": {"arms.swing": (108, 108), "arms.twist": (36, 36), "torso.pitch": -8, "head.nod": -8},
    "present": {"rarm.swing": 66, "rarm.twist": -38, "head.turn": -12, "head.tilt": 8},
    "reach": {"rarm.swing": 94, "larm.swing": -20, "torso.pitch": 15},
    "offer": {"arms.swing": (78, 78), "arms.twist": (16, 16), "torso.pitch": 8, "head.nod": 4},
    "beg": {"arms.swing": (92, 92), "arms.twist": (36, 36), "torso.pitch": 19, "head.nod": -15},
    "shy": {"arms.swing": (-18, -18), "arms.twist": (30, 30), "head.nod": 20, "head.tilt": 16, "torso.twist": 14},
    "yuck": {"arms.swing": (68, 68), "arms.twist": (-22, -22), "torso.pitch": -14, "head.turn": 26, "head.nod": 6},
    "cover_ears": {"arms.swing": (170, 170), "arms.raise": (16, 16), "torso.pitch": 10, "head.nod": 12},
    "victory": {"rarm.swing": 170, "rarm.raise": -16, "larm.raise": 24, "head.nod": -14, "torso.pitch": -6},
    "bow": {"arms.swing": (16, 16), "torso.pitch": 38, "head.nod": 12},
    "salute": {"rarm.swing": 146, "rarm.twist": 24, "head.nod": -4},
    "wipe_eyes": {"rarm.swing": 138, "rarm.twist": 38, "larm.swing": 8, "torso.pitch": 10, "head.nod": 19},
    "sneaky": {"arms.swing": (48, 48), "arms.twist": (34, 34), "torso.pitch": 22, "head.nod": -10},
    "listen": {"rarm.swing": 156, "rarm.raise": 6, "torso.roll": 10, "head.tilt": 18, "head.turn": 16},
}
POSES["ta-da"] = POSES["tada"] = POSES["both_arms_up"]
POSES["carry"] = POSES["hold_forward"]


# ------------------------------------------------------------------ helpers

def _full(name_or_dict):
    """Named pose -> full upper-body dict (unlisted channels 0). Dict -> expanded, partial."""
    if isinstance(name_or_dict, str):
        out = {c: 0.0 for c in UPPER}
        out.update(anim._expand(POSES[name_or_dict]))
        return out
    return anim._expand(name_or_dict)


def overhead(out, fwd=12.0):
    """(swing, raise) for an arm held above the shoulder the Roblox way: up by swing, tilted `out` deg out from
    vertical (negative = in toward the head), leaning `fwd` deg forward. Same hand direction as the old
    (swing fwd, raise 180 - out) but the arm stays against the torso side instead of hinging over its top."""
    return 180.0 - fwd, -out


def _elev(sw, ra):
    """Approximate hand height (-1 down .. +1 up) of an arm from swing/raise (twist only turns it)."""
    return -math.cos(math.radians(sw)) * math.cos(math.radians(ra))


def _legs_comp(body):
    """R6: the torso is the root, so torso.pitch tilts the legs too. Swing both legs by the same angle so the
    feet stay planted and the pitch reads as a bow at the hips (only if the pose does not key the legs)."""
    if "torso.pitch" in body and not any(c.startswith(("lleg", "rleg")) for c in body):
        body["lleg.swing"] = body["rleg.swing"] = body["torso.pitch"] * P["leg_comp"]
    return body


def _key(a, t, dur, pose, ease="smooth"):
    if pose:
        a.move(t, dur, pose, ease=ease)


def _local_angle(a, t, xy):
    """Azimuth of world point xy from the actor at time t: 0 = straight ahead, + = to the actor's right."""
    x, y = a.value("root.x", t), a.value("root.y", t)
    yaw = math.radians(a.value("root.yaw", t))
    fx, fy = -math.sin(yaw), math.cos(yaw)
    rx, ry = math.cos(yaw), math.sin(yaw)
    dx, dy = xy[0] - x, xy[1] - y
    return math.degrees(math.atan2(dx * rx + dy * ry, dx * fx + dy * fy))


def weight(a, t, depth=None, scene=None):
    """Weight dip on a load change: root.z down 1 fr, back up over 2 fr (keyed -0.12 -> ~0.06-0.08 stud visible
    after the root.z spring; bottom ~2 fr after t, still ~6 fr). Returns t + 3 fr."""
    d = P["weight_dip"] if depth is None else depth
    z0 = a.ch["root.z"].sample(t)
    a.move(t, P["dip_down_fr"] * F, {"root.z": z0 - d}, ease="out")
    a.move(t + P["dip_down_fr"] * F, P["dip_up_fr"] * F, {"root.z": z0}, ease="smooth")
    return t + (P["dip_down_fr"] + P["dip_up_fr"]) * F


# ------------------------------------------------------------------ pose to pose

def pose(a, t, name_or_dict, dur=None, face=None, dip=None, scene=None):
    """Snap to a pose. Timing (fr): face swap at t (if given), body keys from t+1; torso keys first, arms/head +1
    (engine lag), the arm that rises +0.5 more. Travel `dur` (default 2 fr) -> visible: 2 fr travel, +15 %
    overshoot ~1 fr after arrival, -3 % undershoot, still ~5 fr after the peak. An arm ending hanging down is a
    gravity stop (2 fr to 25 % short, then 3 fr ease-out: ~4 % overshoot, 6B f187.5-192). `dip`: weight dip (None = automatic when both arms swap
    up/down, Mom 0.06 stud). Returns the time the keys arrive (add 3-7 fr of hold before the next pose)."""
    dur = P["travel_fr"] * F if dur is None else dur
    if face:
        a.face(t, face)
        t = t + P["face_lead_fr"] * F
    tgt = _full(name_or_dict)
    # split per arm, decide who rises
    arms = {}
    for side in ("larm", "rarm"):
        ch = {c: v for c, v in tgt.items() if c.startswith(side)}
        if not ch:
            continue
        sw0, ra0 = a.ch[side + ".swing"].sample(t), a.ch[side + ".raise"].sample(t)
        sw1, ra1 = ch.get(side + ".swing", sw0), ch.get(side + ".raise", ra0)
        arms[side] = (ch, _elev(sw1, ra1) - _elev(sw0, ra0), _elev(sw1, ra1))
    opposite = len(arms) == 2 and arms["larm"][1] * arms["rarm"][1] < -0.04
    for side, (ch, de, e1) in arms.items():
        st = t + (P["arm2_lag_fr"] * F if opposite and de > 0 else 0.0)
        if e1 < -0.85 and de < -0.2:            # ends hanging straight down: gravity stop, no spring bounce
            k = P["gravity_k"]
            mid = {c: a.ch[c].sample(st) * k + v * (1 - k) for c, v in ch.items()}
            _key(a, st, dur, mid)
            _key(a, st + dur, P["gravity_tail_fr"] * F, ch, ease="out")
        else:
            _key(a, st, dur, ch)
    body = {c: v for c, v in tgt.items() if not c.startswith(("larm", "rarm"))}
    _legs_comp(body)
    _key(a, t, dur, body)
    if dip or (dip is None and opposite):
        weight(a, t + P["dip_delay_fr"] * F, P["switch_dip"] if dip in (None, True) else dip)
    return t + dur


# ------------------------------------------------------------------ gestures

def _drop(a, t, ch, dur=None):
    """Key channels `ch` to an arm-hanging-down target as a gravity stop: 2 fr to 25 % short, then 3 fr ease out
    -> visible 3 fr travel, ~4 % overshoot (6B bag drop f187.5-192: 3 %). Returns key end."""
    dur = P["travel_fr"] * F if dur is None else dur
    k = P["gravity_k"]
    mid = {c: a.ch[c].sample(t) * k + v * (1 - k) for c, v in ch.items()}
    a.move(t, dur, mid)
    a.move(t + dur, P["gravity_tail_fr"] * F, ch, ease="out")
    return t + dur + P["gravity_tail_fr"] * F


def point(a, t, at_xy=None, angry=False, side=None, hold=1.0, face=None, scene=None, *,
          at_xyz=None, target_height=None, controlled=False):
    """Look first, then point at an XYZ mark (or an XY mark with optional world height).

    The legacy XY default is a shallow upward ray. Without a mark, aim ahead-right.
    A controlled point eases in and releases; other points hold the arm out.
    """
    if at_xyz is None:
        world = a.world(t)
        x, y, z = world["loc"]
        if at_xy is None:
            angle = world["yaw"] - math.radians(25)
            at_xy = (x - 6 * math.sin(angle), y + 6 * math.cos(angle))
        if target_height is None:
            distance = math.hypot(at_xy[0] - x, at_xy[1] - y)
            target_height = z + anim.TORSO_H + .5 + distance * math.tan(math.radians(P["point_elev"]))
        at_xyz = (*at_xy, target_height)

    arm_start = t + (2 * F if controlled else F)
    travel = 6 * F if controlled else P["point_fr"] * F
    peak = arm_start + travel + (0 if controlled else P["point_hold_fr"] * F)
    settled = peak + (0 if controlled else P["point_sink_fr"] * F)
    result = aim.solve_point(a, settled, at_xyz, side)
    torso = result["torso_lead"]
    result = aim.solve_point(a, settled, at_xyz, side, torso_twist=torso)
    arm = result["side"] + "arm"
    pose = result["channels"]
    rest = {c: a.value(c, arm_start) for c in pose}
    sample_time = settled + a.lag.get(arm, 0.)
    sampled = a.sample(sample_time)
    pose = {c: aim._clamp(v - (sampled[c] - a._raw(c, sample_time)), *aim.ARM_LIMITS[c.split(".")[1]])
            for c, v in pose.items()}
    if face or angry:
        a.face(t if controlled else t - F, face or "angry")
    look_at(a, t, at_xyz, torso_twist=torso)
    t_end = t + hold
    if controlled:
        release = max(settled + 2 * F, t_end)
        a.nospring(arm, t, release + 5 * F + a.lag.get(arm, 0.))
        a.move(arm_start, travel, pose)
        return a.move(release, 5 * F, rest)

    swing = arm + ".swing"
    sw1 = pose[swing]
    over = aim._clamp(sw1 + P["point_over"] * (sw1 - rest[swing]), *aim.ARM_LIMITS["swing"])
    a.move(arm_start, travel, pose | {swing: over}, ease="in")
    if angry:
        half = P["angry_period_fr"] * F / 2
        amp, sgn, tt = P["angry_amp"], -1, peak
        while tt + half < t_end - 1e-6:
            a.move(tt, half, {swing: aim._clamp(sw1 + sgn * amp, *aim.ARM_LIMITS["swing"])})
            amp *= P["angry_decay"]
            tt += half
            sgn = -sgn
        a.move(tt, max(F, t_end - tt), {swing: sw1})
    else:
        a.move(peak, settled - peak, {swing: sw1}, ease="out")
    return t_end


def wave(a, t, side="r", n=2, face="happy", scene=None):
    """Hi-wave, Roblox R6 style (Studio reference: analysis/wave_right_roblox.png). Face at t; arm up from t+1
    (2 fr, sprung): overhead(wave_out, wave_fwd) = swing ~162 up the front, raise -25 = tilted out, so the arm's
    inner face stays on the torso side and its inner corner tucks into the torso's top corner. Then n
    side-to-side cycles (8 fr period: 2 fr travel + 2 fr hold) rocking the raise +-wave_amp about the body's
    forward axis at the shoulder, with a slight turn about the arm's own axis (twist +-wave_twist). Back to
    centre, then a gravity drop down the front (3 fr visible). Head tilts toward the arm +1 fr.
    Returns the key end of the drop."""
    arm = side + "arm"
    if face:
        a.face(t, face)
    t += F
    sw, ra = overhead(P["wave_out"], P["wave_fwd"])
    a.move(t, 2 * F, {arm + ".raise": ra, arm + ".swing": sw, arm + ".twist": 0})
    a.move(t + F, 3 * F, {"head.tilt": 10 if side == "r" else -10, "torso.roll": -3 if side == "r" else 3})
    tt = t + 4 * F
    half = P["wave_period_fr"] * F / 2
    for i in range(2 * n):
        sgn = -1 if i % 2 == 0 else 1          # -1: further out first, +1: in toward the head
        a.move(tt, P["loop_travel_fr"] * F, {arm + ".raise": ra + sgn * P["wave_amp"],
                                             arm + ".twist": -sgn * P["wave_twist"]}, ease="smooth")
        tt += half
    a.move(tt, 2 * F, {arm + ".raise": ra, arm + ".twist": 0})
    tt += 3 * F
    end = _drop(a, tt, {arm + ".raise": 4, arm + ".swing": 0, arm + ".twist": 0})
    a.move(tt + F, 3 * F, {"head.tilt": 0, "torso.roll": 0})
    return end


def shock(a, t, face="shock", scene=None):
    """Shock (Kid f372-381, face swap f373.5 = t): body keys start 1 fr BEFORE t (the spring delays them ~1 fr,
    so the visible sink starts at t). Visible: sink ~0.22 stud bottom ~t+1.5..2 with the arms swung down/out
    ~45 deg (the only real anticipation); hands up to the head t+1.5..4 (+10 %, top ~t+4.5); body rebound ~+0.03
    at t+3.5, dip ~0.15 at t+5.5, still ~t+7.5. Head dips with the body then faces front. Returns t + 8 fr."""
    a.face(t, face)
    z0 = a.ch["root.z"].sample(t)
    t0 = t - F
    ta = P["shock_antic_fr"] * F
    a.move(t0, ta, {"root.z": z0 + P["shock_sink"], "head.nod": 14, "torso.pitch": 6, "legs.swing": 6}, ease="out")
    tarm = t - P["shock_arm_lead_fr"] * F
    a.move(tarm, ta, {"arms.raise": (48, 48), "arms.swing": (14, 14), "arms.twist": (0, 0)}, ease="out")
    t1 = t0 + ta
    a.move(tarm + ta, P["shock_up_fr"] * F, _full("hands_on_head"))
    a.move(t1, 2 * F, {"root.z": z0 + 0.06, "torso.pitch": -3, "legs.swing": -3}, ease="smooth")
    a.move(t1 + 2 * F, 2 * F, {"root.z": z0 - 0.18}, ease="smooth")
    a.move(t1 + 4 * F, 2 * F, {"root.z": z0, "torso.pitch": 0, "legs.swing": 0}, ease="smooth")
    return t + 8 * F


def slap_contact(t):
    """Time (s) the slapping hand visibly crosses the front (hits the victim) for a slap() started at t."""
    return t + (P["slap_wind_fr"] + P["slap_hold_fr"] + P["slap_contact_fr"]) * F


def slap(a, t, side="r", victim_xy=None, scene=None):
    """Slap (CAMO f9.5-f28). Wind-up keys t..t+2.5 fr: arm flat at shoulder height ~135 deg behind the front, torso
    twisted 20 deg away, 0.4 crouch, head tucked (visible ~2.5 fr, extreme held ~1 fr). Strike: arm sweeps ~150
    deg in ~1.5-2 fr (key ease-in to +5, then 2.5 fr on to +28; the spring carries it ~+40 = follow-through and it
    is held there), torso lunges 30 deg + twists into it, root slides 0.5 toward victim_xy; body rises out of the
    crouch over 4 fr, the spring overshoots ~+16 %. Contact at slap_contact(t). Returns the end of the held
    follow-through (12 fr after the strike)."""
    s = 1 if side == "r" else -1
    arm = side + "arm"
    a.face(t - F, "angry")
    tw = P["slap_wind_fr"] * F
    z0 = a.ch["root.z"].sample(t)
    a.move(t, tw, {arm + ".swing": 92, arm + ".twist": P["slap_back"], arm + ".raise": 0}, ease="smooth")
    other = ("l" if side == "r" else "r") + "arm"
    a.move(t, tw, {other + ".swing": 47, other + ".raise": 21, other + ".twist": 19})
    a.move(t, tw, {"torso.twist": -20 * s, "torso.pitch": 10, "root.z": z0 + P["slap_crouch"], "head.nod": 18,
                   "head.turn": 10 * s, "lleg.swing": 22, "rleg.swing": -2, "legs.raise": (8, 8)}, ease="out")
    ts = t + tw + P["slap_hold_fr"] * F
    st = P["slap_fr"] * F
    a.move(ts, st, {arm + ".twist": 5, arm + ".swing": P["slap_elev"]}, ease="in")
    a.move(ts + st, 2.5 * F, {arm + ".twist": P["slap_end"]}, ease="out")
    a.move(ts, st, {other + ".swing": -20, other + ".raise": 15, other + ".twist": 0})
    lead, back = ("rleg", "lleg") if side == "r" else ("lleg", "rleg")
    a.move(ts, st, {"torso.twist": 22 * s, "torso.pitch": P["slap_lunge"], "head.nod": -5,
                    "head.turn": -8 * s, lead + ".swing": P["slap_lunge"] + 25,
                    back + ".swing": P["slap_lunge"] - 30}, ease="in")
    if victim_xy is not None:
        x0, y0 = a.ch["root.x"].sample(ts), a.ch["root.y"].sample(ts)
        dx, dy = victim_xy[0] - x0, victim_xy[1] - y0
        d = math.hypot(dx, dy) or 1.0
        k = P["slap_slide"] / d
        a.move(ts + F, 2 * F, {"root.x": x0 + dx * k, "root.y": y0 + dy * k}, ease="out")   # with the swing
    # lunge held 1 fr, then the body pulls up over 4 fr; root.z spring overshoots up (+16 %, CAMO f17.5)
    te = ts + st + F
    a.hold(te, ["torso.pitch"])
    a.move(te, 4 * F, {"root.z": z0 + P["slap_rise"], "torso.pitch": 3, lead + ".swing": 25,
                       back + ".swing": -25, "legs.raise": (4, 4)}, ease="smooth")
    a.move(te + 4 * F, 3 * F, {"root.z": z0, "torso.twist": 12 * s, "head.nod": 0, "head.turn": -15 * s},
           ease="smooth")
    return ts + st + P["slap_follow_fr"] * F


def lift(a, t, pose_name="hold_forward", up=True, scene=None):
    """Lift into a carry (up=True): arms snap up in 2 fr with a weight dip (~0.07 stud, 1 fr down / 2 up) and the
    head sinks 1 fr behind the torso (Mom f166-171). up=False: sag the load down slowly (6.5 fr, no overshoot)
    with the body rising a little. Returns the key arrival time."""
    if up:
        weight(a, t, P["weight_dip"])
        end = pose(a, t, pose_name, dur=P["lift_fr"] * F, dip=False)
        a.move(t + 2 * F, 1.5 * F, {"head.nod": 10})
        a.move(t + 3.5 * F, 3 * F, {"head.nod": 0})
        return end
    a.move(t, P["sag_fr"] * F, {"arms.swing": (0, 0), "arms.twist": (0, 0), "arms.raise": (0, 0)},
           ease="smooth")
    weight(a, t + P["sag_fr"] * F * 0.6, 0.06)
    return t + P["sag_fr"] * F


def nod(a, t, deg=None, quick=False, scene=None):
    """Head nod. Lazy (Dad f223-232): 2 fr down, 3 fr hold, 3 fr up, the head spring rises ~25 % above the
    start, still 2 fr later. quick=True: 1.5 down / 1 hold / 2 up. Returns key end."""
    d = P["nod_deg"] if deg is None else deg
    n0 = a.ch["head.nod"].sample(t)
    dn, hd, upf = (1.5, 1.0, 2.0) if quick else (P["nod_down_fr"], P["nod_hold_fr"], P["nod_up_fr"])
    a.move(t, dn * F, {"head.nod": n0 + d}, ease="smooth")
    a.move(t + (dn + hd) * F, upf * F, {"head.nod": n0}, ease="smooth")
    return t + (dn + hd + upf) * F


def look(a, t, turn=0.0, nod=0.0, tilt=None, dur=3 * F, body=0.25, scene=None, *, at_xyz=None):
    """Look: the head turns/nods to the target in `dur` (default 3 fr, head spring -> ~15 % overshoot, still ~5
    fr later), the torso twists `body` x the turn 1 fr later. Returns t + dur."""
    if at_xyz is not None:
        return look_at(a, t, at_xyz, dur=dur, body=body, tilt=tilt)
    pose_ = {"head.turn": turn, "head.nod": nod}
    if tilt is not None:
        pose_["head.tilt"] = tilt
    a.move(t, dur, pose_)
    if body:
        a.move(t + F, dur, {"torso.twist": body * turn})
    return t + dur


def look_at(a, t, target_xyz, *, dur=3 * F, body=0.25, tilt=None, torso_twist=None):
    """Lead with the eyes and head; key the torso one frame later."""
    first = aim.aim_head(a, t, target_xyz)
    if torso_twist is None and body:
        torso_twist = a.sample(t)["torso.twist"] + body * first["head.turn"]
    head = aim.aim_head(a, t + dur, target_xyz, torso_twist=torso_twist)
    a.gaze_keys.append((t, first["entry_gaze"]))
    a.gaze_keys.append((t + dur, head.pop("gaze")))
    head.pop("entry_gaze")
    if tilt is not None:
        head["head.tilt"] = tilt
    head_time = t + dur + a.lag.get("head", 0.)
    sampled = a.sample(head_time)
    a.move(t, dur, {c: v - (sampled[c] - a._raw(c, head_time)) for c, v in head.items()})
    if torso_twist is not None:
        body_time = t + F + dur + a.lag.get("torso", 0.)
        layer = a.sample(body_time)["torso.twist"] - a._raw("torso.twist", body_time)
        a.move(t + F, dur, {"torso.twist": torso_twist - layer})
    return t + dur


# ------------------------------------------------------------------ moving gestures

# kind -> (base pose, seconds per cycle, [(fraction of the cycle, {channel: value}), ...]). Values are absolute targets.
GESTURES = {
    "talk": ({}, 1.04, [(0.00, {"rarm.swing": 68, "rarm.twist": -26, "larm.swing": 8, "larm.twist": 0, "head.nod": 7, "head.tilt": 7}),
                        (0.25, {"rarm.swing": 42, "rarm.twist": -10, "head.nod": -3}),
                        (0.50, {"larm.swing": 68, "larm.twist": -26, "rarm.swing": 8, "rarm.twist": 0, "head.nod": 7, "head.tilt": -7}),
                        (0.75, {"larm.swing": 42, "larm.twist": -10, "head.nod": -3})]),
    "call": ("shout", 0.64, [(0.00, {"torso.pitch": 20, "head.nod": -14, "larm.raise": 40}),
                             (0.55, {"torso.pitch": 2, "head.nod": 0, "larm.raise": 16})]),
    "no": ({}, 0.56, [(0.00, {"head.turn": 24}), (0.50, {"head.turn": -24})]),
    "yes": ({}, 0.52, [(0.00, {"head.nod": 17}), (0.50, {"head.nod": -5})]),
    "laugh": ("guard_chest", 0.36, [(0.00, {"torso.pitch": -15, "head.nod": -20}), (0.50, {"torso.pitch": 6, "head.nod": -4})]),
    "cry": ("wipe_eyes", 0.46, [(0.00, {"torso.pitch": 17, "head.nod": 27}), (0.50, {"torso.pitch": 7, "head.nod": 15})]),
    "shiver": ("guard_chest", 0.20, [(0.00, {"torso.roll": 4, "head.tilt": -5}), (0.50, {"torso.roll": -4, "head.tilt": 5})]),
    "clap": ({"arms.swing": (92, 92), "head.nod": -4}, 0.34, [(0.00, {"larm.twist": 40, "rarm.twist": 40}),
                                                              (0.50, {"larm.twist": 4, "rarm.twist": 4})]),
    "beckon": ({"head.tilt": 8}, 0.62, [(0.00, {"rarm.swing": 92}), (0.50, {"rarm.swing": 146})]),
    "stomp": ("fists", 0.58, [(0.00, {"rleg.swing": 48, "head.nod": -4}), (0.50, {"rleg.swing": 0, "head.nod": 16})]),
    "look_around": ({}, 1.60, [(0.00, {"head.turn": 42, "torso.twist": 12}), (0.50, {"head.turn": -42, "torso.twist": -12})]),
    "double_take": ({}, 1.20, [(0.00, {"head.turn": 38}), (0.38, {"head.turn": 4}), (0.58, {"head.turn": 44, "head.nod": -10}),
                               (0.72, {"head.turn": 0, "head.nod": -14, "torso.pitch": -8})]),
    "beg": ("beg", 0.66, [(0.00, {"arms.swing": (108, 108)}), (0.50, {"arms.swing": (78, 78)})]),
}


def gesture(a, t0, t1, kind="talk", face=None, scene=None):
    """A gesture that keeps going from t0 to t1 and then lets go (arms down, head front by t1 + 6 fr):
    talk, call, no, yes, laugh, cry, shiver, clap, beckon, stomp, look_around, double_take, beg."""
    if kind not in GESTURES:
        raise ValueError("unknown gesture %r: use one of %s" % (kind, ", ".join(sorted(GESTURES))))
    base, per, keys = GESTURES[kind]
    if face:
        a.face(t0, face)
    t = t0
    if base:
        pose(a, t0, base if isinstance(base, str) else dict(base), dip=False)
        t = t0 + 4 * F
    touched = set(anim._expand(_full(base) if isinstance(base, str) else dict(base)))
    for _f, ch in keys:
        touched |= set(anim._expand(dict(ch)))
    once = kind == "double_take"
    start, stop = t, t1
    while t < stop - 2 * F:
        for k, (fr, ch) in enumerate(keys):
            ta = t + fr * per
            if ta >= stop - F:
                break
            nxt = keys[k + 1][0] if k + 1 < len(keys) else 1.0
            a.move(ta, min(max(2 * F, (nxt - fr) * per * 0.7), stop - ta), dict(ch), ease="smooth")
        t += per
        if once:
            break
    rest = {c: 0.0 for c in touched}
    a.move(max(start, stop), 6 * F, rest, ease="smooth")
    return stop + 6 * F


# ------------------------------------------------------------------ loops

def _trap(p, segs, bounce):
    """Trapezoid wave value at p frames into the cycle. segs = [(level, travel_fr, hold_fr), ...] (one cycle).
    Travel = smoothstep from the previous level; the hold starts with a 1-fr bounce back by `bounce` x the step
    (reach the extreme, ease back 1 fr, come back: 0Il f19-21 279 -> 272 -> 277.5)."""
    L = sum(tr + h for _, tr, h in segs)
    p = p % L
    prev = segs[-1][0]
    for lvl, tr, h in segs:
        if p < tr:
            u = p / tr
            return prev + (lvl - prev) * (u * u * (3 - 2 * u))
        p -= tr
        if p < h:
            q = min(p, 2.0)
            return lvl - (lvl - prev) * bounce * math.sin(math.pi * q / 2.0)
        p -= h
        prev = lvl
    return segs[-1][0]


def _wave_layer(a, t0, t1, segs, chans, bounce=0.15, ramp_fr=2.0):
    """Add an (unsprung) trapezoid-wave layer between t0 and t1: chans = {channel: (amplitude, phase_fr)}.
    Amplitude ramps in/out over ramp_fr at the ends."""
    ramp = ramp_fr * F

    def fn(actor, t):
        if t <= t0 or t >= t1:
            return {}
        e = min(1.0, (t - t0) / ramp, (t1 - t) / ramp)
        e = e * e * (3 - 2 * e)
        out = {}
        for c, (amp, ph) in chans.items():
            out[c] = amp * e * _trap((t - t0) / F - ph, segs, bounce)
        return out
    a.layer(fn)


def loop(a, t0, t1, kind="scrub", scene=None):
    """Loops (0Il f1-46, f171-200; wQ f89-111). The base pose is keyed with pose() at t0 (sprung); the cycle is an
    exact, unsprung trapezoid-wave layer (STYLE 3 'Loops') from t0+2 fr to t1, so every extreme is a 2-3 fr
    hold with a 1-fr 15-20 % bounce, not a sine. Ends at t1 on the base pose (pose() to leave it).
    scrub      period 8 fr = 2 fr travel + 2 fr hold per half; arms in anti-phase across the chest
               (swing +-18, twist +-12 = ~45 deg shoulder p-p)
    headscrub  period 8 fr, arms over the head anti-phase (swing +-12, raise +-6), head roll +-2.5 deg 0.5 fr
               behind the left arm
    swat       period 5 fr square wave: 1 fr out, 1 fr held (2 up), 1 fr back, 2 fr held (3 down); back (right)
               arm swing 70 <-> 105 + raise +-10; front arm counter-tilts +-7 half a period later; head locked
    tantrum    period 11 fr (keyed, sprung): torso roll +-15, arms in a V pumping +-15 out of phase, legs kick
               at the roll extremes
    Returns t1."""
    if kind in ("scrub", "headscrub"):
        pose(a, t0, kind, dip=False)
        segs = [(1.0, 2.0, 2.0), (-1.0, 2.0, 2.0)]
        if kind == "scrub":
            ch = {"larm.swing": (18, 0), "rarm.swing": (-18, 0), "larm.twist": (12, 0), "rarm.twist": (-12, 0)}
        else:
            ch = {"larm.swing": (12, 0), "rarm.swing": (-12, 0), "larm.raise": (6, 0), "rarm.raise": (-6, 0),
                  "head.tilt": (-2.5, 0.5)}
        _wave_layer(a, t0 + 2 * F, t1, segs, ch, bounce=0.18)
        return t1
    if kind == "swat":
        base = {"rarm.swing": 66.6, "rarm.raise": 44.1, "rarm.twist": -22.5, "larm.swing": 78, "larm.twist": 60,
                "torso.roll": -6, "torso.twist": -12, "head.tilt": 10}
        pose(a, t0, base, dip=False)
        per = P["swat_period_fr"]
        segs = [(1.0, 1.0, 1.0), (-1.0, 1.0, 2.0)]
        ch = {"rarm.swing": (17.5, 0), "rarm.raise": (10, 0), "larm.swing": (7, per / 2)}
        _wave_layer(a, t0 + 2 * F, t1, segs, ch, bounce=0.1, ramp_fr=1.0)
        return t1
    if kind == "draw":                       # small circles with the right hand (drawing on someone / something)
        pose(a, t0, {"rarm.swing": 78, "rarm.raise": -10, "rarm.twist": 0, "head.nod": 10}, dip=False)
        segs = [(1.0, 1.5, 0.5), (-1.0, 1.5, 0.5)]
        ch = {"rarm.swing": (9, 0), "rarm.raise": (9, 1.0)}
        _wave_layer(a, t0 + 2 * F, t1, segs, ch, bounce=0.1, ramp_fr=1.0)
        return t1
    if kind == "tantrum":
        pose(a, t0, {"arms.raise": (-60, -60), "arms.swing": (170, 170), "arms.twist": (0, 0), "head.nod": -12},
             dip=False)
        half = P["tantrum_period_fr"] * F / 2
        tt, i = t0 + F, 0
        while tt + half <= t1 + 1e-6:
            s = 1 if i % 2 == 0 else -1
            a.move(tt, 2.5 * F, {"torso.roll": 15 * s, "head.tilt": -8 * s}, ease="smooth")
            a.move(tt + F, 2 * F, {"larm.raise": -60 - 15 * s, "rarm.raise": -60 + 15 * s}, ease="smooth")
            leg = "lleg" if s > 0 else "rleg"
            a.move(tt + 2 * F, 1.5 * F, {leg + ".swing": 35}, ease="out")
            a.move(tt + 3.5 * F, 2 * F, {leg + ".swing": 0}, ease="smooth")
            tt += half
            i += 1
        a.move(tt, 2 * F, {"torso.roll": 0, "head.tilt": 0})
        return t1
    raise ValueError(kind)
