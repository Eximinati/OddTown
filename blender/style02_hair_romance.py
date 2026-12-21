"""Phase 3B hair for the two original romance leads (Style 02, head-local studs, +Y forward, z up; head top ~0.63).

    hair-s02-elio-quiff   short tapered sides, a tall swept-back quiff and one loose forelock over the brow
    hair-s02-iris-braid   long soft waves to the shoulder blades, a side braid over the left shoulder and a cream
                          flower pin with a coral centre (built as a second object, like the long-layered barrette)
Original designs; built with style02_hair's own lock and cap primitives.
"""
import math

import style02_hair as H

HAIR = {
    "hair-s02-elio-quiff": {"label": "Elio Swept Quiff", "heads": ["H1", "H2"], "headphones_ok": False},
    "hair-s02-iris-braid": {"label": "Iris Waves and Side Braid", "heads": ["H1", "H2"], "headphones_ok": False},
}


def _elio(head, color):
    """Iteration 2: textured, layered hair. A tapered nape and sides, a swept crown that rises on his right and falls
    as a long side fringe over his left brow, a two-lock cowlick at the crown (his silhouette from behind)."""
    line = H._hairline([.42, .44, .41, .33, .22, .14, .05, .06, -.07, -.18, -.25, -.27,
                        -.28, -.28, -.25, -.18, -.07, .06, .05, .14, .22, .32, .39, .42])

    def grain(a, z):
        x, y, _ = H._scalp(head, a, z)
        strength = min(1, max(0, (z - line(math.degrees(a))) * 9))
        weave = (.6 + .4 * math.sin(31 * y + 19 * x)) * math.cos(55 * x - 26 * y)
        return strength * (.010 + .006 * weave), strength * .05 * weave, 0

    hair = H._HairMesh(head, color, line, lambda a, z: .036 + .03 * max(0, z) + grain(a, z)[0], grain)
    hair.cap()
    # crown layer: nine locks from the whorl, rising then sweeping forward and across to his left (two grooves
    # each: four caught a low sun as spikes)
    for i in range(9):
        u = i / 8.0
        x0 = -.42 + .78 * u
        rise = .86 + .08 * math.sin(math.pi * u) - .06 * u
        hair.lock([(x0 * .5, -.30, .64, .03, .02), (x0 * .9 - .04, .02, rise, .11, .06),
                   (x0 + .06, .34, rise - .06, .12, .07), (x0 + .17, .56, .62 - .06 * u, .09, .05),
                   (x0 + .26, .64, .44 - .14 * u, .05, .03), (x0 + .30, .63, .34 - .16 * u, .004, .005)],
                  wrap=.45, grooves=2, sides=24, steps=22, tint=.92 + .1 * ((i * 7) % 3) / 2)
    # the long fringe: three thinner strands that fall lowest over the left brow
    for k, (x0, z1) in enumerate(((.18, .18), (.30, .10), (.40, .16))):
        hair.lock([(x0 - .20, .40, .76, .03, .02), (x0 - .06, .60, .62, .07, .04), (x0 + .04, .67, .40, .06, .035),
                   (x0 + .02, .665, z1 + .08, .035, .02), (x0 - .04, .65, z1, .004, .005)],
                  outward=(0, 1, .2), wrap=.3, grooves=3, sides=20, tint=1.05 - .04 * k)
    # back and nape: layered tips that taper into the neck
    for i in range(7):
        x0 = -.48 + .16 * i
        hair.lock([(x0 * .6, -.18, .74, .04, .02), (x0 * .9, -.46, .52, .12, .06), (x0, -.57, .18, .11, .05),
                   (x0 * .95, -.55, -.06, .06, .03), (x0 * .85, -.50, -.17, .004, .005)],
                  outward=(0, -1, .3), wrap=.4, grooves=3, sides=20, tint=.9 + .06 * (i % 3))
    # sides swept back over the ears
    for sg in (-1, 1):
        for k in range(2):
            z = .42 - .14 * k
            hair.lock([(sg * .48, .30, z + .08, .03, .015), (sg * .585, .12, z + .05, .09, .03),
                       (sg * .60, -.16, z, .09, .03), (sg * .53, -.42, z - .05, .05, .02), (sg * .45, -.50, z - .08, .004, .004)],
                      outward=(sg, 0, .3), wrap=.35, grooves=3, sides=18, tint=.95)
    # cowlick: two strands that stand up at the crown
    for k, dx in enumerate((-.06, .08)):
        hair.lock([(dx, -.24, .76, .05, .03), (dx - .03, -.32, .90, .08, .045), (dx + .04, -.26, .97, .05, .03),
                   (dx + .09, -.18, .95, .004, .004)], outward=(0, -.4, 1), wrap=.4, grooves=2, sides=14,
                  tint=1.0 + .04 * k)
    return hair


BRAID_Y = .70        # how far forward the braid's end sits (head-local; the torso front is at about .5)


