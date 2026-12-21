"""Romance and romantic-fantasy Shorts (Phase 3B): story shape, retention checks, genre pacing, shot grammar,
light and atmosphere, and the sound layers, as data plus a few small functions. It adds no second engine: shots come
out as plan.json shot dicts for camera/cine.py, interactions are moves/interact.py, feelings moves/emote.py, eye
lines moves/gaze.py, motion profiles moves/profiles.py, foley tools/foley.py and the mix audio_tools/mix.py.

    import romance as R
    beats = R.template("confession", seconds=70)          # [{beat, t0, t1, ...}] a 60-80 s arc with its hook
    R.check(beats)                                         # retention warnings (empty list = nothing to fix)
    shots = R.shots(beats, ("elio", "iris"))               # plan.json shot dicts, line kept, eye lines matched
    R.light(beats, "petal_square")                         # look / lighting / atmosphere per beat
    R.sound(beats, "petal_square")                         # music cue, foley and ambience layers per beat

Nothing here promises reach: the checks catch the known reasons people swipe away (a slow first second, a long
stretch with no change, a payoff that never comes); they do not predict views.
"""

GENRES = {
    # shot length (s) for ordinary and emotional beats, the hook's limit, the longest stretch with no visual
    # change, and the moves/profiles.py motion profile
    "romance": dict(shot=(1.6, 3.2), emotional_hold=(2.8, 4.5), hook_max=2.0, max_still=3.5, profile="cinematic"),
    "romantic-fantasy": dict(shot=(1.5, 3.0), emotional_hold=(2.6, 4.2), hook_max=2.0, max_still=3.2,
                             profile="fantasy"),
    "romcom": dict(shot=(1.0, 2.4), emotional_hold=(2.0, 3.2), hook_max=1.5, max_still=2.8, profile="snappy"),
}

# Foley names are assets/sfx sample names (audio_tools/mix.py); tools/foley.py also adds cloth on every contact event.
# beat -> purpose, emotional (holds longer), shot grammar [(cine type, subject, look)], the interaction it usually
# carries, the light it wants and its sound. "a" and "b" are the two leads; "pair" both; "item" an insert subject.
BEATS = {
    "hook": dict(purpose="stop the swipe: the most charged moment of THIS story, shown first, mid-action",
                 emotional=False, grammar=[("close", "b", "a"), ("two_shot", "pair", None)],
                 interaction="catch_fall|reach_after|hold_hands", light="key", music="sting", foley=["whoosh"]),
    "setup": dict(purpose="who they are to each other, in one picture", emotional=False,
                  grammar=[("wide", "pair", None), ("medium", "a", "b")], light="key", music="soft"),
    "meet": dict(purpose="the first look: a glance held a beat too long", emotional=True,
                 grammar=[("medium_close", "a", "b"), ("reaction", "b", "a")], light="warm", music="soft"),
    "glance": dict(purpose="caught looking; one looks away, embarrassed", emotional=True,
                   grammar=[("reaction", "a", "b"), ("close", "b", "a")], feeling="shy", light="warm",
                   music="soft"),
    "touch": dict(purpose="the first contact: hands, a catch, a steadying arm", emotional=True,
                  grammar=[("two_shot", "pair", None), ("insert", "item", None), ("close", "b", "a")],
                  interaction="hold_hands|catch_fall|give", light="warm", music="swell", foley=["cloth"]),
    "obstacle": dict(purpose="what stands between them: a rival, a rule, a misunderstanding", emotional=False,
                     grammar=[("medium", "a", None), ("over_shoulder", "b", "a")], feeling="jealous|confused",
                     light="cool", music="tension"),
    "turn": dict(purpose="it goes wrong: the moment of hurt", emotional=True,
                 grammar=[("close", "b", None), ("wide", "pair", None)], feeling="heartbreak|sad",
                 interaction="reach_after", light="cool", music="silence"),
    "confession": dict(purpose="the words: over-the-shoulder back and forth, then the answer on a face",
                       emotional=True, grammar=[("over_shoulder", "a", "b"), ("over_shoulder", "b", "a"),
                                                ("close", "b", "a")], feeling="nervous|affection",
                       light="golden", music="swell"),
    "reveal": dict(purpose="fantasy: the magic shows itself (lanterns rise, a mark glows)", emotional=False,
                   grammar=[("low_angle", "pair", None), ("reveal", "item", None)], light="magic",
                   music="swell", foley=["sparkle"]),
    "embrace": dict(purpose="the payoff: a hug, head on a shoulder; the camera drifts back", emotional=True,
                    grammar=[("two_shot", "pair", None), ("pull_back", "pair", None)],
                    interaction="hug|head_on_shoulder", light="golden", music="swell", foley=["cloth"]),
    "loop": dict(purpose="last line or image echoes the hook, so the replay feels like a continuation",
                 emotional=False, grammar=[("medium_close", "b", "a")], light="golden", music="resolve"),
}

