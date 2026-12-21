"""Procedural Style 02 hair, authored in head coordinates (+Y forward)."""
import math
from bisect import bisect_right

import bpy
from mathutils import Vector

try:
    from .style02_materials import lin, token_mat
except ImportError:
    from style02_materials import lin, token_mat


HAIR = {
    "hair-s02-kai-layered": {"label": "Kai Layered", "heads": ["H1", "H2"], "headphones_ok": False},
    "hair-s02-long-layered": {"label": "Long Layered", "heads": ["H1", "H2"], "headphones_ok": False},
    "hair-s02-teacher": {"label": "Teacher Sweep", "heads": ["H1", "H2"], "headphones_ok": False},
    "hair-s02-short-textured": {"label": "Short Textured", "heads": ["H1", "H2"], "headphones_ok": True},
    "hair-s02-side-part": {"label": "Side Part", "heads": ["H1", "H2"], "headphones_ok": False},
}

# Upper and middle rings of style02_import._make_capsule_head in head-local studs.
# The final two rings round over the flat head crown.
_FIT = {
    "H1": [(-.54, .55, .50, 2.8), (-.42, .62, .56, 3), (-.22, .64, .58, 3),
           (.24, .64, .58, 3), (.44, .60, .55, 2.9), (.55, .50, .46, 2.6),
           (.61, .32, .30, 2.2), (.625, .16, .15, 2.1), (.630, 0, 0, 2)],
    "H2": [(-.53, .52, .47, 2.7), (-.38, .59, .54, 3.1), (-.14, .65, .58, 3.3),
           (.10, .65, .58, 3.3), (.32, .63, .56, 3.1), (.48, .58, .52, 2.8),
           (.57, .46, .42, 2.5), (.62, .28, .26, 2.1), (.634, .14, .13, 2),
           (.639, 0, 0, 2)],
}


def _cubic(a, b, c, d, t):
    return b + .5 * t * (c - a + t * (2*a - 5*b + 4*c - d + t * (3*b - 3*c + d - a)))


def _spline(values, t):
    index = min(int(t), len(values) - 2)
    return _cubic(values[max(0, index - 1)], values[index], values[index + 1],
                  values[min(len(values) - 1, index + 2)], t - index)


def _scalp(head, angle, z):
    rings = _FIT[head]
    i = max(0, min(len(rings) - 2, bisect_right(rings, (z, math.inf)) - 1))
    low, high = rings[i:i+2]
    span = high[0] - low[0]
    t = (z - low[0]) / span

    def interpolate(channel):
        start, end = low[channel], high[channel]
        delta = (end - start) / span
        tangents = []
        for j in (i, i + 1):
            other = rings[max(0, j - 1)] if j == i else rings[min(len(rings) - 1, j + 1)]
            dz = rings[j][0] - other[0]
            slope = (rings[j][channel] - other[channel]) / dz if dz else delta
            tangents.append(2 * delta * slope / (delta + slope) if delta * slope > 0 else 0)
        m, n = tangents
        return start + t * (span * m + t * (3*(end - start) - span*(2*m + n)
                                            + t * (2*(start - end) + span*(m + n))))

    exponent = 2 / interpolate(3)
    rx, ry = (low[1] * math.sqrt(max(0, 1 - t)), low[2] * math.sqrt(max(0, 1 - t))) \
        if i == len(rings) - 2 else (interpolate(1), interpolate(2))
    s, c = math.sin(angle), math.cos(angle)
    return Vector((rx * math.copysign(abs(s)**exponent, s),
                   ry * math.copysign(abs(c)**exponent, c), z))