def _iris(head, color):
    """Iteration 2: long layered waves with curtain bangs, a front lock on her right, and a thick side braid over
    her left shoulder tied with a green ribbon."""
    line = H._hairline([.48, .45, .39, .24, .04, -.14, -.19, -.205, -.24, -.268, -.29, -.32,
                        -.344, -.355, -.347, -.33, -.30, -.27, -.25, -.15, .07, .24, .38, .44])

    def grain(a, z):
        phase = (a + .35 * math.sin(z * 5)) * 14
        strength = min(1, max(0, (.64 - z) * 8))
        return strength * .008 * math.cos(phase), strength * .034 * math.cos(phase), 0

    hair = H._HairMesh(head, color, line, lambda a, z: .042 + .035 * max(0, z) ** 1.4 + grain(a, z)[0], grain)
    hair.cap()

    def wave(x0, y0, z0, z1, amp, n=7, width=.16):
        pts = []
        for k in range(n):
            u = k / (n - 1)
            z = z0 + (z1 - z0) * u
            pts.append((x0 + amp * math.sin(u * 3 * math.pi) * u, y0 - .05 * u, z,
                        max(.004, width * (1 - .75 * u ** 2) if k < n - 1 else .004), .06 * (1 - u) + .01))
        return pts
    # crown layers falling into long waves down the back (three lengths)
    for i in range(9):
        u = i / 8.0
        x0 = -.55 + 1.1 * u
        length = (-.85, -1.15, -1.0)[i % 3]
        hair.lock([(x0 * .3, .10, .66, .04, .02), (x0 * .78, -.30, .61, .13, .06), (x0 * .96, -.58, .25, .14, .065)]
                  + wave(x0 * .96, -.60, .0, length, .06 + .03 * (i % 2), width=.13)[1:],
                  outward=(0, -1, 0), grooves=5, steps=30, sides=26, tint=.92 + .05 * (i % 3))
    # curtain bangs parted slightly off centre, framing the face to the cheeks
    for sg, x0 in ((-1, -.04), (1, .06)):
        hair.lock([(x0, .38, .66, .04, .02), (x0 + sg * .18, .60, .56, .12, .055), (x0 + sg * .40, .62, .34, .11, .05),
                   (x0 + sg * .54, .52, .10, .07, .04), (x0 + sg * .56, .44, -.04, .004, .006)],
                  wrap=.45, grooves=4, sides=26, tint=1.06)
    # a long front lock on her right side (picture left), falling to the chest in a loose wave
    hair.lock([(.42, .30, .52, .05, .03), (.60, .26, .20, .11, .06), (.63, .28, -.20, .10, .055),
               (.62, .32, -.55, .07, .04), (.58, .34, -.72, .004, .006)],
              outward=(1, .4, 0), wrap=.4, grooves=4, sides=24, tint=1.0)
    # the side braid: from behind the left ear over the left shoulder, plaits alternating
    start, end = (-.58, .12, .30), (-.60, BRAID_Y, -1.30)     # over the front of the left shoulder: reads head-on
    n = 13
    for k in range(n):
        f0, f1 = k / n, (k + 1.25) / n
        p0 = [start[i] + (end[i] - start[i]) * f0 for i in range(3)]
        p1 = [start[i] + (end[i] - start[i]) * f1 for i in range(3)]
        side = .05 * (1 if k % 2 else -1)
        mid = [(p0[i] + p1[i]) / 2 for i in range(3)]
        hair.lock([(p0[0] + side, p0[1], p0[2], .035, .03), (mid[0] - side * .4, mid[1] + .05, mid[2], .12, .085),
                   (p1[0] - side, p1[1], p1[2], .03, .02)],
                  outward=(-.6, .8, 0), grooves=3, steps=8, sides=16, tint=1.03 if k % 2 else .93)
    hair.lock([(end[0], end[1], end[2] + .05, .05, .04), (end[0] - .03, end[1] + .04, end[2] - .14, .10, .06),
               (end[0] - .04, end[1] + .03, end[2] - .32, .004, .006)],
              outward=(-.6, .8, 0), grooves=4, steps=10, sides=18, tint=1.0)
    return hair


def _iris_ribbon(head, color="#3F8F5C"):
    """A green ribbon bow at the end of the braid."""
    r = H._HairMesh(head, color, None, None)
    cx, cy, cz = -.60, BRAID_Y + .04, -1.30
    for sg in (-1, 1):
        r.lock([(cx, cy, cz, .03, .02), (cx + sg * .10, cy + .05, cz + .07, .07, .04), (cx + sg * .17, cy + .03, cz + .01, .004, .006)],
               outward=(-.6, .8, 0), grooves=1, steps=8, sides=12)
        r.lock([(cx, cy, cz, .03, .02), (cx + sg * .06, cy + .06, cz - .12, .04, .02), (cx + sg * .09, cy + .05, cz - .22, .004, .005)],
               outward=(-.6, .8, 0), grooves=0, steps=6, sides=10)
    return r


def _iris_pin(head, color="#F7EFE0"):
    """A five-petal flower pin above the right ear."""
    pin = H._HairMesh(head, color, None, None)
    cx, cy, cz = .60, .26, .40
    for k in range(5):
        a = k * 2 * math.pi / 5
        dy, dz = math.cos(a), math.sin(a)
        pin.lock([(cx + .01, cy, cz, .03, .02), (cx + .04, cy + .08 * dy, cz + .08 * dz, .07, .04),
                  (cx + .03, cy + .16 * dy, cz + .16 * dz, .004, .006)],
                 outward=(1, 0, 0), grooves=1, steps=8, sides=14, tint=1.0 - .05 * (k % 2))
    return pin


def _iris_pin_centre(head, color="#E07A5F"):
    c = H._HairMesh(head, color, None, None)
    c.lock([(.62, .25, .40, .03, .03), (.65, .26, .40, .05, .04), (.66, .27, .40, .004, .005)],
           outward=(1, 0, 0), grooves=0, steps=6, sides=12)
    return c


STYLES = {"hair-s02-elio-quiff": _elio, "hair-s02-iris-braid": _iris}


def extras(hair_id, head_variant, collection, name):
    """Second objects that belong to a hairstyle (pins, ties). -> [objects]"""
    if hair_id == "hair-s02-iris-braid":
        return [_iris_pin(head_variant).object(collection, name + " flower pin", "#F7EFE0", "painted_metal"),
                _iris_pin_centre(head_variant).object(collection, name + " pin centre", "#E07A5F", "painted_metal"),
                _iris_ribbon(head_variant).object(collection, name + " braid ribbon", "#3F8F5C", "cotton")]
    return []
