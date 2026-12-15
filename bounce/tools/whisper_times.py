"""Word timings from Whisper, when it is installed and its model is already on this computer (nothing is downloaded).

Much steadier than forced alignment on lively or AI-made narration. `vo_prep.py` uses it and falls back quietly to
its own aligner when Whisper is missing.
"""
import difflib
import re

MODEL = "small.en"


def _norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def merge(words, heard, duration):
    """Script `words` + Whisper's [(word, start, end)] -> [[start, end]] per script word, in order, never overlapping.
    Words Whisper wrote differently or left out share the time between their neighbours."""
    times = [None] * len(words)

    def spread(i1, i2, a, b):
        sizes = [max(2, len(_norm(words[i]))) for i in range(i1, i2)]
        t = a
        for i, x in zip(range(i1, i2), sizes):
            end = t + (b - a) * x / sum(sizes)
            times[i] = [t, end]
            t = end

    match = difflib.SequenceMatcher(None, [_norm(x) for x in words], [_norm(w) for w, _a, _b in heard], autojunk=False)
    for op, i1, i2, j1, j2 in match.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                times[i1 + k] = [heard[j1 + k][1], heard[j1 + k][2]]
        elif op == "replace":
            spread(i1, i2, heard[j1][1], heard[j2 - 1][2])
    i = 0
    while i < len(words):
        if times[i]:
            i += 1
            continue
        j = i
        while j < len(words) and not times[j]:
            j += 1
        a = times[i - 1][1] if i else 0.0
        b = times[j][0] if j < len(words) else duration
        if b - a < 0.25 * (j - i):                       # a neighbour was stretched over them: take some back
            if i and times[i - 1][1] - times[i - 1][0] > 0.5:
                a = times[i - 1][0] + (times[i - 1][1] - times[i - 1][0]) * 0.55
                times[i - 1][1] = a
            if j < len(words) and times[j][1] - times[j][0] > 0.5:
                b = times[j][0] + (times[j][1] - times[j][0]) * 0.45
                times[j][0] = b
        spread(i, j, a, max(b, a + 0.06 * (j - i)))
        i = j
    for k in range(len(words)):
        times[k][0] = min(max(times[k][0], times[k - 1][0] + 0.02 if k else 0.0), max(0.0, duration - 0.06))
        times[k][1] = min(duration, max(times[k][1], times[k][0] + 0.06))
        if k and times[k - 1][1] > times[k][0]:
            times[k - 1][1] = max(times[k - 1][0] + 0.02, times[k][0])
    return [[round(a, 3), round(b, 3)] for a, b in times]


def times(path, words, duration):
    """-> timings for the script words, or None (Whisper or its model is not here, or it heard something else)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:                                  # not installed: the caller keeps its own timings, quietly
        return None
    try:
        model = WhisperModel(MODEL, device="cpu", compute_type="int8", local_files_only=True)
        segments, _info = model.transcribe(path, word_timestamps=True, vad_filter=False, beam_size=5)
        heard = [(w.word.strip(), float(w.start), float(w.end)) for s in segments for w in (s.words or [])]
    except Exception as why:                             # noqa: BLE001  (optional, but never silent)
        print("Whisper could not time this voice (%s: %s): using the built-in aligner" % (type(why).__name__, str(why)[:100]))
        return None
    same = difflib.SequenceMatcher(None, [_norm(x) for x in words], [_norm(w) for w, _a, _b in heard], autojunk=False)
    if not heard or sum(block.size for block in same.get_matching_blocks()) < 0.8 * len(words):
        return None
    return merge(words, heard, duration)
