"""World-space targeting for the rigid R6 shoulder and neck. Angles are degrees."""
import math

try:
    import anim
except ModuleNotFoundError:
    from bounce.core import anim

ARM_LIMITS = {"swing": (0., 180.), "twist": (-115., 35.), "raise": (-75., 90.)}
HEAD_TURN, HEAD_NOD, TORSO_LEAD = 45., 25., 18.
PART = {"l": "Left Arm", "r": "Right Arm"}
EPS = 1e-8


def _clamp(value, low, high):
    return max(low, min(high, value))


def _wrap(angle):
    return (angle + 180) % 360 - 180


def _sub(first, second):
    return tuple(a - b for a, b in zip(first, second))


def _turn(ray):
    return math.degrees(math.atan2(-ray[0], ray[1]))


def _frame(actor, t, target, torso_twist=None):
    world = actor.world(t)
    torso = world["eul"]["Torso"]
    if torso_twist is not None:
        new_yaw = math.radians(torso_twist)
        lx, ly, lz = world["loc"]
        x, y = (world["pose"]["root." + axis] for axis in ("x", "y"))
        dx, dy, _ = anim.mat_vec(anim.euler_matrix((0., 0., new_yaw - torso[2])), (lx - x, ly - y, 0.))
        world["loc"] = (x + dx, y + dy, lz)
        torso = (*torso[:2], new_yaw)
    yaw = anim.euler_matrix((0., 0., world["yaw"]))
    rotation = anim.mat_mul(yaw, anim.joint_matrix("Torso", torso))
    origin = (*world["loc"][:2], world["loc"][2] + anim.TORSO_H)
    return world, anim.mat_vec(tuple(zip(*rotation)), _sub(target, origin))


def _hand(side):
    _, half, centre = anim.PARTS[PART[side]]
    return (*centre[:2], centre[2] - half[2])


def _axis(pose, side):
    part = PART[side]
    return anim.mat_vec(anim.joint_matrix(part, anim.joint_eulers(pose)[part]), _hand(side))


def _error(axis, ray):
    norm = math.hypot(*axis) * math.hypot(*ray)
    if norm < EPS:
        return 180.
    return math.degrees(math.acos(_clamp(sum(a * b for a, b in zip(axis, ray)) / norm, -1., 1.)))


def _arm(pose, side, ray):
    """Undo raise first, then solve elevation and azimuth of the offset hand tip.

    The forward component is invariant under raise. Test zero raise and the
    boundaries where the unraised lateral component reaches a swing or twist stop.
    """
    sign = 1 if side == "r" else -1
    rest_side, _, rest_down = _hand(side)
    length = math.hypot(rest_side, rest_down)
    forward_ray = (sign * ray[0], max(0., ray[1]), ray[2])
    norm = math.hypot(*forward_ray)
    if norm < EPS:
        forward_ray, norm = (1., 0., 0.), 1.
    x, y, z = (v * length / norm for v in forward_ray)
    radius = math.hypot(x, z)
    low, high = ARM_LIMITS["raise"]
    raises = {0., low, high}
    if radius > EPS:
        phase = math.degrees(math.atan2(z, x))
        lateral = []
        if y <= abs(rest_side):
            at_vertical = math.sqrt(rest_side ** 2 - y ** 2)
            lateral.extend((at_vertical, -at_vertical))
        for twist in map(math.radians, ARM_LIMITS["twist"]):
            lateral.append((abs(rest_side) - y * math.sin(twist)) / math.cos(twist))
        for value in lateral:
            if abs(value) <= radius + EPS:
                offset = math.degrees(math.acos(_clamp(value / radius, -1., 1.)))
                raises.update(_clamp(_wrap(phase + branch * offset), low, high) for branch in (-1, 1))

    best = None
    desired = (sign * forward_ray[0], *forward_ray[1:])
    for raise_ in sorted(raises, key=lambda angle: (abs(angle), angle)):
        sin, cos = math.sin(math.radians(raise_)), math.cos(math.radians(raise_))
        pre_x, pre_z = cos * x + sin * z, cos * z - sin * x
        swing = math.acos(_clamp(pre_z / rest_down, -1., 1.))
        twist = _wrap(math.degrees(math.atan2(abs(rest_side), -rest_down * math.sin(swing)) - math.atan2(pre_x, y)))
        channels = {side + "arm." + key: _clamp(angle, *ARM_LIMITS[key])
                    for key, angle in (("swing", math.degrees(swing)), ("twist", twist), ("raise", raise_))}
        error = _error(_axis(pose | channels, side), desired)
        if error < 1e-4:
            return channels, error
        if best is None or error < best[1]:
            best = channels, error
    return best


