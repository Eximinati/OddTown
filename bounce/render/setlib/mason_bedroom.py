"""Mason's Bedroom: warm oak gaming desk, monitor, bed, window with cream curtains, bookshelf, and woven rug."""
import set_kit


def build(rng, lk):
    s = set_kit.Set("mason_room", rng)

    # Plank floor
    for i in range(16):
        s.box((-7.5 + i, 0.0, -0.06), (0.95, 14.0, 0.1), rng.choice(("#A9744A", "#B78255", "#9C6A43")))

    # Walls
    s.box((0.0, -5.8, 4.5), (16.0, 0.5, 9.0), "#E6D7C3")
    for side in (-1, 1):
        s.box((side * 7.8, 0.0, 4.5), (0.5, 14.0, 9.0), "#DDD0BE")

    # Woven grey-blue rug
    s.box((0.0, -0.5, 0.02), (6.4, 5.2, 0.04), "#64748B")

    # Oak gaming desk (front center)
    s.box((0.0, -3.0, 1.85), (4.4, 1.5, 0.16), "#9A6842")
    for lx in (-1.9, 1.9):
        s.box((lx, -3.0, 0.9), (0.18, 1.3, 1.8), "#6E4A33")
    # Mousepad + keyboard + monitor
    s.box((0.0, -2.85, 1.95), (2.2, 0.75, 0.03), "#1E293B")
    s.box((-0.2, -2.8, 1.99), (1.1, 0.38, 0.05), "#334155")
    s.box((0.0, -3.35, 2.75), (1.9, 0.1, 1.1), "#1E293B")
    s.lit((0.0, -3.28, 2.75), (1.75, 0.04, 0.96), "#60A5FA", 0.9)

    # Window on right wall
    s.lit((7.45, -0.5, 4.2), (0.1, 3.2, 2.8), "#BAE6FD", 0.9)
    for cz in (-2.2, 1.2):
        s.box((7.35, cz, 4.2), (0.2, 0.65, 3.2), "#F1E9DA")

    # Bed (back right)
    s.box((4.4, 3.4, 0.55), (3.4, 4.6, 0.9), "#7A4F35")
    s.box((4.4, 3.4, 1.15), (3.1, 4.2, 0.45), "#1E3A5F")
    s.box((4.4, 5.0, 1.48), (2.2, 0.75, 0.25), "#F8FAFC")

    # Bookshelf (back left)
    s.box((-5.2, 4.2, 2.4), (2.4, 0.85, 4.8), "#8A5A38")
    for bz in (1.2, 2.4, 3.6):
        s.box((-5.2, 4.15, bz), (2.2, 0.78, 0.1), "#6E4A33")

    s.point((0.0, -1.5, 6.2), "#FDE68A", 350.0, 2.0)
    s.build()
