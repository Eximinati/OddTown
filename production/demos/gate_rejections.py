"""Test G: the commercial gate must REFUSE each of these. Works only on temp copies; assets/manifest.json is never written.
Run:  python production/demos/gate_rejections.py [--out renders/phase_2/oddtown_gate/report.json]
Exit 0 only if every case was refused for the stated reason and the one control case was accepted."""
import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "bounce/core"), str(ROOT / "audio_tools")]
import provenance as P  # noqa: E402
import make_voice  # noqa: E402


def sha(b):
    import hashlib
    return hashlib.sha256(b).hexdigest()


def main():
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "renders/phase_2/oddtown_gate/report.json"
    man = P.Manifest()
    tmp = Path(tempfile.mkdtemp()).resolve()
    cases = []

    def case(name, got, expect_refused, reason_has=""):
        refused = bool(got)
        ok = refused == expect_refused and (not reason_has or reason_has.lower() in str(got).lower())
        cases.append(dict(case=name, expected="refused" if expect_refused else "accepted", result=("refused: " + str(got)[:230]) if refused else "accepted", pass_=ok))

    def clip_with(provider, rights=None, tamper=False, name="c"):
        d = tmp / name
        (d / "audio").mkdir(parents=True)
        if provider == "user-supplied":
            src = tmp / (name + ".wav")
            src.write_bytes(b"RIFFmyvoice")
            make_voice.register_own_audio(str(src), str(d / "audio"), rights)
        else:
            raw = d / "audio" / "vo_raw.wav"
            raw.write_bytes(b"RIFFfake")
            (d / "audio" / "voice_provenance.json").write_text(json.dumps({"provider": provider, "voice": "x", "sha256": sha(b"RIFFfake")}))
        if tamper:
            (d / "audio" / "vo_raw.wav").write_bytes(b"RIFFother")
        return d

    case("preview-only cloud voice (edge)", P.check_voice(man, clip_with("edge", name="a")), True, "edge")
    case("local voice not yet cleared (kokoro)", P.check_voice(man, clip_with("kokoro", name="b")), True, "candidate")
    case("own recording without the user's rights statement", P.check_voice(man, clip_with("user-supplied", None, name="c1")), True, "rights statement")
    case("own recording, then the file is swapped", P.check_voice(man, clip_with("user-supplied", "I recorded this and own it", tamper=True, name="c2")), True, "changed")
    case("narration provenance written by someone other than the user", None, False)   # replaced below
    d = clip_with("user-supplied", "I recorded this and own it", name="c3")
    side = d / "audio" / "voice_provenance.json"
    rec = json.loads(side.read_text())
    rec["attested_by"] = "assistant"
    side.write_text(json.dumps(rec))
    cases.pop()
    case("rights statement not attributed to the user", P.check_voice(man, d), True, "rights statement")
    case("legacy Roblox-origin avatar", P.check_actor(man, "classic:builderman"), True, "legacy Roblox")
    case("invented Style 02 actor with no record", P.check_actor(man, "s02:ghost"), True, "no Style 02 identity")
    case("set with no cleared environment entry", P.check_set(man, "dining_room"), True, "no cleared environment")
    mus = tmp / "m"
    (mus / "audio").mkdir(parents=True)
    (mus / "audio" / "music.mp3").write_bytes(b"ID3unknown-track")
    case("music file nobody recorded", P.check_music(man, mus), True, "not recorded as cleared")
    # an asset file changed after review: use a temp copy of one locked file with a wrong hash
    root2 = (tmp / "root2").resolve()
    (root2 / "assets" / "sfx").mkdir(parents=True)
    src = next((ROOT / "assets" / "sfx").glob("*.wav"))
    shutil.copyfile(src, root2 / "assets" / "sfx" / src.name)
    (root2 / "assets" / "sfx" / src.name).write_bytes(src.read_bytes() + b"x")
    shutil.copyfile(ROOT / "assets" / "manifest.json", root2 / "manifest.json")
    shutil.copyfile(ROOT / "assets" / "provenance_lock.json", root2 / "lock.json")
    m2 = P.Manifest(path=root2 / "manifest.json", root=root2, lock=root2 / "lock.json")
    case("cleared sound file edited after review (hash no longer matches the lock)", P.check_path(m2, root2 / "assets" / "sfx" / src.name), True, "changed since")
    # controls
    case("CONTROL: Style 02 cast member Nora", P.check_actor(man, "s02:nora"), False)
    case("CONTROL: classroom set", P.check_set(man, "classroom"), False)
    case("CONTROL: user voice with a real statement and untouched file", P.check_voice(man, clip_with("user-supplied", "I recorded this and own it", name="c4")), False)
    # complete fixture: prepared vo.wav + vo_attest.json, so the attestation chain is really exercised (accepted, then tampered)
    d5 = clip_with("user-supplied", "I recorded this and own it", name="c5")
    vo = d5 / "audio" / "vo.wav"
    vo.write_bytes(b"RIFFprepared")
    (d5 / "audio" / "vo_attest.json").write_text(json.dumps({"raw_sha256": P.sha256_file(d5 / "audio" / "vo_raw.wav"), "vo_sha256": P.sha256_file(vo)}))
    case("CONTROL: user voice with prepared audio and attestation", P.check_voice(man, d5), False)
    vo.write_bytes(b"RIFFedited-after-prep")
    case("prepared narration edited after attestation", P.check_voice(man, d5), True, "prepared version")
    d6 = clip_with("user-supplied", "I recorded this and own it", name="c6")
    side = d6 / "audio" / "voice_provenance.json"
    rec = json.loads(side.read_text())
    rec["rights_attestation"] = None
    side.write_text(json.dumps(rec))
    case("rights statement of null (not text)", P.check_voice(man, d6), True, "rights statement")
    try:
        make_voice.register_own_audio(str(tmp / "c6.wav"), str(tmp / "z"), "I do not own this recording")
        case("rights statement that says the opposite", None, True)
    except ValueError as e:
        case("rights statement that says the opposite", str(e), True, "do NOT have the rights")
    shutil.rmtree(tmp, ignore_errors=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(note="temp manifests/clips only; assets/manifest.json untouched", cases=cases), indent=1), encoding="utf-8")
    for c in cases:
        print(("PASS " if c["pass_"] else "FAIL ") + c["case"] + " -> " + c["result"][:110])
    return 0 if all(c["pass_"] for c in cases) else 1


if __name__ == "__main__":
    sys.exit(main())
