"""Make the narration for a video: <clip>/audio/vo_raw.(mp3|wav), from the clip's script.txt.

    python audio_tools/make_voice.py <clip_dir>                 use the voice picked in settings.json
    python audio_tools/make_voice.py <clip_dir> --provider kokoro --voice am_puck
    python audio_tools/make_voice.py --list [provider]          show some voices you can pick

Three ways to make the voice (pick one in settings.json -> "voice" -> "provider"):

    edge        FREE. Microsoft's online voices (no account, no key). Needs internet.     (default)
    kokoro      FREE. Runs on your own computer, works offline. Downloads ~340 MB the first time.
    elevenlabs  The best voices. Needs an ElevenLabs key in keys.env (free plan: about 10 minutes a month).

If the picked one fails, the free ones are tried next, so you always get a voice.
"""
import argparse
import asyncio
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import settings  # noqa: E402

DEFAULT_VOICE = {"edge": "en-US-AndrewNeural", "kokoro": "am_puck", "elevenlabs": "TX3LPaxmHKxFdv7VOQHJ"}
SOME_VOICES = {
    "edge": ["en-US-AndrewNeural (young man, default)", "en-US-BrianNeural (relaxed man)",
             "en-US-ChristopherNeural (deep man)", "en-US-EricNeural (bright man)", "en-US-AvaNeural (young woman)",
             "en-US-JennyNeural (friendly woman)", "en-US-AnaNeural (kid girl)", "en-GB-RyanNeural (British man)",
             "...all of them: python -m edge_tts --list-voices"],
    "kokoro": ["am_puck (young man, default)", "am_michael (man)", "am_adam (deep man)", "am_echo (man)",
               "af_heart (woman)", "af_bella (woman)", "af_nicole (soft woman)", "bm_george (British man)"],
    "elevenlabs": ["TX3LPaxmHKxFdv7VOQHJ (Liam, default)", "pNInz6obpgDQGcFmaJgB (Adam)",
                   "ErXwobaYiN019PkySvjV (Antoni)", "...or paste any voice id from elevenlabs.io/app/voice-library"],
}
KOKORO_DIR = os.path.join(os.path.expanduser("~"), ".cache", "kokoro")
KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
KOKORO_SHA256 = {   # the bytes reviewed on 2026-12-05 (docs/phase_2/kokoro_review.md); a different download is refused
    "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def edge(text, voice, speed, out_dir):
    import edge_tts
    rate = "%+d%%" % round((speed - 1.0) * 100)
    path = os.path.join(out_dir, "vo_raw.mp3")
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate).save(path))
    if os.path.getsize(path) < 2000:
        raise RuntimeError("Microsoft sent back an empty voice file")
    return path


def kokoro_ready():
    return all(os.path.exists(os.path.join(KOKORO_DIR, f)) for f in KOKORO_FILES)


def kokoro_download():
    os.makedirs(KOKORO_DIR, exist_ok=True)
    for name, url in KOKORO_FILES.items():
        dst = os.path.join(KOKORO_DIR, name)
        if not os.path.exists(dst):
            print("downloading the free Kokoro voice model (%s, one time only)..." % name)
            urllib.request.urlretrieve(url, dst + ".part")
            got = _sha256(dst + ".part")
            if got != KOKORO_SHA256[name]:              # OT-SEC-02: never use a model file that is not the reviewed one
                os.remove(dst + ".part")
                raise RuntimeError("%s does not match the reviewed file (sha256 %s..., expected %s...); not installed"
                                   % (name, got[:12], KOKORO_SHA256[name][:12]))
            os.replace(dst + ".part", dst)


def kokoro(text, voice, speed, out_dir):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    kokoro_download()
    tts = Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))
    samples, sr = tts.create(text, voice=voice, speed=float(speed), lang="en-us")
    path = os.path.join(out_dir, "vo_raw.wav")
    sf.write(path, np.asarray(samples, dtype=np.float32), sr)
    return path


