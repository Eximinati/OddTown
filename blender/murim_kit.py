"""Mountain-sect building pieces for the murim sets (original procedural geometry), on top of set_kit.Set:
tiled roofs with upturned eaves, a mountain gate, plum trees, lanterns, a stone terrace with a cliff edge.
The camera looks toward -Y, so "picture left" is +x.
"""
import math

import bmesh
import bpy

import hero_kit as K
import sets

WOOD, WOOD_DARK, ROOF, ROOF_EDGE, GOLD, STONE = "#A93B32", "#6E241F", "#2F4858", "#223543", "#E7B04E", "#BFB4AC"


def mesh(s, name, verts, faces, color, smooth=False, **kw):
    bm = bmesh.new()
    vs = [bm.verts.new((v[0] + s.dx, v[1], v[2])) for v in verts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    return K.obj(s.col, s.name + "_" + name, bm, s.mat(color, **kw), smooth=smooth)


def roof(s, x, y, z, w, d, h, color=ROOF, edge=ROOF_EDGE, ridge=GOLD, curl=0.6):
    """A hipped roof whose corners sweep upward. (x, y) centre, z = eave height, w x d the eaves, h the rise."""
    n, m = 12, 7
    for side in (1, -1):                                    # front slope, back slope
        rows = []
        for j in range(m + 1):
            v = j / m                                       # eave -> ridge
            half = w / 2 - (w / 2 - w * 0.22) * v
            row = []
            for i in range(n + 1):
                u = i / n * 2 - 1
                lift = curl * abs(u) ** 3 * (1 - v) ** 2
                row.append((x + u * half, y + side * (d / 2) * (1 - v) * (1 + 0.06 * abs(u) ** 3), z + h * v ** 1.35 + lift))
            rows.append(row)
        verts = [p for r in rows for p in r]
        faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(m) for i in range(n)]
        mesh(s, "roof", verts, faces, color, smooth=True, rough=0.45, spec=0.5)
        for i in range(0, n + 1):                           # tile ribs
            s.tube([(rows[j][i][0], rows[j][i][1], rows[j][i][2] + 0.05) for j in range(m + 1)], 0.055, edge, sides=5)
        s.tube([(p[0], p[1], p[2] - 0.02) for p in rows[0]], 0.13, edge, sides=8)
    for sx in (-1, 1):                                      # gable ends and hip ridges
        pts = []
        for j in range(m + 1):
            v = j / m
            half = w / 2 - (w / 2 - w * 0.22) * v
            pts.append((v, x + sx * half, (d / 2) * (1 - v) * 1.06, z + h * v ** 1.35 + curl * (1 - v) ** 2))
        verts = [(px, y + dd, pz) for _, px, dd, pz in pts] + [(px, y - dd, pz) for _, px, dd, pz in pts]
        faces = [(j, j + 1, m + 1 + j + 1, m + 1 + j) for j in range(m)]
        mesh(s, "gable", verts, faces, color, smooth=True, rough=0.5)
        for sy in (1, -1):
            s.tube([(px, y + sy * dd, pz + 0.08) for _, px, dd, pz in pts], 0.14, ridge, sides=8, rough=0.35, spec=0.6)
    s.tube([(x - w * 0.24, y, z + h + 0.1), (x + w * 0.24, y, z + h + 0.1)], 0.2, ridge, sides=8, rough=0.35, spec=0.6)
    for sx in (-1, 1):
        s.ball((x + sx * w * 0.25, y, z + h + 0.28), (0.24, 0.24, 0.34), ridge, rough=0.3)


def pillar(s, x, y, z0, z1, r=0.42, color=WOOD):
    s.cyl((x, y, z0), r * 1.45, 0.45, STONE, sides=12, rough=0.7)
    s.cyl((x, y, z0 + 0.45), r, z1 - z0 - 0.45, color, sides=14, rough=0.4, spec=0.5)
    for z in (z0 + 0.7, z1 - 0.55):
        s.cyl((x, y, z), r * 1.1, 0.18, GOLD, sides=14, rough=0.3, spec=0.6)


