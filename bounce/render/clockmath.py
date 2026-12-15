"""Pure clock geometry for the classroom wall clock (no Blender needed, so tests can check it).

The clock hangs on the teaching wall at -Y and faces +Y; the viewer looks along -Y, so the viewer's RIGHT is world -X.
A hand is a box whose tip points along local +Z (blender/school_props.py `clock`). Rotating it by `rotation_euler.y = r`
sends the tip to world (sin r, cos r) in (x, z). So a hand that must lie `a` degrees CLOCKWISE from 12 as the viewer sees it
needs r = -a. (Before this module the effect code set r = +a, which drew every hand mirrored: 3:06 read as 9:54.)
The numerals are placed at x = -R sin(a), z = R cos(a), the same convention.
"""
import math


def hand_angles(hour, minute):
    """(hour hand, minute hand) in degrees clockwise from 12 as the viewer sees them."""
    return (hour % 12) * 30.0 + minute * 0.5, minute * 6.0


def rewind_angles(fr_h, fr_m, to_h, to_m, turns, u):
    """(hour, minute) clockwise degrees part-way (u = 0..1) through a move from H:MM to H:MM.
    The move takes the SHORTEST way round the 12-hour dial (12:02 -> 11:58 is 4 minutes back, not 716 forward); the minute hand
    then makes `turns` extra backward turns (a whole number, 0 or more). The hour hand is NOT dragged along by those turns
    (dragging it 30 degrees per turn landed on 2:07 instead of 3:07). At u = 1 both hands are exactly on the target."""
    if turns < 0 or turns != int(turns):
        raise ValueError("clock turns must be a whole number of extra turns, 0 or more (got %r)" % (turns,))
    a = (fr_h % 12) * 60 + fr_m
    b = (to_h % 12) * 60 + to_m
    delta = ((b - a + 360) % 720) - 360                      # signed minutes, -360 .. +359
    h0, m0 = hand_angles(fr_h, fr_m)
    return h0 + delta * 0.5 * u, m0 + delta * 6.0 * u - 360.0 * turns * u


def blender_y_deg(clockwise_deg):
    """`rotation_euler.y` (degrees) that puts a hand `clockwise_deg` clockwise from 12 in the viewer's picture."""
    return -clockwise_deg


def tip_xz(rotation_y_deg, length=1.0):
    """World (x, z) offset of the hand tip for a given rotation_euler.y."""
    r = math.radians(rotation_y_deg)
    return (length * math.sin(r), length * math.cos(r))


def viewer_clock_position(clockwise_deg):
    """Where a mark `clockwise_deg` clockwise from 12 sits in the picture: (right, up), unit length."""
    a = math.radians(clockwise_deg)
    return (math.sin(a), math.cos(a))


def tip_in_picture(rotation_y_deg):
    """(right, up) of the hand tip in the viewer's picture for a given rotation_euler.y (right = -world x)."""
    x, z = tip_xz(rotation_y_deg)
    return (-x, z)


def read_time(hour_rot_y_deg, minute_rot_y_deg):
    """What time the picture shows for two rotation_euler.y values -> (hour, minute) as the viewer reads the dial."""
    def clockwise(rot):
        right, up = tip_in_picture(rot)
        return math.degrees(math.atan2(right, up)) % 360.0
    m = clockwise(minute_rot_y_deg) / 6.0
    h_deg = clockwise(hour_rot_y_deg)
    h = int(round((h_deg - m * 0.5) / 30.0)) % 12
    return (h or 12), m
