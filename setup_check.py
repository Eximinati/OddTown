"""Checks that everything this project needs is on your computer, and fixes what it can.

    python setup_check.py           look only, change nothing (never installs or downloads)
    python setup_check.py --fix     also install what is missing (Python packages from requirements.lock, FFmpeg, Blender 3.6)
    python setup_check.py --kokoro  also set up the free offline voice (Kokoro, ~340 MB download)

Install Python packages inside a virtual environment (python -m venv .venv), not into the system Python.

Every line says OK, or what is wrong and exactly what to do about it.
"""
import argparse
import importlib
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
WIN, MAC = sys.platform == "win32", sys.platform == "darwin"

PACKAGES = [  # (import name, pip name, what it is for)
    ("numpy", "numpy", "maths"),
    ("scipy", "scipy", "sound"),
    ("PIL", "pillow", "pictures"),
    ("cv2", "opencv-python-headless", "video frames"),
    ("soundfile", "soundfile", "sound files"),
    ("pocketsphinx", "pocketsphinx", "lines the captions up with the voice"),
    ("edge_tts", "edge-tts", "the free voice"),
]

problems = []


def ok(msg):
    print("  [OK]        " + msg)


def bad(msg, fix):
    print("  [MISSING]   " + msg)
    print("              -> " + fix)
    problems.append(msg)


def note(msg):
    print("  [OPTIONAL]  " + msg)


def run(cmd, **kw):
    print("              running: " + " ".join(cmd))
    return subprocess.run(cmd, **kw).returncode == 0


def have_winget():
    return WIN and shutil.which("winget") is not None


def check_python():
    v = sys.version_info
    if v < (3, 11):                                   # hashlib.file_digest (segcache, videos) needs 3.11 (OT-SEC-01)
        bad("Python %d.%d is too old (need 3.11 or newer; 3.12 recommended)" % v[:2],
            "Install Python 3.12 from https://www.python.org/downloads/ (tick 'Add python.exe to PATH').")
    else:
        ok("Python %d.%d" % v[:2])
        if v < (3, 14):
            note("Python %d.%d cannot read zstd-compressed Roblox model files (rbx/ tools need 3.14); "
                 "videos are not affected" % v[:2])
    if sys.prefix == getattr(sys, "base_prefix", sys.prefix):
        note("not running inside a virtual environment: python -m venv .venv, activate it, then run this again")


def check_packages(fix):
    missing = []
    for mod, pip, why in PACKAGES:
        try:
            importlib.import_module(mod)
        except Exception:
            missing.append((mod, pip, why))
    if missing and fix:
        print("  installing Python packages: " + ", ".join(p for _, p, _ in missing))
        lock = os.path.join(ROOT, "requirements.lock")
        if os.path.isfile(lock):                      # the exact versions the test suite passed with (OT-SEC-02)
            run([sys.executable, "-m", "pip", "install", "-r", lock])
        else:
            run([sys.executable, "-m", "pip", "install"] + [p for _, p, _ in missing])
        importlib.invalidate_caches()
        missing = [m for m in missing if not _importable(m[0])]
    for mod, pip, why in missing:
        bad("Python package '%s' (%s)" % (pip, why), "Run:  python setup_check.py --fix")
    if not missing:
        ok("Python packages (%d)" % len(PACKAGES))


def _importable(mod):
    try:
        importlib.import_module(mod)
        return True
    except Exception:
        return False


def check_ffmpeg(fix):
    if shutil.which("ffmpeg"):
        return ok("FFmpeg (puts the video and sound together)")
    if fix:
        if have_winget():
            run(["winget", "install", "-e", "--id", "Gyan.FFmpeg", "--accept-source-agreements",
                 "--accept-package-agreements"])
        elif MAC and shutil.which("brew"):
            run(["brew", "install", "ffmpeg"])
        elif shutil.which("apt-get"):
            run(["sudo", "apt-get", "install", "-y", "ffmpeg"])
        if shutil.which("ffmpeg"):
            return ok("FFmpeg installed")
        if WIN:
            return bad("FFmpeg was installed but this window can't see it yet",
                       "Close this terminal (and Claude), open it again, and run the check again.")
    how = ("Run:  winget install Gyan.FFmpeg   (then close and reopen the terminal)" if WIN else
           "Run:  brew install ffmpeg" if MAC else "Run:  sudo apt-get install ffmpeg")
    bad("FFmpeg (puts the video and sound together)", how)


KNOWN_RELEASES = {"3.6": "3.6.23"}       # a pinned major.minor -> the exact release `--fix` may install (LTS builds only)


def install_version(pin):
    """The exact Blender release that `--fix` may install for this machine's "blender_version", or None when the pin does
    not name one (then nothing is installed automatically: a different version must never be installed silently)."""
    pin = str(pin or "").strip()
    if pin.count(".") == 2 and all(x.isdigit() for x in pin.split(".")):
        return pin
    return KNOWN_RELEASES.get(pin)