def gate(s, y, span=12.0, height=8.6, x=0.0):
    """The sect's mountain gate: four red pillars, painted beams, a plaque, three curled roofs."""
    for dx in (-span / 2, -span / 4 - 0.6, span / 4 + 0.6, span / 2):
        pillar(s, x + dx, y, 0.0, height if abs(dx) < span / 3 else height - 1.7)
    for z, w, c in ((height - 0.25, span * 0.72, WOOD_DARK), (height - 1.35, span * 0.66, WOOD), (height - 2.1, span + 1.2, WOOD_DARK)):
        s.box((x, y, z), (w, 0.55, 0.5), c, rough=0.4)
        for i in range(int(w / 1.1)):
            s.box((x - w / 2 + 0.7 + i * 1.1, y + 0.3, z), (0.32, 0.08, 0.3), GOLD, rough=0.35)
    s.box((x, y + 0.42, height - 1.3), (3.4, 0.14, 1.35), "#1E2B45", rough=0.4)
    s.box((x, y + 0.40, height - 1.3), (3.75, 0.1, 1.65), GOLD, rough=0.35)
    for i, gx in enumerate((-1.0, 0.0, 1.0)):               # three gold seals on the plaque
        s.tube([(x + gx - 0.28, y + 0.54, height - 0.95), (x + gx + 0.28, y + 0.54, height - 0.95)], 0.07, GOLD, sides=6)
        s.tube([(x + gx, y + 0.54, height - 0.95), (x + gx, y + 0.54, height - 1.7)], 0.07, GOLD, sides=6)
        s.tube([(x + gx - 0.3, y + 0.54, height - 1.35 - 0.12 * i), (x + gx + 0.3, y + 0.54, height - 1.35 - 0.12 * i)], 0.07, GOLD, sides=6)
    roof(s, x, y, height + 0.1, span * 0.74, 3.2, 1.9, curl=0.9)
    for sx in (-1, 1):
        roof(s, x + sx * (span / 2 - 0.3), y, height - 1.6, span * 0.34, 2.6, 1.3, curl=0.6)


def hall(s, x, y, width=11.0, height=5.0, tiers=2, z=0.0, tiles=ROOF, tile_edge=ROOF_EDGE):
    """A sect hall: stone plinth, red columns, paper windows that glow, stacked roofs."""
    s.box((x, y, z + 0.3), (width + 1.6, 4.6, 0.6), STONE)
    zz = z + 0.6
    w = width
    for t in range(tiers):
        h = height * (1.0 if t == 0 else 0.55)
        s.box((x, y - 0.8, zz + h / 2), (w - 0.8, 1.9, h), "#E9D9B8", rough=0.85)
        n = max(3, int(w / 2.4))
        for i in range(n + 1):
            px = x - w / 2 + i * w / n
            pillar(s, px, y + 0.4, zz, zz + h, r=0.24)
        for i in range(n):
            px = x - w / 2 + (i + 0.5) * w / n
            s.lit((px, y + 0.18, zz + h * 0.46), (w / n * 0.6, 0.05, h * 0.55), "#FFD98E", 1.05)
            for dx in (-0.22, 0.22):
                s.box((px + dx * w / n, y + 0.23, zz + h * 0.46), (0.07, 0.04, h * 0.55), WOOD_DARK)
            s.box((px, y + 0.23, zz + h * 0.46), (w / n * 0.6, 0.04, 0.07), WOOD_DARK)
        s.box((x, y + 0.4, zz + h - 0.2), (w + 0.3, 0.45, 0.4), WOOD_DARK)
        roof(s, x, y, zz + h, w + 2.2, 5.0, 1.8, color=tiles, edge=tile_edge, curl=0.75)
        zz += h + 1.3
        w *= 0.66