TEMPLATES = {
    # (beat, share of the runtime after the hook); every arc touches within the first third and pays off by 85 %
    "first_meeting": [("hook", 0), ("setup", .10), ("meet", .14), ("glance", .12), ("obstacle", .14),
                      ("touch", .16), ("confession", .16), ("embrace", .12), ("loop", .06)],
    "confession": [("hook", 0), ("setup", .08), ("glance", .12), ("touch", .14), ("obstacle", .14),
                   ("turn", .14), ("confession", .18), ("embrace", .14), ("loop", .06)],
    "fantasy_reveal": [("hook", 0), ("setup", .10), ("meet", .12), ("touch", .14), ("obstacle", .12),
                       ("reveal", .16), ("confession", .14), ("embrace", .16), ("loop", .06)],
}

ATMOSPHERE = {  # render/fx.py "motes" effects, placed on the pair: light particles that never hide a face
    "dust_motes": dict(kind="motes", mode="rise", n=14, color="#FFE6B0", intensity=0.35, spread=3.0, scale=0.6),
    "petals": dict(kind="motes", mode="fall", n=22, color="#F6C9D8", intensity=0.5, spread=3.5, scale=0.9),
    "fireflies": dict(kind="motes", mode="rise", n=20, color="#FFF2A0", intensity=1.2, spread=4.0, scale=0.5),
}
LIGHT = {  # light kind -> render look, lighting preset (render/lighting_presets.py), atmosphere (ATMOSPHERE)
    "key": dict(look="dusk_clear", lighting=None, atmosphere=None),
    "warm": dict(look="dusk_clear", lighting="warm_afternoon", atmosphere="dust_motes"),
    "golden": dict(look="dusk_clear", lighting="emotional_closeup", atmosphere="petals"),
    "cool": dict(look="moonlit", lighting="suspense", atmosphere=None),
    "magic": dict(look="moonlit", lighting="magical_discovery", atmosphere="fireflies"),
}
NIGHT_SETS = {"lanternfall": "magic"}           # sets whose best light is their own night

MUSIC = {  # cue -> what the score does; audio_tools/mix.py ducks every cue under speech (bed 21 dB under voice)
    "sting": "one short soft hit on the first frame (no drum), then into the bed",
    "soft": "piano or plucked strings, sparse, the bed most of the film sits on",
    "tension": "same key, sustained low strings, no melody",
    "silence": "the music drops out for the hurt; ambience and breath only",
    "swell": "the theme enters full on the touch or the words; duck only under speech",
    "resolve": "the theme's last phrase, ending on the loop line",
}


def _genre(genre):
    if genre not in GENRES:
        raise KeyError("unknown genre %r (known: %s)" % (genre, ", ".join(GENRES)))
    return GENRES[genre]


def template(kind="first_meeting", seconds=70.0, genre="romance"):
    """A timed beat list for a 60-80 s Short. -> [{beat, t0, t1, emotional, purpose}]"""
    if not 45 <= seconds <= 90:
        raise ValueError("romance Shorts here run 45-90 s (the pilot is 60-80 s)")
    g = _genre(genre)
    plan = TEMPLATES[kind]
    hook = g["hook_max"]
    rest = seconds - hook
    total = sum(s for _, s in plan)
    out, t = [], 0.0
    for name, share in plan:
        dur = hook if name == "hook" else rest * share / total
        b = BEATS[name]
        out.append(dict(beat=name, t0=round(t, 2), t1=round(t + dur, 2), emotional=b["emotional"],
                        purpose=b["purpose"]))
        t += dur
    out[-1]["t1"] = round(seconds, 2)
    return out