def check_blender(fix):
    import settings
    exe = settings.blender_exe(required=False)
    pin = settings.load().get("blender_version", "3.6")
    if not exe and fix:
        want = install_version(pin)
        if want is None:
            note("settings.json \"blender_version\" is %r, which names no exact release, so Blender is not installed "
                 "automatically. Install the version this machine should use from https://www.blender.org/download/ "
                 "(or set \"blender_version\" to an exact release such as \"3.6.23\")" % pin)
        elif have_winget():
            run(["winget", "install", "-e", "--id", "BlenderFoundation.Blender", "--version", want,
                 "--accept-source-agreements", "--accept-package-agreements"])
        else:
            note("install Blender %s yourself from https://download.blender.org/release/ (automatic install is only "
                 "available through winget on Windows, so the exact version can be guaranteed)" % want)
        exe = settings.blender_exe(required=False)
    if not exe:
        return bad("Blender (the free 3D program that draws the video)",
                   "Download it free from https://www.blender.org/download/ and install it with the normal "
                   "settings. Already installed somewhere unusual? Put its full path in settings.json under "
                   "\"blender\".")
    try:
        r = subprocess.run([exe, "-b", "--factory-startup", "--python-expr",
                            "import bpy;print('BLV', bpy.app.version_string)"],
                           capture_output=True, text=True, timeout=180)
        out = r.stdout or ""
        ver = next((l.split("BLV", 1)[1].strip() for l in out.splitlines() if l.startswith("BLV")), "?")
    except Exception as e:  # noqa: BLE001
        return bad("Blender at %s is installed but would not start (%s)" % (exe, e), "Reinstall Blender from blender.org.")
    parts = tuple(int(x) for x in ver.split(" ")[0].split(".") if x.isdigit()) or (0,)
    if parts == (0,):
        tail = ((r.stderr or out).strip().splitlines() or ["no output"])[-1][:160]
        return bad("Blender at %s started but its version could not be read (exit %s: %s)" % (exe, r.returncode, tail),
                   "Run it once by hand to see the error, or reinstall Blender %s." % pin)
    why = settings.version_problem(parts, pin)
    if why:
        return bad(why, "Install Blender %s from https://www.blender.org/download/ , or set \"blender_version\" in this "
                        "machine's settings.json to the version it should use." % (pin or "3.6 LTS or 5.x"))
    ok("Blender %s" % ver)


def check_voice(kokoro, fix=False):
    import settings
    cfg = settings.load()["voice"]
    p = cfg.get("provider", "edge")
    if p == "elevenlabs":
        if settings.key("ELEVENLABS_API_KEY"):
            ok("Voice: ElevenLabs (key found in keys.env)")
        else:
            bad("Voice is set to ElevenLabs but there is no key",
                "Put ELEVENLABS_API_KEY=... in keys.env, or set \"provider\": \"edge\" in settings.json (free).")
    elif p == "kokoro":
        kokoro = kokoro or fix
        if not kokoro:                                # look-only mode never installs or downloads (OT-SEC-02)
            if _importable("kokoro_onnx"):
                ok("Voice: Kokoro (offline)")
            else:
                bad("Voice is set to Kokoro but it is not installed", "Run:  python setup_check.py --kokoro")
            return
    else:
        ok("Voice: free Microsoft voice (%s)" % cfg.get("edge_voice"))
    if kokoro:
        if not _importable("kokoro_onnx"):
            run([sys.executable, "-m", "pip", "install", "kokoro-onnx"])
            importlib.invalidate_caches()
        if _importable("kokoro_onnx"):
            sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
            import make_voice
            make_voice.kokoro_download()
            ok("Offline voice (Kokoro) ready")
        else:
            bad("Offline voice (Kokoro) would not install on this Python",
                "Use the free Microsoft voice instead (the default), or install Python 3.12.")


def check_extras():
    import settings
    if settings.key("ROBLOX_API_KEY"):
        ok("Roblox API key found (you can use any Roblox clothing for new characters)")
    else:
        note("No Roblox API key: new characters can only mix the bundled clothes (that's fine). See CHARACTERS.md")
    roblox = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox", "Versions") if WIN else \
        "/Applications/Roblox.app" if MAC else ""
    if roblox and os.path.exists(roblox):
        ok("Roblox is installed (needed only to make new characters)")
    else:
        note("Roblox is not installed: you can still make videos; install it only to make new characters")


def make_personal_files():
    for src, dst in (("settings.example.json", "settings.json"), ("keys.example.env", "keys.env")):
        if not os.path.exists(os.path.join(ROOT, dst)) and os.path.exists(os.path.join(ROOT, src)):
            shutil.copy(os.path.join(ROOT, src), os.path.join(ROOT, dst))
            print("  made %s (your own settings; safe to edit)" % dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--kokoro", action="store_true")
    a = ap.parse_args()
    print("\nChecking your computer for the Town Story Engine...\n")
    make_personal_files()
    check_python()
    check_packages(a.fix)
    check_ffmpeg(a.fix)
    check_blender(a.fix)
    if not any("package" in p for p in problems):
        check_voice(a.kokoro, a.fix)
    check_extras()
    print()
    if problems:
        print("NOT READY YET: %d thing(s) to fix (see [MISSING] above)." % len(problems))
        if not a.fix:
            print("Tip: run  python setup_check.py --fix  to install them automatically.")
        sys.exit(1)
    print("ALL READY! Make the test video with:  python make_video.py demo")


if __name__ == "__main__":
    main()