class _HairMesh:
    def __init__(self, head, color, hairline, volume, grain=None):
        self.head = head
        self.color = Vector(lin(color))
        self.hairline = hairline
        self.volume = volume
        self.grain = grain
        self.verts, self.faces, self.tint = [], [], []

    def vertex(self, point, value, grey=0):
        self.verts.append(point)
        self.tint.append((*self.color.lerp(Vector(lin("#A39E9A")), grey) * value, 1))
        return len(self.verts) - 1

    def surface(self, degrees, z):
        a = math.radians(degrees)
        p = _scalp(self.head, a, z)
        n = Vector((p.x / .64, p.y / .58, max(0, (z - .12) / .35))).normalized()
        return p + n * self.volume(a, z), n

    def cap(self):
        steps, rows = 104, 44
        crown = _FIT[self.head][-1][0]
        top, _ = self.surface(0, crown)
        pole = self.vertex(top, .96)
        for j in range(1, rows + 2):
            for k in range(steps):
                a = 360 * k / steps
                edge = self.hairline(a)
                f = min(j, rows) / rows
                z = crown - (crown - edge) * (1 - math.cos(f * math.pi / 2))
                p, n = self.surface(a, z)
                p -= n * (.015 * f**9)
                if j > rows:
                    p -= .10 * n
                    p.z -= .010
                _, tone, grey = self.grain(math.radians(a), z) if self.grain else (0, 0, 0)
                self.vertex(p, .96 - .15 * f**5 + tone, grey)
        for k in range(steps):
            nxt = (k + 1) % steps
            self.faces.append((pole, nxt + 1, k + 1))
            for j in range(rows):
                a = 1 + j * steps
                self.faces.append((a + k, a + nxt, a + steps + nxt, a + steps + k))
        self.faces.append(tuple(1 + rows * steps + k for k in range(steps)))

    def lock(self, path, *, outward=None, tint=1, grey=0, grooves=3, steps=24, wrap=0, sides=20):
        """Sweep a tapered lens. Points carry independent half-width and relief."""
        centers = [Vector(p[:3]) for p in path]
        widths = [p[3] for p in path]
        heights = [p[4] for p in path]
        start = len(self.verts)
        for i in range(steps + 1):
            f = i / steps
            t = f * (len(path) - 1)
            p = _spline(centers, t)
            d = (_spline(centers, min(len(path) - 1, t + .01))
                 - _spline(centers, max(0, t - .01))).normalized()
            up = Vector(outward) if outward else Vector((p.x, p.y, max(.02, p.z - .15)))
            side = d.cross(up).normalized()
            normal = side.cross(d)
            width = max(.003, _spline(widths, t))
            height = max(.002, _spline(heights, t))
            for k in range(sides):
                a = k * math.tau / sides
                x, y = math.cos(a), math.sin(a)
                relief = y**1.35 if y >= 0 else .38 * y
                ripple = math.cos((x * .5 + .5) * grooves * math.tau + .8 * f + .3)
                ridge = y*y * (.26 + .74 * math.sin(math.pi * f)**.7) if y > 0 else 0
                lift = height * (relief + .17 * ridge * ripple) - wrap * (width * x)**2
                pnt = p + side * (width * x) + normal * lift
                value = tint * (.78 + .27 * f + .047 * ridge * ripple)
                self.vertex(pnt, value, grey)
        self.faces.append(tuple(start + k for k in range(sides)))
        for i in range(steps):
            for k in range(sides):
                a = start + i * sides
                nxt = (k + 1) % sides
                self.faces.append((a + nxt, a + k, a + sides + k, a + sides + nxt))
        self.faces.append(tuple(start + steps * sides + k for k in reversed(range(sides))))

    def scalp_lock(self, path, steps=20, **kwargs):
        points = []
        channels = list(zip(*path))
        for i in range(steps + 1):
            a, z, offset, width, relief = (_spline(channel, i * (len(path) - 1) / steps)
                                         for channel in channels)
            z = min(z, _FIT[self.head][-1][0] - .001)
            p, n = self.surface(a, z)
            points.append((*(p + n * offset), width, relief))
        self.lock(points, steps=steps, wrap=.75, **kwargs)

    def object(self, collection, name, color, family="hair"):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        for p in mesh.polygons:
            p.use_smooth = True
        attr = mesh.color_attributes.new(name="Hair tones", type="FLOAT_COLOR", domain="POINT")
        attr.data.foreach_set("color", [channel for rgba in self.tint for channel in rgba])
        finish = {"roughness": .66, "specular_ior_level": .23} if family == "hair" else {}
        mat = token_mat(name, family, color, **finish)
        nodes = mat.node_tree.nodes
        vertex = nodes.new("ShaderNodeVertexColor")
        vertex.layer_name = attr.name
        bsdf = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
        mat.node_tree.links.new(vertex.outputs["Color"], bsdf.inputs["Base Color"])
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        return obj