def check(beats, genre="romance"):
    """Retention warnings for a beat list (template() output, or beats with t0/t1 and optional "shots": [times]).
    -> [str]; an empty list means none of the known problems was found."""
    g = _genre(genre)
    w = []
    if not beats or beats[0]["beat"] != "hook":
        w.append("the film does not open on a hook beat")
    elif beats[0]["t1"] - beats[0]["t0"] > g["hook_max"] + 1e-6:
        w.append("the hook runs %.1f s; keep it under %.1f s" % (beats[0]["t1"] - beats[0]["t0"], g["hook_max"]))
    end = beats[-1]["t1"] if beats else 0
    names = [b["beat"] for b in beats]
    first_touch = next((b["t0"] for b in beats if b["beat"] in ("touch", "hook")
                        and BEATS[b["beat"]].get("interaction")), None)
    if first_touch is None or first_touch > end / 3 + 1e-6:
        w.append("no physical contact in the first third: show a touch, catch or reach early")
    payoff = next((b["t0"] for b in beats if b["beat"] in ("embrace", "confession", "reveal")), None)
    if payoff is None:
        w.append("there is no payoff beat (embrace, confession or reveal)")
    elif payoff > end * .85:
        w.append("the payoff starts after 85 % of the film; viewers leave before it")
    if names[-1:] != ["loop"]:
        w.append("the last beat is not a loop back to the hook")
    for b in beats:
        lim = g["emotional_hold"][1] if b.get("emotional") else g["max_still"]
        cuts = sorted([b["t0"]] + list(b.get("shots", [])) + [b["t1"]])
        gap = max(cuts[i + 1] - cuts[i] for i in range(len(cuts) - 1))
        if gap > lim + 1e-6 and b["beat"] != "hook":
            w.append("%s at %.1f s holds %.1f s with no cut or move change (limit %.1f s)" % (b["beat"], b["t0"],
                                                                                                gap, lim))
    return w


def shots(beats, cast, genre="romance"):
    """plan.json shot dicts for camera/cine.py. Keeps the line between the two leads (a stays on screen left all
    film), alternates over-the-shoulders, and matches eye lines with a "look" at the partner."""
    g = _genre(genre)
    a, b = cast
    who = {"a": a, "b": b, "pair": [a, b], "item": None}
    out = []
    for beat in beats:
        grammar = BEATS[beat["beat"]]["grammar"]
        span = beat["t1"] - beat["t0"]
        lo, hi = g["emotional_hold"] if beat.get("emotional") else g["shot"]
        n = max(1, min(len(grammar), int(span // lo) or 1))
        while span / n > hi and n < 6:
            n += 1
        times = [beat["t0"] + span * k / n for k in range(n)]
        cut_at = []
        for k, t in enumerate(times):
            kind, on, look = grammar[k % len(grammar)]
            subj = who[on] if on != "item" else "prop:%s_focus" % beat["beat"]
            sh = {"at": round(t, 2), "type": kind if kind != "over_shoulder" else "ots", "on": subj,
                  "beat": beat["beat"]}
            if kind == "over_shoulder":
                sh["over"] = who[look]
                sh["side"] = "right" if subj == a else "left"          # the line: a always screen left
            elif look:
                sh["look"] = who[look]
            out.append(sh)
            cut_at.append(t)
        beat["shots"] = cut_at[1:]
    return out


def light(beats, set_name):
    """Look, lighting preset and atmosphere per beat, from the beat's light kind and the set."""
    out = []
    for b in beats:
        kind = BEATS[b["beat"]]["light"]
        if set_name in NIGHT_SETS and kind in ("golden", "warm"):
            kind = NIGHT_SETS[set_name]
        spec = dict(LIGHT[kind])
        spec["fx"] = dict(ATMOSPHERE[spec["atmosphere"]], at=b["t0"], dur=b["t1"] - b["t0"]) if spec["atmosphere"] \
            else None
        out.append(dict(beat=b["beat"], t0=b["t0"], t1=b["t1"], **spec))
    return out


def sound(beats, set_name):
    """Layer plan per beat: ambience bed (from the set), music cue, beat foley. tools/foley.py adds the body foley
    from the bake (steps, cloth, contact); audio_tools/mix.py mixes and ducks."""
    import setinfo
    amb = setinfo.get(set_name).get("ambience")
    out = []
    for b in beats:
        spec = BEATS[b["beat"]]
        cue = spec["music"]
        out.append(dict(beat=b["beat"], t0=b["t0"], t1=b["t1"], ambience=amb, music=cue, music_note=MUSIC[cue],
                        foley=list(spec.get("foley", [])), duck_under_voice=cue != "silence"))
    return out
