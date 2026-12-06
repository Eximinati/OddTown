"""Transactional voice preparation: narration, its provenance sidecar, the prepared vo.wav, the word timings and the attest file
are staged in <clip>/.voice_txn and moved into place together. A failure before the READY marker leaves the clip exactly as it was;
a crash during the move is finished by recover() on the next run (and the gate fails closed if it is not: vo_attest.json binds
vo.wav to the raw file). Stdlib only."""
import json
import os
import shutil
from pathlib import Path

NAME = ".voice_txn"
AUDIO_FILES = ("voice_provenance.json", "vo.wav", "vo_attest.json")


def _sha(path):
    from bounce.core.provenance import sha256_file
    return sha256_file(path)


def _commit(clip):
    """Moves the staged generation into place. The OLD generation is parked in .voice_txn/old first and is put back if any step fails
    (for example a file held open on Windows), so the clip never ends up half new, half old. The staging folder is removed only
    after every file is in place."""
    clip = Path(clip)
    st = clip / NAME
    ready = json.loads((st / "READY").read_text(encoding="utf-8"))
    raw_name = ready["raw"]
    audio = clip / "audio"
    audio.mkdir(exist_ok=True)
    parked = st / "old"
    parked.mkdir(exist_ok=True)
    moves = []                                              # (live path, parked path or None, was_new)
    try:
        targets = [audio / old.name for old in audio.glob("vo_raw*") if old.name != raw_name]       # other-extension narration goes too
        for name in (raw_name,) + AUDIO_FILES:
            if (st / "audio" / name).exists():
                targets.append(audio / name)
        if (st / "timings.json").exists():
            targets.append(clip / "timings.json")
        for live in targets:
            if live.exists():
                keep = parked / ("%d_%s" % (len(moves), live.name))
                os.replace(live, keep)
                moves.append((live, keep))
        for name in (raw_name,) + AUDIO_FILES:
            src = st / "audio" / name
            if src.exists():
                os.replace(src, audio / name)
        if (st / "timings.json").exists():
            os.replace(st / "timings.json", clip / "timings.json")
    except BaseException:
        for live, keep in reversed(moves):                  # put the old generation back, drop anything new that landed
            try:
                if live.exists():
                    live.unlink()
                os.replace(keep, live)
            except OSError:
                pass
        (st / "READY").unlink(missing_ok=True)
        shutil.rmtree(st, ignore_errors=True)
        raise
    shutil.rmtree(st, ignore_errors=True)


def script_hash(path):
    import hashlib
    return hashlib.sha256(" ".join(Path(path).read_text(encoding="utf-8").split()).encode("utf-8")).hexdigest()


def _bind_script(st, fresh):
    """A narration belongs to ONE script. New narration is stamped with the script's hash; a kept narration must match it."""
    side = st / "audio" / "voice_provenance.json"
    rec = json.loads(side.read_text(encoding="utf-8")) if side.is_file() else {}
    now = script_hash(st / "script.txt")
    if fresh:
        rec["script_sha256"] = now
        side.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    elif rec.get("script_sha256") is None:
        if side.is_file():
            rec["script_sha256"] = now
            side.write_text(json.dumps(rec, indent=1), encoding="utf-8")
    elif rec.get("script_sha256") != now:
        raise RuntimeError("the script changed after this narration was made. Make the narration again "
                           "(voice --redo, or record the new script and use --own-audio).")


def recover(clip):
    """Finish a commit that was interrupted, or throw away a half-made staging folder. -> 'committed' | 'discarded' | None"""
    st = Path(clip) / NAME
    if not st.exists():
        return None
    if (st / "READY").exists():
        try:
            json.loads((st / "READY").read_text(encoding="utf-8"))["raw"]
        except (OSError, ValueError, KeyError, TypeError):     # a torn marker is not proof the staging is complete
            shutil.rmtree(st, ignore_errors=True)
            return "discarded"
        _commit(clip)
        return "committed"
    shutil.rmtree(st, ignore_errors=True)
    return "discarded"


def transact(clip, make_raw, prep):
    """make_raw(audio_dir) writes vo_raw.* + voice_provenance.json there (None: keep the clip's current narration).
    prep(staging_clip_dir) reads staging/audio/vo_raw.*, staging/script.txt and writes staging/audio/vo.wav + staging/timings.json."""
    clip = Path(clip)
    recover(clip)
    st = clip / NAME
    (st / "audio").mkdir(parents=True)
    try:
        if make_raw is not None:
            make_raw(st / "audio")
        else:
            for f in list((clip / "audio").glob("vo_raw*")) + [clip / "audio" / "voice_provenance.json"]:
                if f.exists():
                    shutil.copyfile(f, st / "audio" / f.name)
        raws = sorted((st / "audio").glob("vo_raw*"))
        if len(raws) != 1:
            raise RuntimeError("expected exactly one narration file, found %d" % len(raws))
        shutil.copyfile(clip / "script.txt", st / "script.txt")
        _bind_script(st, fresh=make_raw is not None)
        prep(st)
        prepared = st / "audio" / "vo.wav"
        if not prepared.is_file() or not (st / "timings.json").is_file():
            raise RuntimeError("voice preparation did not produce vo.wav and timings.json")
        (st / "audio" / "vo_attest.json").write_text(json.dumps({"raw_sha256": _sha(raws[0]), "vo_sha256": _sha(prepared)}),
                                                     encoding="utf-8")
        for tmp in ("_tmp.wav", "_tight.wav"):
            (st / "audio" / tmp).unlink(missing_ok=True)
        tmp = st / "READY.tmp"
        tmp.write_text(json.dumps({"raw": raws[0].name}), encoding="utf-8")
        os.replace(tmp, st / "READY")                       # all or nothing: READY either holds valid JSON or does not exist
    except BaseException:
        shutil.rmtree(st, ignore_errors=True)
        raise
    _commit(clip)