def _hairline(values):
    # Fifteen-degree landmarks in order from centre front to the back and around.
    wrapped = [values[-1], *values, values[0], values[1]]
    return lambda a: _spline(wrapped, 1 + (a % 360) / 15)


def _kai(head, color):
    line = _hairline([.427,.456,.425,.305,.19,.12,-.025,.045,-.095,-.223,-.291,-.325,
                     -.338,-.309,-.308,-.253,-.148,.020,-.045,.115,.24,.35,.405,.418])
    def whorl(a, z):
        depth = max(0, .632 - z)
        phase = a - 1.36 * math.log(.15 + depth * 2.0)
        flow = 9*phase + .84*math.sin(3*phase) + .48*math.sin(5*phase + .8)
        strength = min(1, depth * 28) * min(1, max(0, (z - line(math.degrees(a))) * 7))
        strength *= (.53 - .32*math.cos(a)) * (.78 + .22*math.sin(3*phase + .43)**2)
        rib = (.5 + .5 * math.cos(flow))**1.55
        detail = .5 + .5 * math.cos(2.6*flow + 2*z)
        return strength * (.035*rib + .005*detail), strength * (.146*rib + .04*detail - .053), 0

    def volume(a, z):
        return .037 + .056 * max(0, (z + .03) / .67)**1.6 + whorl(a, z)[0]

    hair = _HairMesh(head, color, line, volume, whorl)
    hair.cap()
    # The deeper shell carries the whorl. A few bigger tips lift above it at the back.
    for i, (a, end, finish) in enumerate(((40, 135, .02), (80, 166, -.12), (123, 226, -.19),
                                          (177, 272, .09), (229, 318, .27))):
        hair.scalp_lock([(a - 23, .613, -.061, .039, .013),
                         (a + 23, .569, -.025, .114, .054),
                         (end - 19, .38, -.010, .123, .067),
                         (end - 6, (finish + .38) / 2, -.003, .077, .034),
                         (end, finish, .006, .004, .005)],
                        tint=.96 + .02 * (i % 3), grooves=3, steps=21, sides=24)
    # Each fringe drawing is independent, with two shorter supporting tiers.
    for path, tint in (
        ([(-.34,.00,.593,.06,.025),(-.365,.265,.669,.132,.066),(-.271,.485,.65,.13,.083),
          (-.128,.609,.567,.104,.061),(-.172,.593,.435,.005,.007)], .96),
        ([(-.23,-.19,.647,.096,.035),(-.248,.16,.712,.185,.084),(-.117,.401,.723,.182,.090),
          (.118,.584,.638,.146,.067),(.309,.622,.506,.079,.038),(.382,.600,.392,.005,.008)], 1.045),
        ([(-.075,-.275,.65,.065,.028),(.021,.003,.733,.157,.070),(.258,.298,.741,.156,.080),
          (.428,.485,.622,.099,.059),(.478,.574,.502,.054,.030),(.491,.592,.428,.004,.007)], 1.07),
        ([(.12,-.26,.625,.042,.020),(.27,-.06,.68,.106,.057),(.453,.19,.652,.105,.068),
          (.59,.369,.484,.079,.061),(.602,.431,.285,.005,.007)], .98),
        ([(-.32,.06,.573,.055,.025),(-.463,.224,.559,.108,.062),(-.558,.382,.441,.09,.053),
          (-.593,.429,.312,.051,.034),(-.561,.45,.202,.004,.006)], .94),
    ):
        hair.lock(path, tint=tint, grooves=4, wrap=.40, sides=32)
    # Short broken silhouettes at the swirl and the high temple.
    hair.lock([(.05,-.22,.683,.04,.014),(.107,-.37,.717,.073,.041),
               (.085,-.47,.747,.059,.029),(-.02,-.535,.784,.004,.004)], tint=1.04)
    hair.lock([(.42,-.052,.598,.032,.010),(.548,-.087,.639,.052,.031),
               (.627,-.139,.633,.039,.022),(.716,-.231,.629,.004,.005)], tint=.99)
    return hair


