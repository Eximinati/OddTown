"""Phase 3B hair for the two original romance leads (Style 02, head-local studs, +Y forward, z up; head top ~0.63).

    hair-s02-elio-quiff   short tapered sides, a tall swept-back quiff and one loose forelock over the brow
    hair-s02-iris-braid   long soft waves to the shoulder blades, a side braid over the left shoulder and a coral
                          flower pin (built as a second object, like the long-layered barrette)
Original designs; built with style02_hair's own lock and cap primitives.
"""
import math

import style02_hair as H

HAIR = {
    "hair-s02-elio-quiff": {"label": "Elio Swept Quiff", "heads": ["H1", "H2"], "headphones_ok": False},
    "hair-s02-iris-braid": {"label": "Iris Waves and Side Braid", "heads": ["H1", "H2"], "headphones_ok": False},
}


def _elio(head, color):
    line = H._hairline([.40, .42, .40, .33, .22, .15, .06, .07, -.06, -.17, -.24, -.26,
                        -.27, -.27, -.24, -.17, -.06, .07, .06, .15, .22, .32, .38, .41])

    def grain(a, z):
        x, y, _ = H._scalp(head, a, z)
        strength = min(1, max(0, (z - line(math.degrees(a))) * 9))
        weave = (.6 + .4 * math.sin(31 * y + 19 * x)) * math.cos(60 * x - 30 * y)
        return strength * (.012 + .006 * weave), strength * .05 * weave, 0

    hair = H._HairMesh(head, color, line, lambda a, z: .032 + grain(a, z)[0], grain)
    hair.cap()
    # The quiff: broad locks rise from the front hairline, crest above the head and sweep back to the crown.
    for i, x in enumerate((-.36, -.22, -.08, .06, .20, .34)):
        lean = .04 * (i - 2.5)
        hair.lock([(x, .40, .52, .03, .02), (x * 1.04, .52, .67, .10, .07), (x + lean, .42, .83, .13, .10),
                   (x * .92 + lean, .16, .88, .13, .09), (x * .82, -.12, .80, .09, .06),
                   (x * .70, -.32, .68, .004, .005)],
                  wrap=.45, grooves=4, sides=28, tint=.95 + .03 * (i % 3))
    # Swept sides lie back over the temples, above the short taper.
    for s in (-1, 1):
        hair.lock([(s * .42, .38, .50, .03, .015), (s * .55, .22, .60, .09, .045), (s * .60, -.05, .62, .10, .05),
                   (s * .52, -.30, .62, .07, .035), (s * .40, -.44, .58, .004, .005)],
                  outward=(s, 0, .4), wrap=.35, grooves=3, sides=22, tint=.97)
    # One loose forelock falls over the brow (his signature), curling at the tip.
    hair.lock([(.06, .52, .70, .02, .01), (.15, .63, .67, .06, .04), (.23, .69, .54, .055, .035),
               (.25, .68, .40, .04, .028), (.19, .66, .33, .02, .015), (.14, .655, .36, .004, .005)],
              outward=(0, 1, .2), wrap=.3, grooves=3, sides=22, tint=1.06)
    return hair


def _iris(head, color):
    hair = H._long(head, color)
    # Soft waves down the long fall: a gentle sideways ripple that grows towards the tips.
    for v in hair.verts:
        if v.z < .25:
            depth = min(1.0, (.25 - v.z) / 1.4)
            v.x += .045 * depth * math.sin(v.z * 7.5 + v.y * 2.0)
            v.y += .02 * depth * math.cos(v.z * 7.5)
    # The side braid: alternating plaits from the left temple over the left shoulder to a tie.
    start, end = (-.52, .30, .38), (-.66, .52, -.92)
    n = 11
    for k in range(n):
        f0, f1 = k / n, (k + 1.15) / n
        p0 = [start[i] + (end[i] - start[i]) * f0 for i in range(3)]
        p1 = [start[i] + (end[i] - start[i]) * f1 for i in range(3)]
        side = .035 * (1 if k % 2 else -1)
        mid = [(p0[i] + p1[i]) / 2 for i in range(3)]
        hair.lock([(p0[0] + side, p0[1], p0[2], .025, .02), (mid[0] - side * .3, mid[1] + .03, mid[2], .075, .05),
                   (p1[0] - side, p1[1], p1[2], .02, .015)],
                  outward=(-.6, .8, 0), grooves=2, steps=8, sides=16, tint=1.02 if k % 2 else .94)
    hair.lock([(end[0], end[1], end[2] + .02, .04, .03), (end[0] - .02, end[1] + .03, end[2] - .14, .07, .04),
               (end[0] - .03, end[1] + .02, end[2] - .26, .004, .005)],
              outward=(-.6, .8, 0), grooves=3, steps=10, sides=16, tint=1.0)
    return hair


def _iris_pin(head, color="#E07A5F"):
    """A five-petal flower pin above the right ear."""
    pin = H._HairMesh(head, color, None, None)
    cx, cy, cz = .60, .26, .40
    for k in range(5):
        a = k * 2 * math.pi / 5
        dy, dz = math.cos(a), math.sin(a)
        pin.lock([(cx + .01, cy, cz, .02, .015), (cx + .03, cy + .05 * dy, cz + .05 * dz, .045, .03),
                  (cx + .02, cy + .10 * dy, cz + .10 * dz, .004, .006)],
                 outward=(1, 0, 0), grooves=1, steps=8, sides=14, tint=1.0 - .05 * (k % 2))
    return pin


def _iris_pin_centre(head, color="#F2C14E"):
    c = H._HairMesh(head, color, None, None)
    c.lock([(.615, .25, .40, .02, .02), (.63, .26, .40, .035, .03), (.635, .27, .40, .004, .005)],
           outward=(1, 0, 0), grooves=0, steps=6, sides=12)
    return c


STYLES = {"hair-s02-elio-quiff": _elio, "hair-s02-iris-braid": _iris}


def extras(hair_id, head_variant, collection, name):
    """Second objects that belong to a hairstyle (pins, ties). -> [objects]"""
    if hair_id == "hair-s02-iris-braid":
        return [_iris_pin(head_variant).object(collection, name + " flower pin", "#E07A5F", "painted_metal"),
                _iris_pin_centre(head_variant).object(collection, name + " pin centre", "#F2C14E", "painted_metal")]
    return []
