"""Building blocks for the storybook sets (original procedural geometry). Camera looks toward -Y, so "picture left"
is +x. Materials are cached per build; boxes are batched per material so a rich set stays cheap to draw.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import hero_kit as K
import sets


class Set:
    def __init__(self, name, rng):
        self.name, self.rng = name, rng
        self.col = bpy.context.scene.collection
        self.dx = 0.0                                       # slides whatever is placed next sideways
        self._mats, self._batch = {}, sets.Batch(name)

    def mat(self, color, rough=0.75, emit=0.0, spec=0.25, metallic=0.0, glass=0.0):
        """metallic=1: bare metal; glass=1: clear glass (sets.mat). Pass them to box, soft, tube, ball or cyl too."""
        key = (color, rough, emit, spec) if not (metallic or glass) else (color, rough, emit, spec, metallic, glass)
        if key not in self._mats:
            self._mats[key] = sets.mat("%s_%s" % (self.name, color[1:]), color, rough, emit, spec, metallic=metallic, glass=glass)
        return self._mats[key]

    def glow(self, color, strength=1.4, alpha=1.0):
        key = ("glow", color, strength, alpha)
        if key not in self._mats:
            self._mats[key] = sets.emit_mat("%s_glow_%s" % (self.name, color[1:]), color, strength, alpha)
        return self._mats[key]

    def _p(self, at):
        return (at[0] + self.dx, at[1], at[2])

    def box(self, at, size, color, yaw=0.0, **kw):
        self._batch.box(self._p(at), size, self.mat(color, **kw), yaw=yaw)

    def lit(self, at, size, color, strength=1.4, yaw=0.0):
        self._batch.box(self._p(at), size, self.glow(color, strength), yaw=yaw)

    def soft(self, at, size, color, **kw):
        """One bevelled box (for things near the camera)."""
        return sets.box(self.name, self._p(at), size, self.mat(color, **kw), bevel=min(0.12, min(size) * 0.3))

    def tube(self, points, radius, color, sides=8, **kw):
        return K.tube(self.col, self.name + "_t", [self._p(p) for p in points], radius, self.mat(color, **kw), sides=sides)

    def glowtube(self, points, radius, color, strength=1.6):
        return K.tube(self.col, self.name + "_g", points, radius, self.glow(color, strength), sides=8)

    def ball(self, at, radii, color, sides=14, **kw):
        return K.ball(self.col, self.name + "_b", self._p(at), radii, self.mat(color, **kw), sides=sides)

    def cyl(self, at, r, h, color, r2=None, sides=16, **kw):
        """Upright cylinder or cone, at = bottom centre."""
        x, y, z = self._p(at)
        return K.loft(self.col, self.name + "_c", [(x, y, z, r, r), (x, y, z + h, r if r2 is None else r2, r if r2 is None else r2)],
                      self.mat(color, **kw), sides=sides, smooth=False)

    def gable(self, at, size, color):
        """A smooth pitched roof: the ridge runs along x, the sloped sides face +y and -y, a triangle closes each end.
        at = middle of the bottom, size = (width x, depth y, ridge height)."""
        x, y, z = self._p(at)
        hx, hy, rh = size[0] / 2, size[1] / 2, size[2]
        bm = bmesh.new()
        v = lambda px, py, pz: bm.verts.new((x + px, y + py, z + pz))                # noqa: E731
        b0, b1, b2, b3, r0, r1 = v(-hx, -hy, 0), v(hx, -hy, 0), v(hx, hy, 0), v(-hx, hy, 0), v(-hx, 0, rh), v(hx, 0, rh)
        for f in ((b0, b1, r1, r0), (b2, b3, r0, r1), (b3, b0, r0), (b1, b2, r1)):
            bm.faces.new(f)
        return K.obj(self.col, self.name + "_roof", bm, self.mat(color, rough=0.6), smooth=False)

    def disc(self, at, radius, material, sides=48):
        """A flat disc facing the camera (+y)."""
        x, y, z = self._p(at)
        bm = bmesh.new()
        vs = [bm.verts.new((x + radius * math.cos(math.tau * i / sides), y, z + radius * math.sin(math.tau * i / sides))) for i in range(sides)]
        bm.faces.new(vs)
        return K.obj(self.col, self.name + "_d", bm, material, smooth=False)

    def point(self, at, color, power, radius=0.5):
        sets.point(self._p(at), color, power, radius)

    def paving(self, colors, gap, size=2.4, x=(-22, 22), y=(-24, 16), rough=0.45, jitter=0.0):
        sets.plane(self.name + "_base", -120, -120, 120, 60, -0.06, self.mat(gap, 0.9))
        row = 0
        yy = y[0]
        while yy < y[1]:
            xx = x[0] + (size / 2 if row % 2 else 0.0)
            while xx < x[1]:
                w = size * (1.0 + self.rng.uniform(-jitter, jitter))
                self.box((xx + w / 2, yy + size / 2, -0.05 + self.rng.uniform(0.0, 0.018)), (w - 0.09, size - 0.09, 0.08),
                         self.rng.choice(colors), rough=rough, spec=0.5)
                xx += w
            yy += size
            row += 1

    def bricks(self, x0, x1, y, z0, z1, colors, mortar, w=1.6, h=0.7, depth=0.8):
        self.box(((x0 + x1) / 2, y - 0.08, (z0 + z1) / 2), (x1 - x0, depth - 0.1, z1 - z0), mortar)
        row, z = 0, z0
        while z < z1 - 0.05:
            x = x0 - (w / 2 if row % 2 else 0.0)
            while x < x1 - 0.05:
                a, b = max(x, x0), min(x + w, x1)
                if b - a > 0.15:
                    self.box(((a + b) / 2, y, z + min(h, z1 - z) / 2), (b - a - 0.08, depth, min(h, z1 - z) - 0.08), self.rng.choice(colors))
                x += w
            z += h
            row += 1

    def arch(self, x, y, z, span, thick, depth, colors, n=15, pointed=0.0):
        """Voussoirs from (x - span/2, z) over to (x + span/2, z)."""
        r = span / 2
        for i in range(n):
            a = math.pi * (i + 0.5) / n
            cz = z + math.sin(a) * r * (1.0 + pointed * math.sin(a) ** 6)
            ob = sets.box(self.name + "_v", (x + self.dx + math.cos(a) * r, y, cz), (thick, depth, math.pi * r / n * 1.05), self.mat(self.rng.choice(colors)), bevel=0.05)
            ob.rotation_euler = (0.0, -a, 0.0)

    def cloud(self, x, y, z, s, color="#FFF6F0"):
        m = self.glow(color, 0.92)
        for dx, dz, w, h in ((0, 0, 3.2, 1.1), (-1.9, -0.25, 1.6, 0.8), (1.9, -0.2, 1.8, 0.9), (0.4, 0.8, 1.8, 0.9), (-0.8, 0.55, 1.2, 0.7)):
            self._batch.box((x + dx * s, y + self.rng.uniform(-0.3, 0.3) * s, z + dz * s), (w * s, 1.2 * s, h * s), m)

    def cubes(self, center, spread, n, size, colors, **kw):
        """A clump of cubes inside an ellipsoid (leaves, blossom, rock)."""
        cx, cy, cz = center
        for _ in range(n):
            while True:
                u, v, w = (self.rng.uniform(-1, 1) for _ in range(3))
                if u * u + v * v + w * w <= 1:
                    break
            s = size * self.rng.uniform(0.75, 1.2)
            self.box((cx + u * spread[0], cy + v * spread[1], cz + w * spread[2]), (s, s, s), self.rng.choice(colors), **kw)

    def banner(self, x, y, z_top, width, height, color, trim, emblem="leaf"):
        self.tube([(x - width / 2 - 0.3, y, z_top + 0.1), (x + width / 2 + 0.3, y, z_top + 0.1)], 0.09, "#4A3428")
        self.box((x, y, z_top - height * 0.42), (width, 0.08, height * 0.84), color)
        for s in (-1, 1):
            self.tube([(x + s * width / 2, y + 0.06, z_top), (x + s * width / 2, y + 0.06, z_top - height * 0.84),
                       (x, y + 0.06, z_top - height)], 0.06, trim)
        m = self.mat(color)
        bm = bmesh.new()
        vs = [bm.verts.new(self._p(p)) for p in ((x - width / 2, y, z_top - height * 0.84), (x + width / 2, y, z_top - height * 0.84), (x, y, z_top - height))]
        bm.faces.new(vs)
        K.obj(self.col, self.name + "_tip", bm, m, smooth=False)
        cz = z_top - height * 0.42
        if emblem == "plus":
            self.box((x, y + 0.08, cz), (width * 0.20, 0.06, width * 0.62), trim)
            self.box((x, y + 0.08, cz), (width * 0.62, 0.06, width * 0.20), trim)
        elif emblem in ("leaf", "tree"):
            self.tube([(x, y + 0.08, cz - width * 0.42), (x, y + 0.08, cz + width * 0.45)], 0.05, trim)
            for i, (dz, spread) in enumerate(((-0.14, 0.34), (0.06, 0.30), (0.24, 0.22))):
                for s in (-1, 1):
                    self.tube([(x, y + 0.08, cz + dz * width), (x + s * spread * width, y + 0.08, cz + (dz + 0.22) * width)], [0.03, 0.075 if emblem == "leaf" else 0.04], trim)

    def build(self, shadows=True):
        self._batch.build(shadows)