def _long(head, color):
    line = _hairline([.48,.45,.39,.24,.04,-.14,-.19,-.205,-.24,-.268,-.29,-.32,
                     -.344,-.355,-.347,-.33,-.30,-.27,-.25,-.15,.07,.24,.38,.44])

    def grain(a, z):
        phase = (a + .35 * math.sin(z * 5)) * 14
        strength = min(1, max(0, (.64 - z) * 8))
        return strength * .009 * math.cos(phase), strength * .036 * math.cos(phase), 0

    hair = _HairMesh(head, color, line,
                     lambda a, z: .049 + .052 * max(0, z)**1.4 + grain(a, z)[0], grain)
    hair.cap()
    # One broad fall provides the continuous back, with an inset second layer at the tips.
    hair.lock([(0,-.19,.64,.055,.035),(0,-.47,.48,.39,.080),(-.068,-.636,.15,.571,.170),
               (-.146,-.975,-.416,.551,.230),(-.122,-1.075,-.86,.519,.220),
               (-.093,-1.152,-1.27,.488,.160),(-.157,-1.157,-1.52,.312,.090),
               (-.216,-1.169,-1.627,.013,.011)],
              outward=(0,-1,0), grooves=6, steps=30, sides=36, tint=.93)
    tails = [
        (-.51, -.54, -.49, -1.40, .132, .971), (-.30, -.385, -.32, -1.62, .148, 1.02),
        (-.035, -.13, -.215, -1.715, .167, 1.06), (.214, .180, .060, -1.56, .164, .99),
        (.402, .365, .273, -1.42, .121, 1.075),
    ]
    for root, shoulder, end, depth, width, tint in tails:
        hair.lock([(root*.38,-.27,.607,.043,.012),(root*.82,-.512,.488,.109,.044),
                   (root,-.692,.19,width,.079),(shoulder,-.989,-.425,width*1.13,.079),
                   (shoulder+.018,-1.111,-.868,width*1.02,.073),
                   ((shoulder + end)*.5,-1.211,depth+.26,width*.68,.064),
                   (end,-1.242,depth,.006,.007)],
                  outward=(0,-1,0), grooves=3, steps=26, sides=22, tint=tint)
    for side, offset in ((-1, .02), (1, -.035)):
        def fringe(path):
            return [(side*x, y, z + offset, width, relief) for x, y, z, width, relief in path]

        hair.lock(fringe([(.047,.168,.62,.028,.012),(.14,.422,.646,.116,.055),
                          (.266,.555,.567,.139,.067),(.490,.572,.395,.099,.067),
                          (.569,.557,.146,.079,.044),(.514,.595,-.064,.005,.008)]),
                  wrap=.48, grooves=4, sides=30, tint=1.06)
        hair.lock(fringe([(.306,.093,.61,.056,.017),(.477,.327,.583,.126,.062),
                          (.614,.451,.400,.118,.068),(.646,.561,.045,.119,.081),
                          (.624,.591,-.248,.091,.060),(.546,.648,-.553 if side < 0 else -.371,.006,.007)]),
                  grooves=4, sides=30, tint=.99)
    hair.lock([(-.06,-.483,.31,.126,.031),(-.105,-.565,.102,.372,.076),
               (-.161,-.689,-.104,.333,.093),(-.178,-.824,-.194,.205,.064),
               (-.175,-.925,-.247,.091,.028),(-.171,-.962,-.307,.005,.006)],
              outward=(0,-1,0), grooves=3, steps=21, sides=24, tint=.94)
    # Lead pass: side drapes over the ears (they end above the torso top) and two thick back-corner locks give the
    # profile a body of hair instead of one thin sheet.
    for side in (-1, 1):
        hair.lock([(side*.30, .02, .62, .03, .012), (side*.60, -.01, .44, .17, .07), (side*.69, -.14, .10, .23, .09),
                   (side*.68, -.27, -.20, .21, .09), (side*.58, -.40, -.37, .004, .006)],
                  outward=(side, 0, 0), grooves=3, steps=18, sides=18, wrap=.3, tint=.97)
        hair.lock([(side*.30, -.44, .46, .05, .03), (side*.52, -.66, .12, .20, .13), (side*.50, -.86, -.30, .22, .16),
                   (side*.42, -.99, -.74, .18, .13), (side*.34, -1.08, -1.20, .004, .006)],
                  outward=(side*.6, -1, 0), grooves=3, steps=18, sides=18, tint=1.0)
    for v in hair.verts:
        if v.z < 0 and v.y < -.56:
            w = min(1.0, -v.z / .45)
            v.y -= w * .69 * (v.y + .56)
        if v.z < -.60:
            v.z = -.60 + (v.z + .60) * .72
    return hair


