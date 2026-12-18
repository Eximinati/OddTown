"""Sky Gap (Moon Duty): the dark moon ground under a night sky that has torn open. A tall column of white light pours
through the tear; a ring of bright edge sits on the rim. Original geometry; sky is a plain night wall.
"""
import set_kit


def build(rng, lk):
    s = set_kit.Set("sgap", rng)
    s.box((0.0, -70.0, 40.0), (240.0, 2.0, 140.0), "#0b1026", emit=0.55)     # plain night sky (no painted scenery)
    s.paving(["#4b5058", "#40454d", "#565b63"], "#2b2f36", size=1.8, rough=0.9, jitter=0.2)

    # the tear: a tall slit of white light standing above the ground, with a soft bloom around it
    s.lit((0.0, -14.0, 13.0), (1.4, 0.5, 26.0), "#f8fafc", strength=3.2)
    s.glowtube([(-0.7, -14.0, 0.0), (-0.7, -14.0, 26.0)], 0.12, "#ffffff", strength=2.6)
    s.glowtube([(0.7, -14.0, 0.0), (0.7, -14.0, 26.0)], 0.12, "#ffffff", strength=2.6)
    s.soft((0.0, -15.0, 0.6), (6.0, 1.0, 1.2), "#dbeafe")
    s.point((0.0, -12.0, 6.0), "#e0f2fe", 3000, radius=0.5)
    s.build()
