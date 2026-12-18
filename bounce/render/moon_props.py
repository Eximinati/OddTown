"""Props for the Moon Duty story (original procedural geometry), registered into proplib.
Every builder fills a proplib.Kit: parts hang from k.root, base at z = 0, front facing +y, 1 unit = 1 stud.
Sizes live in core/propinfo.py.
"""
import math


def long_brush(k):
    """A long cleaning brush: a grey handle, an orange collar and a wide bristle head on the ground."""
    k.cyl(0.14, 5.0, (0, 0, 2.6), "#7c5a3a", sides=12, bevel=0.02)            # handle, base at 0.1
    k.cyl(0.22, 0.5, (0, 0, 5.2), "#f97316", sides=14, bevel=0.03)            # orange collar
    k.box((2.2, 0.7, 0.6), (0, 0, 0.5), "#e5e7eb", bevel=0.12)                # bristle head
    for i in range(-3, 4):
        k.box((0.14, 0.7, 0.3), (i * 0.3, 0, 0.12), "#9ca3af", bevel=0.02)   # bristles


def blue_pendant(k):
    """A blue crystal pendant on a copper chain. Held up in the fist; the gem glows."""
    k.torus(0.45, 0.07, (0, 0, 1.5), "#b87333", rot=(90, 0, 0), seg=24, ring=8)   # chain loop
    k.box((0.5, 0.25, 0.7), (0, 0, 0.9), "#b87333", bevel=0.05)                  # copper setting
    k.sphere(0.32, (0, 0, 0.35), "#38bdf8", scale=(1.0, 0.6, 1.2), rough=0.2, emit=1.5)  # crystal


def calendar(k):
    """A wall calendar: a white board with a grid of days and one ringed date."""
    k.box((2.6, 0.12, 3.2), (0, 0, 1.6), "#f8fafc", bevel=0.04)               # board, base at 0
    k.box((2.2, 0.08, 0.5), (0, -0.02, 2.8), "#dc2626", bevel=0.02)            # red month strip
    for r in range(4):
        for c in range(5):
            x = -0.9 + c * 0.45
            z = 0.5 + r * 0.45
            color = "#fde68a" if (r, c) == (2, 3) else "#e2e8f0"                  # the ringed date
            k.box((0.34, 0.06, 0.34), (x, -0.06, z), color, bevel=0.01)


def small_ship(k):
    """A small round ship for the Moon rim: a body, two fins, a window ring and a glowing porthole."""
    k.sphere(2.6, (0, 0, 3.0), "#e5e7eb", scale=(1.0, 1.0, 0.7), rough=0.4)   # body
    k.cyl(2.2, 0.6, (0, 0, 0.3), "#475569", sides=24, bevel=0.05)              # landing base
    for sx in (-1, 1):
        k.box((0.3, 2.0, 2.2), (sx * 2.6, 0, 2.2), "#f97316", rot=(0, 0, sx * 18), bevel=0.06)   # fins
    k.torus(1.2, 0.12, (0, -2.4, 3.4), "#334155", rot=(90, 0, 0), seg=20, ring=6)          # window ring
    k.sphere(0.7, (0, -2.5, 3.4), "#67e8f9", scale=(1.0, 0.4, 1.0), rough=0.2, emit=1.4)  # porthole


def pip(k):
    """Pip, the ladybug, two feet tall: a red domed shell with seven black dots, a black head, glowing antennae
    and six short legs. It has no mouth; it moves with path keys (flies, lands on Ilan's shoulder)."""
    k.sphere(1.0, (0, 0, 1.2), "#dc2626", scale=(1.0, 1.1, 0.75), rough=0.35)          # shell
    k.box((0.16, 1.8, 0.06), (0, 0, 2.02), "#111827", bevel=0.02)                        # shell split line
    dots = ((-0.5, 0.35), (0.5, 0.35), (-0.35, -0.4), (0.35, -0.4), (0.0, 0.0), (-0.7, -0.05), (0.7, -0.05))
    for dx, dy in dots:                                                                  # on the curved shell
        z = 1.2 + 0.72 * math.sqrt(max(0.0, 1.0 - dx * dx - dy * dy))
        k.sphere(0.2, (dx * 0.95, dy * 1.0, z), "#111827", scale=(1.0, 1.0, 0.5), rough=0.5)
    k.sphere(0.5, (0, 1.05, 1.1), "#111827", rough=0.4)                                  # head
    for sx in (-1, 1):
        k.cyl(0.04, 1.1, (sx * 0.28, 1.15, 1.4), "#111827", rot=(-35 * sx, 0, 0), sides=6)  # antenna stalk
        k.sphere(0.08, (sx * 0.4, 1.4, 2.3), "#fde047", rough=0.2, emit=1.2)            # glowing tip
        for i, y in enumerate((-0.3, 0.1, 0.5)):
            k.cyl(0.05, 0.5, (sx * 0.8, y, 0.1), "#111827", rot=(0, sx * 35, 0), sides=6)  # legs
    k.sphere(0.25, (0, 0, 0.95), "#7f1d1d", scale=(1.0, 1.3, 0.6), rough=0.6)            # body under shell


BUILDERS = {f.__name__: f for f in (long_brush, blue_pendant, calendar, small_ship, pip)}