def _anchor_long_fall(obj, collection, name):
    """Blend the lower fall into torso space while leaving the roots head-local.

    The cast builds the head before the hair. Standalone hair studies have no
    torso to bind, so they get the same unparented rest mesh as before.
    """
    if not name.endswith("_hair"):
        return
    joint_name = name.removesuffix("_hair") + "_Head_joint"
    neck = next((item for item in collection.objects if item.type == "EMPTY"
                 and (item.name == joint_name or item.name.startswith(joint_name + "."))), None)
    if neck is None or neck.parent is None:
        return
    head = next(child for child in neck.children if child.type == "MESH")
    group = obj.vertex_groups.new(name="Torso-following fall")
    for vert in obj.data.vertices:
        _, y, z = vert.co
        if y < -.50 and z < -.08:
            weight = min(1., (-.08 - z) / .34) * min(1., (-.50 - y) / .11)
            group.add([vert.index], weight * weight * (3 - 2 * weight), "REPLACE")
    hook = obj.modifiers.new("Nape to cardigan fall", "HOOK")
    hook.object = neck.parent
    hook.matrix_inverse = neck.matrix_basis @ head.matrix_basis
    hook.vertex_group = group.name


def _barrette(head, mesh):
    from mathutils.bvhtree import BVHTree

    color = "#81B8B3"
    clip = _HairMesh(head, color, None, None)
    surface = BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices for p in mesh.polygons])
    path = []
    for x, z, width in ((-.637,.306,.013),(-.616,.32,.028),(-.566,.354,.029),
                        (-.516,.389,.029),(-.491,.413,.012)):
        hit = surface.ray_cast(Vector((x, 2, z)), Vector((0, -1, 0)))[0]
        path.append((x, hit.y + .006, z, width, .025))
    clip.lock(path, outward=(0,1,0), grooves=0, steps=18)
    return clip