def plum(s, x, y, z=0.0, size=1.0, lean=1.0, blossom=("#FF9FC0", "#FFC3D8", "#FF7FA8"), n=170):
    """A gnarled blossom tree. lean: which way the crown reaches (+1 toward picture left)."""
    r = s.rng
    trunk = [(x, y, z), (x + 0.25 * lean * size, y, z + 1.3 * size), (x - 0.15 * lean * size, y + 0.1, z + 2.6 * size),
             (x + 0.55 * lean * size, y, z + 3.8 * size)]
    s.tube(trunk, [0.55 * size, 0.4 * size, 0.3 * size, 0.2 * size], "#4A2E2A", sides=9, rough=0.9)
    tips = []
    for start, reach, rise in ((2, 2.6, 0.9), (2, -1.9, 1.3), (3, 1.7, 1.2), (3, -1.0, 1.0), (1, 1.9, 0.7)):
        a = trunk[start]
        mid = (a[0] + reach * 0.55 * lean * size, a[1] + r.uniform(-0.5, 0.5), a[2] + rise * 0.45 * size)
        end = (a[0] + reach * lean * size, a[1] + r.uniform(-0.8, 0.8), a[2] + rise * size)
        s.tube([a, mid, end], [0.19 * size, 0.12 * size, 0.05 * size], "#4A2E2A", sides=6, rough=0.9)
        tips += [mid, end]
    spots = {c: [] for c in blossom}
    for t in tips:
        for _ in range(n // len(tips)):
            spots[r.choice(blossom)].append((t[0] + r.gauss(0, 0.45 * size), t[1] + r.gauss(0, 0.35 * size),
                                             t[2] + r.gauss(0.15, 0.3 * size)))
    for colour, pts in spots.items():
        puffs(s, pts, 0.15 * size, colour, emit=0.16)
    return tips


def fallen_petals(s, n=220, x=(-12, 12), y=(-9, 9), colors=("#FF9FC0", "#FFC3D8")):
    for _ in range(n):
        s.box((s.rng.uniform(*x), s.rng.uniform(*y), 0.03 + s.rng.random() * 0.01), (0.22, 0.16, 0.02), s.rng.choice(colors), yaw=s.rng.uniform(0, 180))


def lantern(s, x, y, z, color="#FF5A3C", cord=1.2):
    s.tube([(x, y, z + 0.55 + cord), (x, y, z + 0.55)], 0.035, "#3A2A22", sides=5)
    s.ball((x, y, z), (0.55, 0.55, 0.62), color, sides=16, emit=0.85, rough=0.5)
    for dz in (0.6, -0.6):
        s.cyl((x, y, z + dz - 0.08), 0.28, 0.16, GOLD, sides=12, rough=0.3)
    s.tube([(x, y, z - 0.68), (x, y, z - 1.35)], [0.07, 0.02], GOLD, sides=6)


def lantern_post(s, x, y):
    s.cyl((x, y, 0.0), 0.5, 0.5, STONE, sides=10)
    s.cyl((x, y, 0.5), 0.17, 2.6, STONE, sides=10)
    s.box((x, y, 3.45), (0.9, 0.9, 0.75), STONE)
    s.lit((x, y + 0.47, 3.45), (0.5, 0.05, 0.45), "#FFD27A", 1.3)
    roof(s, x, y, 3.85, 1.5, 1.5, 0.6, ridge=STONE, curl=0.2)


def terrace(s, colors=("#C9BCB2", "#BBAEA6", "#D3C8BD"), gap="#8D8078", x=(-15, 15), y=(-14, 13), size=2.6, rail=True):
    """A flagstone terrace on a mountain top: it ends in a cliff, so the sea of cloud shows below and beyond."""
    s.box(((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, -1.0), (x[1] - x[0], y[1] - y[0], 1.9), gap, rough=0.95)
    row, yy = 0, y[0]
    while yy < y[1] - 0.1:
        xx = x[0] + (size / 2 if row % 2 else 0.0)
        while xx < x[1] - 0.1:
            w = min(size, x[1] - xx)
            s.box((xx + w / 2, yy + size / 2, -0.05 + s.rng.uniform(0, 0.018)), (w - 0.09, min(size, y[1] - yy) - 0.09, 0.08), s.rng.choice(colors), rough=0.5, spec=0.45)
            xx += w
        yy += size
        row += 1
    for k in range(70):                                      # the rock under the edge
        side = s.rng.choice((0, 0, 1, 2))
        px = s.rng.uniform(*x) if side == 0 else (x[0] if side == 1 else x[1])
        py = y[0] if side == 0 else s.rng.uniform(*y)
        h = s.rng.uniform(3, 11)
        s.cyl((px, py, -h - 0.6), s.rng.uniform(0.2, 0.8), h, s.rng.choice(("#776A72", "#655A66", "#877880")), r2=s.rng.uniform(1.0, 2.2), sides=7, rough=0.95)
    if rail:
        for xx in _steps(x[0] + 0.6, x[1] - 0.6, 2.2):
            post(s, xx, y[0] + 0.5)
        s.box(((x[0] + x[1]) / 2, y[0] + 0.5, 1.25), (x[1] - x[0] - 1.0, 0.3, 0.22), STONE)
        s.box(((x[0] + x[1]) / 2, y[0] + 0.5, 0.65), (x[1] - x[0] - 1.0, 0.18, 0.3), "#A79C96")


def _steps(a, b, step):
    n = max(1, int(round((b - a) / step)))
    return [a + (b - a) * i / n for i in range(n + 1)]


def post(s, x, y):
    s.box((x, y, 0.8), (0.42, 0.42, 1.6), STONE)
    s.ball((x, y, 1.8), (0.27, 0.27, 0.3), STONE)


def tea_table(s, x, y):
    s.box((x, y, 1.25), (2.6, 1.6, 0.22), "#6B3527", rough=0.35, spec=0.5)
    for dx in (-1.1, 1.1):
        for dy in (-0.6, 0.6):
            s.box((x + dx, y + dy, 0.57), (0.2, 0.2, 1.14), "#4E241B")
    s.ball((x, y, 1.68), (0.34, 0.34, 0.3), "#4F8C7E", rough=0.2)
    s.tube([(x + 0.3, y, 1.66), (x + 0.55, y, 1.86), (x + 0.6, y, 1.98)], [0.08, 0.06, 0.05], "#4F8C7E", sides=8, rough=0.2)
    s.tube([(x - 0.33, y, 1.82), (x - 0.55, y, 1.72), (x - 0.34, y, 1.56)], 0.05, "#4F8C7E", sides=6, rough=0.2)
    for dx in (-0.85, 0.85):
        s.cyl((x + dx, y + 0.3, 1.36), 0.14, 0.24, "#F2EBDD", r2=0.19, sides=10, rough=0.25)


def banner_pole(s, x, y, height, cloth, trim=GOLD, flip=1):
    s.cyl((x, y, 0.0), 0.16, height, WOOD_DARK, sides=8)
    s.ball((x, y, height + 0.2), (0.24, 0.24, 0.32), trim)
    rows = 8
    verts = []
    for i in range(rows + 1):
        u = i / rows
        z = height - 0.2 - u * height * 0.62
        wave = math.sin(u * 7.0 + x) * 0.22 * u
        verts += [(x + flip * 0.2, y + wave, z), (x + flip * 1.9, y + wave * 1.6 + 0.1, z - 0.05)]
    mesh(s, "flag", verts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(rows)], cloth, smooth=True, rough=0.85)
    for k in (0, 1):
        s.tube(verts[k::2], 0.05, trim, sides=6)


def puffs(s, points, radius, color, rough=0.7, emit=0.0):
    """Many little faceted balls as ONE mesh (blossom, foam, pebbles): cheap for a small graphics chip."""
    base = bmesh.new()
    bmesh.ops.create_icosphere(base, subdivisions=1, radius=1.0)
    base.verts.ensure_lookup_table()
    bv = [v.co.copy() for v in base.verts]
    bf = [[v.index for v in f.verts] for f in base.faces]
    base.free()
    verts, faces = [], []
    for p in points:
        n, k = len(verts), radius * s.rng.uniform(0.7, 1.25)
        verts += [(p[0] + v.x * k, p[1] + v.y * k, p[2] + v.z * k) for v in bv]
        faces += [[n + i for i in f] for f in bf]
    return mesh(s, "puffs", verts, faces, color, rough=rough, emit=emit)


def merge(s):
    """Join the set's loose meshes that share a material (far fewer things for the graphics chip to draw)."""
    groups = {}
    for ob in list(s.col.objects):
        if ob.type == "MESH" and ob.name.startswith(s.name) and not ob.modifiers and len(ob.data.materials) == 1:
            groups.setdefault((ob.data.materials[0].name, ob.data.polygons[0].use_smooth if ob.data.polygons else False), []).append(ob)
    for (mname, smooth), obs in groups.items():
        if len(obs) < 2:
            continue
        bm = bmesh.new()
        for ob in obs:
            tmp = ob.data.copy()
            tmp.transform(ob.matrix_basis)
            bm.from_mesh(tmp)
            bpy.data.meshes.remove(tmp)
        me = bpy.data.meshes.new(s.name + "_m")
        bm.to_mesh(me)
        bm.free()
        for poly in me.polygons:
            poly.use_smooth = smooth
        me.materials.append(bpy.data.materials[mname])
        joined = bpy.data.objects.new(s.name + "_m", me)
        s.col.objects.link(joined)
        for ob in obs:
            bpy.data.objects.remove(ob)


def lion(s, x, y, face=1, stone="#8E928A", moss="#5E7A4A"):
    """A squat guardian lion on a plinth. face: which way it looks (+1 toward picture left)."""
    s.box((x, y, 0.55), (1.7, 1.5, 1.1), "#A89F98")
    s.ball((x - face * 0.15, y, 1.75), (0.72, 0.55, 0.72), stone, rough=0.9)
    s.ball((x + face * 0.35, y + 0.05, 2.5), (0.56, 0.52, 0.54), stone, rough=0.9)
    for dx, dz in ((0.0, 0.42), (-0.45, 0.16), (0.3, 0.45), (-0.5, -0.24), (-0.3, -0.55)):
        s.ball((x + face * (0.35 + dx), y, 2.5 + dz), (0.24, 0.3, 0.24), moss, sides=8, rough=1.0)
    s.ball((x + face * 0.78, y + 0.12, 2.36), (0.27, 0.3, 0.2), stone, rough=0.9)
    for dy in (-0.2, 0.3):
        s.ball((x + face * 0.72, y + dy, 2.68), (0.09, 0.09, 0.09), "#2C2C30")
        s.cyl((x + face * 0.55, y + dy * 1.4, 1.1), 0.17, 0.75, stone, sides=8, rough=0.9)


def bell_tower(s, x, y, tiles, tile_edge, bronze="#B08442"):
    s.box((x, y, 0.9), (4.6, 4.0, 1.8), "#A89F98")
    for dx in (-1.6, 1.6):
        for dy in (-1.2, 1.2):
            pillar(s, x + dx, y + dy, 1.8, 6.4, r=0.26)
    roof(s, x, y, 6.4, 5.6, 4.8, 2.0, color=tiles, edge=tile_edge, curl=0.8)
    s.tube([(x, y, 6.4), (x, y, 5.6)], 0.09, "#3A2A22")
    K.loft(s.col, s.name + "_bell", [(x + s.dx, y, z, r, r) for z, r in ((3.0, 1.15), (3.3, 1.02), (4.6, 0.86), (5.3, 0.6), (5.65, 0.16))],
           s.mat(bronze, rough=0.28, spec=0.8), sides=24)
    for z in (3.35, 4.7):
        s.tube([(x + math.cos(math.tau * i / 24) * (1.0 if z < 4 else 0.87), y + math.sin(math.tau * i / 24) * (1.0 if z < 4 else 0.87), z)
                for i in range(25)], 0.06, "#8A642E", sides=6)


def pagoda(s, x, y, tiers=7, width=6.0, z=0.0, tiles=ROOF, tile_edge=ROOF_EDGE):
    zz = z
    w = width
    for t in range(tiers):
        h = 2.0 * (0.94 ** t)
        s.box((x, y, zz + h / 2), (w * 0.62, w * 0.5, h), "#E2D0B0" if t % 2 == 0 else "#D8C3A2")
        s.lit((x, y + w * 0.25 + 0.03, zz + h * 0.46), (w * 0.14, 0.05, h * 0.5), "#FFD98E", 1.2)
        for dx in (-0.31, 0.31):
            s.box((x + dx * w, y + w * 0.26, zz + h / 2), (0.2, 0.2, h), WOOD)
        roof(s, x, y, zz + h, w, w * 0.8, h * 0.42, color=tiles, edge=tile_edge, curl=0.45 * (w / 6.0))
        zz += h + h * 0.3
        w *= 0.9
    s.cyl((x, y, zz), 0.14, 1.8, GOLD, r2=0.02, sides=8, rough=0.3)
    for k in range(3):
        s.ball((x, y, zz + 0.45 + 0.4 * k), (0.3 - 0.07 * k, 0.3 - 0.07 * k, 0.12), GOLD, sides=10, rough=0.3)


def life_tag(s, x, y, z):
    s.box((x, y, z), (0.26, 0.05, 0.5), "#E8D9AE")
    s.box((x, y + 0.035, z + 0.02), (0.05, 0.02, 0.32), "#5A2A22")


def dead_lantern(s, x, y, z, cord=1.0):
    s.tube([(x, y, z + 0.4 + cord), (x, y, z + 0.4)], 0.025, "#2A201C", sides=5)
    s.ball((x, y, z), (0.34, 0.34, 0.4), "#4B3236", sides=10, rough=0.9)
    s.box((x, y, z + 0.42), (0.34, 0.34, 0.1), "#6E5A38")
    s.box((x, y, z - 0.42), (0.34, 0.34, 0.1), "#6E5A38")


def lantern_tree(s, x, y, live=1, size=2.3):
    """The giant blossom tree whose red lanterns are the hero's lives: the dead ones dark, the live ones glowing."""
    tips = plum(s, x, y, size=size, lean=-1.0, n=2200, blossom=("#E98FB8", "#F3B6D0", "#D9749F"))
    r = s.rng
    plum(s, x + 2.6, y - 2.0, size=size * 0.7, lean=1.0, n=600, blossom=("#D9749F", "#E98FB8"))
    for i in range(46):                                       # spent lives along the boughs
        t = tips[i % len(tips)]
        dead_lantern(s, t[0] + r.uniform(-1.3, 1.3), t[1] + r.uniform(0.2, 1.3), t[2] - r.uniform(0.9, 2.6), cord=r.uniform(0.6, 1.4))
        life_tag(s, t[0] + r.uniform(-1.4, 1.4), t[1] + r.uniform(0.0, 1.2), t[2] - r.uniform(1.6, 3.4))
    for i in range(live):                                     # the lives that are left
        px, py = x - 4.2 - 1.6 * i, y + 1.6
        lantern(s, px, py, 6.2, color="#FF4A34", cord=1.8)
        s.point((px, py + 0.7, 6.0), "#FF7A50", 160.0, 1.0)


def choosing_stand(s, x=0.0, y=0.0):
    """Black wood rack on three stone steps, where the weapons are offered."""
    for i, (w, d) in enumerate(((5.4, 3.2), (4.4, 2.5), (3.5, 1.9))):
        s.box((x, y, 0.14 + 0.28 * i), (w, d, 0.28), "#B9B0AA" if i % 2 == 0 else "#A79E99")
    for dx in (-1.5, 1.5):
        s.box((x + dx, y - 0.3, 2.3), (0.22, 0.22, 3.0), "#1C1618", rough=0.3, spec=0.7)
        s.ball((x + dx, y - 0.3, 3.95), (0.2, 0.2, 0.2), GOLD, rough=0.25)
    for z in (2.0, 3.55):
        s.box((x, y - 0.3, z), (3.5, 0.2, 0.2), "#1C1618", rough=0.3, spec=0.7)


def floor_seal(s, x, y, r, color="#C9A24E", inner="#8C3A34"):
    """A big inlaid sect emblem in the flagstones: two rings, eight spokes, a lantern shape in the middle."""
    def ring(radius, width, c, z):
        pts = [(x + math.cos(math.tau * i / 48) * radius, y + math.sin(math.tau * i / 48) * radius, z) for i in range(49)]
        s.tube(pts, width, c, sides=4, rough=0.35, spec=0.6)
    ring(r, 0.09, color, 0.0)
    ring(r * 0.82, 0.05, color, 0.0)
    ring(r * 0.34, 0.07, inner, 0.0)
    for k in range(8):
        a = math.tau * k / 8
        s.tube([(x + math.cos(a) * r * 0.34, y + math.sin(a) * r * 0.34, 0.0), (x + math.cos(a) * r * 0.82, y + math.sin(a) * r * 0.82, 0.0)], 0.05, color, sides=4, rough=0.35)
        s.box((x + math.cos(a + math.tau / 16) * r * 0.91, y + math.sin(a + math.tau / 16) * r * 0.91, 0.0), (0.34, 0.34, 0.05), inner, yaw=math.degrees(a) + 45)