def elevenlabs(text, voice, speed, out_dir):
    key = settings.key("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("no ELEVENLABS_API_KEY in keys.env")
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/text-to-speech/%s" % voice,
        data=json.dumps(dict(text=text, model_id="eleven_multilingual_v2",
                             voice_settings=dict(stability=0.45, similarity_boost=0.8,
                                                 speed=max(0.7, min(1.2, speed))))).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    path = os.path.join(out_dir, "vo_raw.mp3")
    try:
        data = urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        raise RuntimeError("ElevenLabs said no (HTTP %d): %s" % (e.code, e.read()[:300].decode("utf8", "replace")))
    open(path, "wb").write(data)
    return path


PROVIDERS = dict(edge=edge, kokoro=kokoro, elevenlabs=elevenlabs)


def _write_provenance(out_dir, path, provider, voice, fell_back):
    """Records which provider REALLY made this file (a failed first choice falls back silently), so the commercial gate
    (bounce/core/provenance.py) can judge it. For Kokoro it also records the exact model and voice-pack files."""
    import hashlib
    with open(path, "rb") as audio:
        h = hashlib.sha256(audio.read()).hexdigest()
    rec = {"provider": provider, "voice": voice, "sha256": h, "fell_back_from_first_choice": fell_back}
    if provider == "kokoro":
        rec["voice_files"] = {}
        for name in KOKORO_FILES:
            with open(os.path.join(KOKORO_DIR, name), "rb") as model:
                rec["voice_files"][name] = hashlib.sha256(model.read()).hexdigest()
    with open(os.path.join(out_dir, "voice_provenance.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)


_NEGATIONS = ("not ", "n't", " no ", "never", "without", "someone else", "somebody else", "don't", "do not")


def rights_problem(statement):
    """A rights statement must be the USER's own words saying they recorded it / may use it. Code cannot judge the law, but it can
    refuse text that is empty, tiny, not text, or plainly says the opposite. -> None when it is acceptable as a statement."""
    if not isinstance(statement, str) or len(statement.strip()) < 12:
        return "the rights statement must be your own sentence (at least a few words), e.g. \"I recorded this myself and I own it\""
    low = " " + statement.lower() + " "
    if any(n in low for n in _NEGATIONS):
        return "that rights statement says you do NOT have the rights (or is unclear): say plainly who recorded it and that you may use it"
    return None


def register_own_audio(src, dest_audio_dir, rights_statement=None):
    """The user's OWN recording (bring-your-own audio). Copies it to <dest>/vo_raw.<ext> and writes voice_provenance.json.
    `rights_statement` must be words the USER gave (e.g. "I recorded this myself and own it"). Nobody else may write it: without
    it the provenance says so and the commercial gate refuses the narration (diagnostic previews still work)."""
    import datetime
    import hashlib
    import shutil
    ext = os.path.splitext(src)[1].lower()
    if ext not in (".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"):
        raise ValueError("own audio must be mp3, wav, m4a, ogg, flac or aac, not %r" % ext)
    why = rights_problem(rights_statement) if rights_statement is not None else None
    if why:
        raise ValueError(why)
    os.makedirs(dest_audio_dir, exist_ok=True)
    dst = os.path.join(dest_audio_dir, "vo_raw" + ext)
    shutil.copyfile(src, dst)
    with open(dst, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    rec = {"provider": "user-supplied", "voice": "user recording", "sha256": h, "fell_back_from_first_choice": False,
           "source_file_name": os.path.basename(src)}
    if rights_statement and rights_statement.strip():
        rec["rights_attestation"] = rights_statement.strip()
        rec["attested_by"] = "user"
        rec["attested_sha256"] = h                    # the statement is about THIS recording only
        rec["attested_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    with open(os.path.join(dest_audio_dir, "voice_provenance.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
    return dst


IMPORT_PROVIDERS = ("google-ai-studio", "fish-audio", "elevenlabs")   # production imports (files the user generated)


def register_import(provider, src, dest_audio_dir, voice=None):
    """A narration the user generated with a production provider and downloaded: recorded as that provider, never as
    their own recording. Commercial use still needs attach_usage_evidence (the plan and terms it was made under)."""
    import shutil
    if provider not in IMPORT_PROVIDERS:
        raise ValueError("import provider must be one of %s, not %r" % (", ".join(IMPORT_PROVIDERS), provider))
    ext = os.path.splitext(src)[1].lower()
    if ext not in (".mp3", ".wav"):
        raise ValueError("the %s download is a .wav or .mp3, not %r" % (provider, ext))
    os.makedirs(dest_audio_dir, exist_ok=True)
    dst = os.path.join(dest_audio_dir, "vo_raw" + ext)
    shutil.copyfile(src, dst)
    _write_provenance(dest_audio_dir, dst, provider, voice, False)
    return dst


def register_google(src, dest_audio_dir, voice="Leda"):
    """A narration the user generated in Google AI Studio and downloaded."""
    return register_import("google-ai-studio", src, dest_audio_dir, voice)


def attach_usage_evidence(audio_dir, plan, evidence_file, terms_ref=""):
    """Record, next to an imported narration, the provider plan it was made under and a saved copy of the evidence
    (a screenshot or PDF of the plan / licence page). The commercial gate accepts a production-import voice only with
    this record (bounce/core/provenance.py check_voice); nothing here decides that the terms allow commercial use."""
    import hashlib
    import shutil
    side = os.path.join(audio_dir, "voice_provenance.json")
    with open(side, encoding="utf-8") as f:
        rec = json.load(f)
    if rec.get("provider") not in IMPORT_PROVIDERS:
        raise ValueError("usage evidence is for production imports (%s), not %r" % (", ".join(IMPORT_PROVIDERS), rec.get("provider")))
    if not isinstance(plan, str) or len(plan.strip()) < 3:
        raise ValueError("name the provider plan the voice was made under (for example \"Creator, monthly\")")
    if not os.path.isfile(evidence_file):
        raise ValueError("evidence file not found: %s" % evidence_file)
    folder = os.path.join(audio_dir, "usage_evidence")
    os.makedirs(folder, exist_ok=True)
    kept = os.path.join(folder, os.path.basename(evidence_file))
    if os.path.abspath(kept) != os.path.abspath(evidence_file):
        shutil.copyfile(evidence_file, kept)
    with open(kept, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    rec["usage_evidence"] = {"plan": plan.strip(), "terms_ref": str(terms_ref or "").strip(),
                             "evidence_file": "usage_evidence/" + os.path.basename(kept), "evidence_sha256": digest,
                             "recorded_by": "user"}
    with open(side, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
    return rec["usage_evidence"]


def make(clip, provider=None, voice=None, speed=None, dest=None):
    """Writes into a scratch folder first: a failed or interrupted run never destroys the existing narration.
    dest: put the new voice in this folder instead of <clip>/audio (the transactional `voice` command stages there)."""
    import shutil
    cfg = settings.load()["voice"]
    provider = provider or cfg.get("provider", "edge")
    speed = float(speed or cfg.get("speed", 1.1))
    with open(os.path.join(clip, "script.txt"), encoding="utf8") as f:
        text = f.read().strip()
    out_dir = dest or os.path.join(clip, "audio")
    os.makedirs(out_dir, exist_ok=True)
    scratch = os.path.join(out_dir, ".new_voice")
    order = [provider] + [p for p in ("edge", "kokoro") if p != provider]
    for i, p in enumerate(order):
        v = (voice or cfg.get(p + "_voice")) if i == 0 else cfg.get(p + "_voice")
        v = (v or DEFAULT_VOICE[p]).split(" ")[0]
        shutil.rmtree(scratch, ignore_errors=True)
        os.makedirs(scratch)
        try:
            path = PROVIDERS[p](text, v, speed, scratch)
            _write_provenance(scratch, path, p, v, i > 0)
        except Exception as e:  # noqa: BLE001  (try the next free one)
            print("the %s voice did not work: %s" % (p, e))
            continue
        for old in list(os.listdir(out_dir)):
            if old.startswith("vo_raw") or old in ("voice_provenance.json", "vo_attest.json"):
                os.remove(os.path.join(out_dir, old))
        final = os.path.join(out_dir, os.path.basename(path))
        shutil.move(path, final)
        shutil.move(os.path.join(scratch, "voice_provenance.json"), os.path.join(out_dir, "voice_provenance.json"))
        shutil.rmtree(scratch, ignore_errors=True)
        print("voice made with %s (%s) -> %s" % (p, v, final))
        return final
    shutil.rmtree(scratch, ignore_errors=True)
    sys.exit("No voice could be made (your old narration, if any, was left alone). Check your internet, or record yourself and save it as "
             + os.path.join(out_dir, "vo_raw.mp3"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip", nargs="?")
    ap.add_argument("--provider", choices=list(PROVIDERS))
    ap.add_argument("--voice")
    ap.add_argument("--speed", type=float)
    ap.add_argument("--list", nargs="?", const="all")
    ap.add_argument("--attach-evidence", metavar="FILE",
                    help="for an imported production voice: a saved copy of the plan / licence page it was made under")
    ap.add_argument("--plan", help="with --attach-evidence: the provider plan, in your words")
    ap.add_argument("--terms", default="", help="with --attach-evidence: where the terms are (page address or note)")
    a = ap.parse_args()
    if a.attach_evidence:
        if not a.clip:
            ap.error("give the clip folder")
        print(attach_usage_evidence(os.path.join(a.clip, "audio"), a.plan, a.attach_evidence, a.terms))
        return
    if a.list:
        for p, vs in SOME_VOICES.items():
            if a.list in ("all", p):
                print(p + ":")
                for v in vs:
                    print("   " + v)
        return
    if not a.clip:
        ap.error("give the clip folder, e.g. bounce/clips/my_video")
    make(a.clip, a.provider, a.voice, a.speed)


if __name__ == "__main__":
    main()