def _teacher(head, color):
    line = _hairline([.385,.429,.499,.457,.32,.20,.074,-.043,-.146,-.24,-.31,-.34,
                     -.35,-.34,-.32,-.265,-.18,-.049,.061,.18,.32,.473,.498,.427])

    def comb(a, z):
        x, y, _ = _scalp(head, a, z)
        lanes = 68*(x + .11*y + .15*y*y) + 1.1*math.sin(y*6)
        side = abs(math.sin(a))
        silver_band = .255 + .30*y - .14*y*y
        silver = (z - silver_band)
        strokes = .48*math.exp(-(silver/.027)**2) + .35*math.exp(-((silver+.071)/.033)**2)
        strokes += .23*math.exp(-((silver+.123)/.015)**2)
        temple = min(1, 2.8*side**9) * min(1, max(0, y + .57) * 4.4)
        strength = min(1, max(0, (z - line(math.degrees(a))) * 12))
        return strength * .006 * math.cos(lanes), .057 * math.cos(lanes), temple * strokes * strength

    def volume(a, z):
        lift = max(0, z)**1.4
        _, y, _ = _scalp(head, a, z)
        return .035 + lift * (.171 + .17 * y) + comb(a, z)[0]

    hair = _HairMesh(head, color, line, volume, comb)
    hair.cap()
    # Low swept crest with a lifted leading edge and long tails fading into the back.
    for i, x in enumerate((-.39, -.22, -.026, .185, .365)):
        f = abs(x)
        hair.lock([(x*.87,.529-f*.37,.462+f*.13,.034,.017),
                   (x,.492-f*.32,.606-f*.058,.082,.067),
                   (x+.026,.235,.731-f*.19,.116,.075),
                   (x+.084,-.135,.738-f*.215,.113,.045),
                   (x+.120,-.478,.57-f*.105,.067,.044),
                   (x+.084,-.540,.393-f*.08,.005,.008)],
                  outward=(0,.17,1), wrap=.68, steps=27, sides=28,
                  tint=1.0 + .025 * (2 - i), grooves=3)
    return hair


def _crop(head, color):
    line = _hairline([.385,.39,.37,.32,.208,.141,.054,.080,-.055,-.17,-.238,-.253,
                     -.264,-.268,-.24,-.17,-.055,.078,.05,.14,.211,.306,.357,.39])

    def grain(a, z):
        x, y, _ = _scalp(head, a, z)
        rake = 71*x - 37*y + 2*math.sin(10*y)
        strength = min(1, max(0, (z - line(math.degrees(a))) * 9))
        weave = (.58 + .42 * math.sin(35*y + 24*x)) * math.cos(rake)
        return strength * (.014 + .008 * weave), strength * .062 * weave, 0

    hair = _HairMesh(head, color, line, lambda a, z: .035 + grain(a, z)[0], grain)
    hair.cap()
    # Small close-cropped wedges broken into quincunx rows, with the fringe left crisp.
    for level, azimuths in ((.592, (9, 69, 130, 192, 249, 306)),
                           (.507, (34, 70, 108, 145, 182, 220, 256, 296, 337)),
                           (.37, (66, 99, 134, 162, 198, 238, 269, 302))):
        for j, a in enumerate(azimuths):
            hair.scalp_lock([(a-20,level+.045,-.028,.028,.012),
                             (a-11,level+.019,-.012,.069,.027),
                             (a,level,-.006,.064+.008*(j%3),.038+.004*(j%3)),
                             (a+12,level-.067,.008,.034,.020),
                             (a+18,level-.100,-.012,.004,.004)],
                            tint=.97+.033*(j%3), grooves=2, steps=11, sides=14)
    return hair


