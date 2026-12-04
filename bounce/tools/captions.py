"""Caption planning for story videos (Phase 1B): words + times -> caption items, kept apart from drawing (post.py).

    caps = captions.plan(words, times, duration, mode="phrase")       # [[t0, t1, "text", style], ...]

modes
  word    one lowercase word at a time (the Shorts style the engine started with)
  phrase  2-4 words per caption, broken at punctuation and pauses (>= 0.28 s), one *emphasised* content word each
  hybrid  phrases, but a short punchy line (<= 2 words ending a sentence) or an emphasised word alone gets its own caption
Captions never extend into the next phrase, and a gap longer than 0.6 s clears the screen. Text is as spoken (no rewording).
`subtitles(caps)` returns SRT text so subtitle files exist independently of the burned-in captions.
"""
import re

STOP = set("a an and are as at be but by for from had has have he her his i if in into is it its me my of on or our she so than "
           "that the their them then there they this to was we were what when which while who will with you your up out off".split())


def _clean(w):
    return w.strip('".,!?;:¿¡()[]')


def _emphasis(words):
    best, score = None, 0
    for i, w in enumerate(words):
        c = _clean(w).lower()
        if not c or c in STOP:
            continue
        sc = len(c) + (6 if c.isdigit() or re.match(r"^\d", c) else 0) + (2 if _clean(w).isupper() and len(c) > 1 else 0)
        if sc >= score:
            best, score = i, sc
    return best


def plan(words, times, duration, mode="word", max_words=4, pause=0.28, style=None):
    n = len(words)
    ends = [times[i + 1][0] if i + 1 < n else duration for i in range(n)]
    if mode == "word":
        return [[times[i][0], ends[i], _clean(words[i]).lower(), style or "word"] for i in range(n) if _clean(words[i])]
    groups, cur = [], []
    for i in range(n):
        cur.append(i)
        last = i + 1 == n
        gap = (times[i + 1][0] - times[i][1]) if (not last and len(times[i]) > 1) else 0.0
        end_punct = words[i].rstrip().endswith((".", "!", "?", ":", ";"))
        soft = words[i].rstrip().endswith(",")
        if last or end_punct or len(cur) >= max_words or (soft and len(cur) >= 2) or gap >= pause:
            groups.append(cur)
            cur = []
    caps = []
    for g in groups:
        ws = [words[i] for i in g]
        txt = [_clean(w) for w in ws]
        e = _emphasis(ws)
        if e is not None:
            txt[e] = "*" + txt[e] + "*"
        ends_sentence = words[g[-1]].rstrip().endswith((".", "!", "?"))
        t1 = ends[g[-1]]
        if mode == "hybrid" and len(g) <= 2 and ends_sentence and e is not None:
            txt = [t.upper() for t in txt]
        # a long silence after the phrase clears the screen
        t1 = min(t1, times[g[-1]][0] + (times[g[-1]][1] - times[g[-1]][0] if len(times[g[-1]]) > 1 else 0.5) + 0.6)
        caps.append([times[g[0]][0], t1, " ".join(txt), style or "phrase"])
    return caps


def subtitles(caps):
    def ts(t):
        h, rem = divmod(t, 3600)
        m, s = divmod(rem, 60)
        return ("%02d:%02d:%06.3f" % (h, m, s)).replace(".", ",")
    out = []
    for i, c in enumerate(caps, 1):
        out.append("%d\n%s --> %s\n%s\n" % (i, ts(c[0]), ts(c[1]), c[2].replace("*", "")))
    return "\n".join(out)
