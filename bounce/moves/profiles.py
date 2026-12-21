"""Genre-aware animation profiles (Phase 3B), built on the existing spring engine (anim.SPRING_DEFAULT/SPRING_CLASS).

    apply(actor, "cinematic")     springs, overlap (lag) and tempo for one actor
    apply_scene(S, "fantasy")     every actor in a scene; a scene or a shot may override per actor afterwards

    snappy     comedy, action: fast anticipation, strong overshoot (the original OddTown feel = anim defaults)
    cinematic  romance, drama: natural acceleration, restrained overshoot, longer overlap, slower tempo for holds
    fantasy    cinematic body, dramatic anticipation and bigger impacts on magic beats

`tempo` multiplies the onset times of emote.perform; `hold` is the default extra hold after an emotional line
(pacing rules in production/cards). Anything not named keeps the anim defaults, so existing videos are unchanged
unless a scene asks for a profile.
"""
import anim

F = anim.F30

PROFILES = {
    "snappy": dict(spring={}, lag={}, tempo=0.8, hold=0.2, anticipation=1.0, overshoot=1.0),
    "cinematic": dict(spring={"torso": (7 * F, 0.72), "head": (7 * F, 0.62), "larm": (8 * F, 0.66),
                              "rarm": (8 * F, 0.66), "lleg": (6 * F, 0.75), "rleg": (6 * F, 0.75),
                              "root.yaw": (8 * F, 0.8), "root.z": (6 * F, 0.8)},
                      lag={"head": 2 * F, "larm": 2.5 * F, "rarm": 2.5 * F}, tempo=1.25, hold=0.6,
                      anticipation=0.6, overshoot=0.5),
    "fantasy": dict(spring={"torso": (6 * F, 0.62), "head": (6 * F, 0.55), "larm": (7 * F, 0.58),
                            "rarm": (7 * F, 0.58), "lleg": (6 * F, 0.7), "rleg": (6 * F, 0.7),
                            "root.yaw": (7 * F, 0.75)},
                    lag={"head": 2 * F, "larm": 2 * F, "rarm": 2 * F}, tempo=1.1, hold=0.45,
                    anticipation=1.4, overshoot=0.8),
}
GENRE = {"romance": "cinematic", "romantic-fantasy": "fantasy", "fantasy": "fantasy", "drama": "cinematic",
         "comedy": "snappy", "action": "snappy", "school": "snappy"}


def resolve(name_or_genre):
    n = GENRE.get(name_or_genre, name_or_genre)
    if n not in PROFILES:
        raise ValueError("unknown animation profile %r (have: %s)" % (name_or_genre, ", ".join(PROFILES)))
    return n


def apply(actor, name):
    n = resolve(name)
    p = PROFILES[n]
    actor.spring.update(p["spring"])
    actor.lag.update(p["lag"])
    actor.tempo = p["tempo"]
    actor.profile_name = n
    return actor


def apply_scene(S, name):
    n = resolve(name)
    S.profile = n
    for a in S.actors:
        apply(a, n)
    return n