def _part(head, color):
    line = _hairline([.421,.45,.43,.33,.23,.16,.14,.196,.042,-.145,-.27,-.33,
                     -.346,-.34,-.32,-.24,-.19,-.095,-.11,.10,.16,.23,.32,.39])

    def comb(a, z):
        x, y, _ = _scalp(head, a, z)
        part = x - (.21 + .21*y)
        region = min(1, max(0, z - .395) * 15) * min(1, max(0, y + .4) * 8)
        groove = math.exp(-(part / .031)**2) * region
        sweep = y - .57*abs(part) + .21*part*part
        forward = math.cos(102*sweep + 1.25*math.sin(5*x))
        rear = math.cos(35*(x + .56*z) + 3.0*math.sin(3.3*x - 1.4*z))
        rear_strength = min(1, max(0, (z - line(math.degrees(a))) * 6))
        rear_strength *= min(1, max(0, .36 - y) * 2.5)
        relief = .006*forward*region + .013*rear*rear_strength - .035*groove
        lift = max(0, min(1, (z - .29)*3)) * (.065 + .063*math.tanh(-part*6))
        return relief + lift, .066*forward*region + .094*rear*rear_strength + .29*groove, 0

    hair = _HairMesh(head, color, line, lambda a, z: .060 + comb(a, z)[0], comb)
    hair.cap()
    # Long sweeping fan from a consistent break, then one tight sweep behind +X.
    for path, tint in (
        ([(.289,.449,.486,.026,.016),(.172,.517,.607,.103,.061),(-.093,.572,.633,.145,.085),
          (-.374,.563,.552,.108,.064),(-.555,.479,.379,.067,.045),(-.607,.390,.236,.005,.008)], 1.05),
        ([(.250,.153,.643,.028,.016),(.138,.223,.711,.096,.052),(-.127,.297,.737,.118,.065),
          (-.443,.296,.643,.121,.064),(-.625,.300,.448,.095,.050),(-.664,.241,.24,.004,.006)], 1.03),
        ([(.221,-.135,.622,.024,.016),(.082,-.13,.695,.099,.045),(-.239,-.07,.705,.135,.062),
          (-.511,-.028,.625,.111,.056),(-.658,.001,.434,.066,.035),(-.654,-.065,.195,.005,.006)], .98),
        ([(.301,.435,.474,.025,.014),(.383,.407,.556,.064,.042),(.558,.315,.548,.098,.047),
          (.665,.128,.422,.105,.045),(.686,-.123,.266,.086,.029),(.629,-.374,.135,.004,.006)], .99),
    ):
        hair.lock(path, wrap=.55, grooves=4, sides=30, tint=tint)
    return hair


_STYLES = {
    "hair-s02-kai-layered": _kai,
    "hair-s02-long-layered": _long,
    "hair-s02-teacher": _teacher,
    "hair-s02-short-textured": _crop,
    "hair-s02-side-part": _part,
}


def _romance():
    try:
        from . import style02_hair_romance as romance
    except ImportError:
        import style02_hair_romance as romance
    return romance


def build(hair_id, color_hex, collection, head_variant="H1", name="hair"):
    """Build new unparented mesh objects at the head-local origin."""
    if hair_id not in HAIR and hair_id in _romance().HAIR:      # Phase 3B leads (style02_hair_romance.py)
        romance = _romance()
        if head_variant not in _FIT:
            raise ValueError(f"Unsupported Style 02 hair head: {head_variant!r}")
        objects = [romance.STYLES[hair_id](head_variant, color_hex).object(collection, name, color_hex)]
        objects += romance.extras(hair_id, head_variant, collection, name)
        if hair_id == "hair-s02-iris-braid":
            _anchor_long_fall(objects[0], collection, name)
        return objects
    if hair_id not in HAIR:
        raise ValueError(f"Unknown Style 02 hair id: {hair_id!r}")
    if head_variant not in _FIT:
        raise ValueError(f"Unsupported Style 02 hair head: {head_variant!r}")
    objects = [_STYLES[hair_id](head_variant, color_hex).object(collection, name, color_hex)]
    if hair_id == "hair-s02-long-layered":
        objects.append(_barrette(head_variant, objects[0].data).object(
            collection, f"{name} barrette", "#81B8B3", "painted_metal"))
        _anchor_long_fall(objects[0], collection, name)
    return objects
