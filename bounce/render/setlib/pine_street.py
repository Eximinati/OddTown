"""Pine Street at early evening: crooked timber houses with painted shutters, seven lamp posts, a fountain,
a garden wall with a cat, a tall leaning pine and a big pale moon. Original geometry. Lamp eight is a prop (it swings)."""
import set_kit

WALLS = ("#E9C9A0", "#D9A98A", "#C9D1B5", "#F2D7B8", "#EBD8B0", "#CFE0D4")
SHUTTERS = ("#C9942B", "#A8452F", "#6F8F5E", "#7A5578")
LAMPS = ((6.8, 7.0), (6.8, -9.0), (6.8, -17.0), (-7.8, 7.0), (-7.8, -9.0), (-7.8, -17.0), (-7.8, -23.0))


TRIM, STONE = "#F6F0E2", "#A9A39B"
ROOFS = ("#C2573F", "#3F7FB8", "#4F8A6B", "#D69A3A")


def window(s, face, side, y, z, i):
    """A bright pane in a white frame with a sill, two shutters and a flower box."""
    s.box((face - side * 0.08, y, z), (0.12, 1.9, 2.3), TRIM)
    s.lit((face - side * 0.16, y, z), (0.08, 1.45, 1.85), "#F6D48A", 0.8)
    s.box((face - side * 0.2, y, z), (0.06, 0.12, 1.85), TRIM)
    s.box((face - side * 0.2, y, z), (0.06, 1.45, 0.12), TRIM)
    for e in (-1, 1):
        s.box((face - side * 0.2, y + e * 1.25, z), (0.12, 0.62, 2.2), SHUTTERS[i % len(SHUTTERS)])
    s.box((face - side * 0.5, y, z - 1.25), (0.5, 2.3, 0.2), TRIM)
    s.box((face - side * 0.6, y, z - 1.5), (0.55, 1.9, 0.42), "#7A4F35")
    for k in (-0.6, 0.0, 0.6):
        s.ball((face - side * 0.6, y + k, z - 1.2), (0.3, 0.3, 0.3), "#E86C8C" if (i + k > 0.1) else "#F2C94C")


def house(s, side, y, i):
    """side +1 = picture left. The front faces the street. Smooth plastic walls, a pitched roof, framed windows."""
    x = side * 13.0
    h = 9.5 + (i % 3) * 1.6
    s.box((x, y, h / 2), (5.0, 6.6, h), WALLS[(i + (side < 0) * 3) % len(WALLS)])
    face = x - side * 2.55
    s.box((face + side * 0.05, y, 0.7), (0.3, 6.8, 1.4), STONE)                          # stone base
    for dy in (-3.3, 3.3):
        s.box((face, y + dy, h / 2), (0.3, 0.35, h), TRIM)                              # corner posts
    s.box((face, y, h * 0.52), (0.3, 6.9, 0.3), TRIM)                                    # floor band
    for dy, z in ((-1.7, 7.0), (1.7, 7.0), (1.7, 3.2)):
        window(s, face, side, y + dy, z, i)
    s.box((face - side * 0.15, y - 1.7, 2.0), (0.3, 2.3, 4.0), TRIM)                     # door, frame then panel
    s.box((face - side * 0.28, y - 1.7, 1.9), (0.15, 1.8, 3.6), "#3F6E8C" if i % 2 else "#A65F3A")
    s.ball((face - side * 0.42, y - 1.0, 1.9), (0.13, 0.13, 0.13), "#E9C46A")
    s.box((face - side * 0.7, y - 1.7, 0.1), (1.4, 2.6, 0.2), "#C9C2B6")                 # doorstep
    s.gable((x, y, h), (6.6, 8.2, 3.6), ROOFS[(i + (side < 0)) % len(ROOFS)])
    s.box((x - side * 3.2, y, h + 0.12), (0.5, 8.4, 0.3), TRIM)                          # eave board
    s.box((x + side * 0.8, y + 1.8, h + 3.3), (1.0, 1.0, 2.6), "#B5654A")                # chimney
    s.box((x + side * 0.8, y + 1.8, h + 4.7), (1.3, 1.3, 0.3), "#8A4A38")