def _gaze(turn, nod):
    if max(abs(turn), abs(nod)) < 3.:
        return "center"
    if abs(turn) >= abs(nod):
        return "left" if turn > 0 else "right"
    return "down" if nod > 0 else "up"


def _head(pose, local):
    neck, _, centre = anim.PARTS["Head"]
    ray = _sub(local, neck)
    forward = math.hypot(*ray[:2])
    distance = math.hypot(forward, ray[2])
    turn = _turn(ray) if forward > EPS else pose["head.turn"]
    nod = (math.degrees(math.asin(_clamp(centre[2] / distance, -1., 1.)) - math.atan2(ray[2], forward))
           if distance > EPS else pose["head.nod"])
    turn_key = _clamp(turn, -HEAD_TURN, HEAD_TURN)
    nod_key = _clamp(nod, -HEAD_NOD, HEAD_NOD)
    return {"head.turn": turn_key, "head.nod": nod_key, "gaze": _gaze(_wrap(turn - turn_key), nod - nod_key),
            "entry_gaze": _gaze(_wrap(turn - pose["head.turn"]), nod - pose["head.nod"])}


def aim_head(actor, t, target_xyz, *, torso_twist=None):
    """Absolute head keys and picture-space gaze before and after the turn."""
    world, local = _frame(actor, t, target_xyz, torso_twist)
    return _head(world["pose"], local)


def solve_point(actor, t, target_xyz, side=None, bias=0.05, *, torso_twist=None):
    """Aim from the sampled stance. `bias` is a right-arm tie tolerance in studs.

    `channels` and head keys are for the sampled/overridden torso, not the suggested
    `torso_lead` (an absolute twist key). Re-solve if using that key. A nonzero
    `body_turn` recommends a root yaw delta for staging an unreachable point.
    """
    if side not in (None, "l", "r"):
        raise ValueError("side must be 'l', 'r' or None")
    world, local = _frame(actor, t, target_xyz, torso_twist)
    pose = world["pose"]
    rays = {arm: _sub(local, anim.PARTS[part][0]) for arm, part in PART.items()}
    current = pose["torso.twist"] if torso_twist is None else torso_twist

    def solve(arm):
        ray = rays[arm]
        channels, error = _arm(pose, arm, ray)
        return channels, error < 1e-4 and ray[1] >= -EPS and math.hypot(*ray) > EPS

    if side is None:
        side = "l" if math.hypot(*rays["l"]) + bias < math.hypot(*rays["r"]) else "r"
        channels, reachable = solve(side)
        if not reachable:
            other = "l" if side == "r" else "r"
            alternative, can_reach = solve(other)
            if can_reach:
                side, channels, reachable = other, alternative, True
    else:
        channels, reachable = solve(side)

    root_ray = _sub(target_xyz, world["loc"])
    heading = _wrap(_turn(root_ray) - math.degrees(world["yaw"]) - current) if math.hypot(*root_ray[:2]) > EPS else 0.
    lead = current + _clamp(heading * .3, -TORSO_LEAD, TORSO_LEAD)
    return dict(side=side, channels=channels, reachable=reachable, torso_lead=lead,
                body_turn=0. if reachable else heading, **_head(pose, local))


def pointing_error_deg(actor, t, target_xyz, result, *, torso_twist=None):
    """Forward-kinematics error at the shoulder, in degrees (180 for a zero ray)."""
    world, local = _frame(actor, t, target_xyz, torso_twist)
    side = result["side"]
    ray = _sub(local, anim.PARTS[PART[side]][0])
    return _error(_axis(world["pose"] | result["channels"], side), ray)
