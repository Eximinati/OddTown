"""classroom: a modern stylized school classroom (saved set; metadata in classroom.json).

Layout (studs, actors near origin, default camera on +y looking toward -y):
  - Front wall (y = -12): large framed dark-green slate blackboard centered at x=0, z=5.8 (with chalk ledge,
    chalk sticks, eraser), wall clock above at z=9.65, flanking cork bulletin boards and classroom posters.
  - Teacher's desk at (-11.5, -9.2) facing +y; hero student desk at (5.8, -5.8, top z=2.6) for props like
    pizza_box; side student desks at x = +-12.5 so the central acting & camera zone [-10..10, -4..11] stays
    completely unobstructed for every shot angle.
  - Left wall (x = -16): tall sunlit windows + low bookcase; Right wall (x = +16): Room 204 doorway + storage.
  - Indoor set: all 4 walls and ceiling are cutaways so every camera angle sees cleanly into the room.
"""
import math
import random

import sets as S
import sets_school as K
from sets import Batch, mat, emit_mat, plane, cutaway, occluder


X0, X1, Y0, Y1, H = -16.0, 16.0, -12.0, 12.0, 11.5


def _desk(B, x, y, yaw_deg=0.0, top_c="#d6b384", leg_c="#334155", chair_c="#2b7a8c", with_chair=True):
    """Modern student desk (top 3.0 x 2.0 at z=2.6) + optional molded chair behind it (+y side)."""
    rad = math.radians(yaw_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    def pt(lx, ly):
        return (x + lx * ca - ly * sa, y + lx * sa + ly * ca)

    dx, dy = pt(0.0, 0.0)
    B.box((dx, dy, 2.5), (3.0, 2.0, 0.2), top_c)
    for lx in (-1.3, 1.3):
        for ly in (-0.8, 0.8):
            px, py = pt(lx, ly)
            B.box((px, py, 1.2), (0.16, 0.16, 2.4), leg_c)
    B.box((dx, dy, 1.95), (2.5, 1.4, 0.12), leg_c)
    if with_chair:
        cx, cy = pt(0.0, 1.45)
        B.box((cx, cy, 1.45), (1.7, 1.5, 0.18), chair_c)
        for lx in (-0.7, 0.7):
            for ly in (0.85, 2.1):
                px, py = pt(lx, ly)
                B.box((px, py, 0.72), (0.14, 0.14, 1.44), leg_c)
        bx, by = pt(0.0, 2.15)
        B.box((bx, by, 2.3), (1.7, 0.18, 1.55), chair_c)


def build(rng, lk):
    rng = random.Random(204)
    lights = lk.get("lights", 1.0)
    night = bool(lk.get("night"))

    floor = K.checker_mat("cr_floor", "#e8dfd1", "#ddd2c0", 3.2, rough=0.22)
    plane("cr_floor", X0 - 30, Y0 - 30, X1 + 30, Y1 + 30, 0.0, floor)

    wall_up = mat("cr_wall_up", "#f3efe6", 0.78)
    wall_low = mat("cr_wall_low", "#3d6b82", 0.6)
    trim = mat("cr_trim", "#ffffff", 0.45)
    dark = mat("cr_dark", "#1e293b", 0.55)
    wood_frame = mat("cr_frame", "#8c5c32", 0.55)
    slate = mat("cr_board", "#1a332b", 0.85)
    cork = mat("cr_cork", "#c99155", 0.85)
    sky = emit_mat("cr_win", "#d4ecff", 1.8 if not night else 0.25)
    metal = mat("cr_metal", "#cbd5e1", 0.28)
    chalk_w = emit_mat("cr_chalk_w", "#f8fafc", 0.15)
    chalk_y = emit_mat("cr_chalk_y", "#fde047", 0.15)
    desk_top = mat("cr_desk_top", "#d6b384", 0.5)
    steel = mat("cr_steel", "#334155", 0.4)
    chair_m = mat("cr_chair", "#2b7a8c", 0.45)
    pcols = [mat("cr_post_%d" % i, c, 0.6) for i, c in enumerate(("#f59e0b", "#38bdf8", "#fb7185", "#4ade80", "#ffffff"))]

    def wall_group(name, center, size, p, n, extra=None):
        B = Batch(name)
        cx, cy = center
        B.box((cx, cy, 1.8), (size[0], size[1], 3.6), wall_low)
        B.box((cx, cy, 3.6 + (H - 3.6) / 2), (size[0], size[1], H - 3.6), wall_up)
        B.box((cx + n[0] * 0.26, cy + n[1] * 0.26, 3.6),
              (size[0] if abs(n[1]) > 0.5 else 0.14, size[1] if abs(n[0]) > 0.5 else 0.14, 0.25), trim)
        B.box((cx + n[0] * 0.26, cy + n[1] * 0.26, 0.2),
              (size[0] if abs(n[1]) > 0.5 else 0.12, size[1] if abs(n[0]) > 0.5 else 0.12, 0.4), dark)
        if extra:
            extra(B)
        cutaway(B.build(), p, n)

    def back_wall(B):
        # Centerpiece Blackboard (y = Y0 + 0.25)
        B.box((0.0, Y0 + 0.18, 5.8), (15.0, 0.24, 5.8), wood_frame)
        B.box((0.0, Y0 + 0.30, 5.8), (14.2, 0.08, 5.0), slate)
        # Chalk tray + chalk sticks + eraser
        B.box((0.0, Y0 + 0.52, 2.95), (14.6, 0.48, 0.22), wood_frame)
        B.box((-2.2, Y0 + 0.55, 3.12), (0.65, 0.12, 0.12), chalk_w)
        B.box((-1.2, Y0 + 0.55, 3.12), (0.55, 0.12, 0.12), chalk_y)
        B.box((2.4, Y0 + 0.56, 3.18), (0.95, 0.3, 0.24), dark)
        # Clean vertical Wall Clock above blackboard (bezel + white dial + minute/second hands)
        B.box((0.0, Y0 + 0.16, 9.65), (2.1, 0.14, 2.1), dark)
        B.box((0.0, Y0 + 0.25, 9.65), (1.72, 0.10, 1.72), mat("cr_clk_face", "#ffffff", 0.4))
        B.box((0.0, Y0 + 0.32, 9.95), (0.09, 0.06, 0.62), dark)
        B.box((0.28, Y0 + 0.32, 9.65), (0.54, 0.06, 0.09), mat("cr_clk_red", "#ef4444", 0.4))
        # Flanking corkboards with notes
        for sx in (-1, 1):
            bx = sx * 11.4
            B.box((bx, Y0 + 0.14, 6.2), (5.2, 0.16, 3.8), wood_frame)
            B.box((bx, Y0 + 0.23, 6.2), (4.8, 0.08, 3.4), cork)
            for k in range(6):
                B.box((bx + rng.uniform(-1.7, 1.7), Y0 + 0.29, 6.2 + rng.uniform(-1.0, 1.0)),
                      (0.85, 0.04, 1.0), rng.choice(pcols))
        B.box((-11.4, Y0 + 0.18, 9.2), (3.4, 0.14, 1.1), mat("cr_banner", "#253348", 0.5))

    def left_wall(B):
        for wy in (-4.8, 4.8):
            B.box((X0 + 0.18, wy, 6.4), (0.28, 6.8, 4.8), trim)
            B.box((X0 + 0.24, wy, 6.4), (0.12, 6.2, 4.2), sky)
            B.box((X0 + 0.30, wy, 6.4), (0.08, 0.16, 4.2), trim)
            B.box((X0 + 0.30, wy, 6.4), (0.08, 6.2, 0.16), trim)
        B.box((X0 + 0.9, 0.0, 1.6), (1.6, 10.5, 3.2), wood_frame)
        for sz in (1.0, 2.2):
            B.box((X0 + 1.0, 0.0, sz), (1.4, 10.0, 0.14), desk_top)
            for k in range(8):
                bx = -4.2 + k * 1.2
                B.box((X0 + 1.1, bx, sz + 0.45), (0.7, 0.35, 0.8), rng.choice(pcols))

    def right_wall(B):
        B.box((X1 - 0.15, -6.2, 4.5), (0.24, 5.2, 9.0), trim)
        B.box((X1 - 0.24, -6.2, 4.25), (0.18, 4.2, 8.5), wood_frame)
        B.box((X1 - 0.34, -5.6, 6.2), (0.06, 1.2, 2.4), sky)
        B.box((X1 - 0.40, -7.6, 4.1), (0.2, 0.5, 0.18), metal)
        B.box((X1 - 1.1, 4.5, 3.8), (2.0, 6.5, 7.6), mat("cr_cab", "#475569", 0.55))
        B.box((X1 - 2.12, 4.5, 3.8), (0.08, 0.12, 7.4), dark)
        K.posters(B, rng, -2.0, 1.0, X1 - 0.1, 5.0, 9.5, -1, pcols, every=(4, 5))

    def front_wall(B):
        B.box((0.0, Y1 - 0.15, 6.2), (9.0, 0.18, 4.0), wood_frame)
        B.box((0.0, Y1 - 0.24, 6.2), (8.4, 0.08, 3.5), cork)
        B.box((0.0, Y1 - 0.24, 9.6), (2.4, 0.18, 0.85), emit_mat("cr_exit", "#ef4444", 2.5))

    wall_group("cr_back", (0.0, Y0 - 0.25), (X1 - X0, 0.5), (0.0, Y0, 0.0), (0.0, 1.0, 0.0), back_wall)
    wall_group("cr_front", (0.0, Y1 + 0.25), (X1 - X0, 0.5), (0.0, Y1, 0.0), (0.0, -1.0, 0.0), front_wall)
    wall_group("cr_left", (X0 - 0.25, 0.0), (0.5, Y1 - Y0), (X0 + 1.8, 0.0, 0.0), (1.0, 0.0, 0.0), left_wall)
    wall_group("cr_right", (X1 + 0.25, 0.0), (0.5, Y1 - Y0), (X1 - 2.2, 0.0, 0.0), (-1.0, 0.0, 0.0), right_wall)

    # Teacher desk (front-left) + side student desks (leaving central camera zone x in [-10..10], y in [-4..11] free!)
    F = Batch("cr_furniture")
    F.box((-11.5, -9.2, 2.75), (5.5, 2.6, 0.25), wood_frame)
    F.box((-11.5, -9.2, 1.35), (5.1, 2.2, 2.5), mat("cr_tdesk", "#644123", 0.6))
    F.box((-13.0, -9.2, 3.15), (0.45, 0.45, 0.55), mat("cr_cup", "#488f9d", 0.4))
    for (dx, dy) in ((-12.2, -1.5), (-12.2, 4.5), (12.2, 0.5), (12.2, 6.0)):
        _desk(F, dx, dy, yaw_deg=0.0, top_c=desk_top, leg_c=steel, chair_c=chair_m, with_chair=True)
    F.build()

    # Hero student desk at (8.0, -4.8) registered as occluder so it hides cleanly if ever behind the lens
    HDesk = Batch("cr_hero_desk")
    _desk(HDesk, 8.0, -4.8, yaw_deg=0.0, top_c=desk_top, leg_c=steel, chair_c=chair_m, with_chair=False)
    occluder(HDesk.build())

    # Ceiling + recessed LED lighting grid
    C = Batch("cr_ceiling")
    C.box((0.0, 0.0, H + 0.2), (X1 - X0 + 60, Y1 - Y0 + 60, 0.4), mat("cr_ceil", "#f1f5f9", 0.85))
    panel = emit_mat("cr_panel", "#fffcf5", 3.2 * lights if lights > 0.2 else 0.3)
    for px in (-8.5, 0.0, 8.5):
        for py in (-5.5, 3.5):
            C.box((px, py, H - 0.06), (5.5, 2.2, 0.1), panel)
    cutaway(C.build(shadows=False), (0.0, 0.0, H), (0.0, 0.0, -1.0))

    for px in (-8.5, 0.0, 8.5):
        for py in (-5.5, 3.5):
            K.area_light((px, py, H - 0.3), (5.5, 2.2), 750.0 * lights, "#fff7ea", shadow=(px == 0.0 and py == -5.5))
    K.area_light((X0 + 1.5, 0.0, 6.4), (10.0, 4.0), 420.0 * lights, "#d8eeff", shadow=False,
                 rot=(0.0, math.radians(-90), 0.0))