def lamp(s, x, y):
    s.cyl((x, y, 0.0), 0.5, 0.4, "#2B2B30")
    s.cyl((x, y, 0.0), 0.2, 6.2, "#2B2B30")
    inward = -1.0 if x > 0 else 1.0
    s.tube([(x, y, 6.2), (x + inward * 0.5, y, 6.75), (x + inward * 1.2, y, 6.45)], 0.11, "#2B2B30")
    lx = x + inward * 1.2
    s.lit((lx, y, 5.6), (0.55, 0.55, 0.8), "#FFC266", 1.15)
    s.box((lx, y, 6.1), (0.95, 0.95, 0.2), "#2B2B30")
    s.box((lx, y, 5.12), (0.8, 0.8, 0.16), "#2B2B30")
    s.point((lx, y + 0.3, 5.4), "#FFB45C", 110.0, 0.5)


def build(rng, lk):
    s = set_kit.Set("pstreet", rng)
    s.paving(("#D8CBB4", "#CDBFA8", "#E2D6C0"), "#9A8D78", size=1.9, x=(-11, 11), y=(-30, 16), rough=0.7, jitter=0.1)
    for sx in (-1, 1):                                                    # raised pavements with a pale curb
        s.box((sx * 10.2, -7.0, 0.1), (3.6, 50.0, 0.3), "#DDD6CA")
        s.box((sx * 8.3, -7.0, 0.14), (0.4, 50.0, 0.34), "#C2BAAE")
    for side in (1, -1):
        for i, y in enumerate((6.0, -1.5, -9.0, -16.5, -24.0)):
            house(s, side, y, i)
    for i, x in enumerate((-9.0, -2.5, 4.0, 10.5)):                       # houses closing the far end
        h = 7.5 + (i % 2) * 2.0
        s.box((x, -33.0, h / 2), (6.0, 4.0, h), WALLS[(i + 1) % len(WALLS)])
        s.gable((x, -33.0, h), (6.8, 5.0, 2.8), ROOFS[i % len(ROOFS)])
        s.lit((x, -30.9, 3.0), (1.2, 0.1, 1.6), "#F6D48A", 0.9)
    for x, y in LAMPS:
        lamp(s, x, y)
    s.cyl((2.5, -16.0, 0.0), 2.8, 1.2, "#B7B3BA", sides=24)               # fountain
    s.cyl((2.5, -16.0, 1.2), 2.4, 0.08, "#79B4C9", sides=24)
    s.cyl((2.5, -16.0, 1.2), 0.45, 2.2, "#B7B3BA")
    s.ball((2.5, -16.0, 3.7), (0.7, 0.5, 0.5), "#C9C5CC")
    s.cyl((-12.0, -28.0, 0.0), 1.0, 5.0, "#5A4030")                       # the leaning pine
    for n in range(7):
        s.cyl((-12.0 + n * 0.45, -28.0, 4.0 + n * 2.5), 5.0 - n * 0.6, 3.4, "#2F5D45", r2=0.2, sides=10)
    s.box((9.4, 3.0, 0.7), (1.0, 6.0, 1.4), "#8D8A86")                    # garden wall and ginger cat
    s.box((9.4, 3.0, 1.5), (1.15, 6.1, 0.2), "#6F8F5E")
    s.ball((9.4, 3.6, 1.95), (0.45, 0.7, 0.4), "#D9822B")
    s.ball((9.4, 4.3, 2.3), (0.36, 0.36, 0.34), "#D9822B")
    for e in (-1, 1):
        s.cyl((9.4 + e * 0.2, 4.35, 2.55), 0.13, 0.3, "#D9822B", r2=0.0)
    s.box((-10.3, -1.5, 3.9), (1.6, 3.4, 0.25), "#C0503C")               # baker's awning and baskets
    for dy in (-2.6, -0.4):
        s.cyl((-10.0, dy, 0.0), 0.6, 0.8, "#9A7143")
        s.ball((-10.0, dy, 1.0), (0.45, 0.45, 0.3), "#D9A45B")
    s.disc((-13.0, -60.0, 24.0), 7.5, s.glow("#FFF3D6", 0.95))           # the moon
    s.point((0.0, 10.0, 7.0), "#FFE2C4", 600.0, 3.0)                      # soft fill so faces read
    s.build()
