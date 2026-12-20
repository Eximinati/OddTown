"""Shared settings: settings.json (your choices), keys.env (your private keys), and where Blender is.

settings.json and keys.env live next to this file. Both are optional: anything missing uses the defaults below.
keys.env is never uploaded anywhere by these tools and is listed in .gitignore.
"""
import glob
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(ROOT, "settings.json")
KEYS = os.path.join(ROOT, "keys.env")

DEFAULTS = {
    "voice": {"provider": "edge", "speed": 1.0,      # natural pace; 1.1 reads 10 % faster
              "edge_voice": "en-US-AndrewNeural", "kokoro_voice": "am_puck", "elevenlabs_voice": "TX3LPaxmHKxFdv7VOQHJ"},
    "blender": "",
    "blender_version": "3.6",      # set per machine in its own settings.json: "3.6" (Intel HD 4600 and other old integrated
                                   # graphics), "5.3" or "5" (newer dedicated GPUs, cloud machines), "" = any supported version
    "render_jobs": 1,              # Blender processes inside one render command; raise only after checking free RAM
                                   # (each job holds about 1.3 GB). 1 is the safe default for 16 GB and a shared GPU.
    "gentle_gpu": False,           # true for old or unstable graphics cards: slower, much lighter on the card
    "gpu_pause_seconds": 0.5,      # rest after each frame in gentle mode
    "videos_folder": "",           # where finished videos are copied; empty = Videos/Oddtown in your home folder
}


def load():
    cfg = json.loads(json.dumps(DEFAULTS))
    if os.path.exists(SETTINGS):
        with open(SETTINGS, encoding="utf8") as f:
            mine = json.load(f)
        for k, v in mine.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    return cfg


def gpu_pause():
    """Seconds to rest the graphics card after each frame, or None when gentle mode is off.
    "gentle_gpu" in settings.json; the environment variable BOUNCE_GENTLE=1 or 0 overrides it."""
    cfg = load()
    on = os.environ.get("BOUNCE_GENTLE", "1" if cfg["gentle_gpu"] else "0") == "1"
    return max(0.0, float(cfg["gpu_pause_seconds"])) if on else None     # negative would switch gentle off


def key(name):
    """A key from the environment or from keys.env (lines like NAME=value). Never printed."""
    if os.environ.get(name):
        return os.environ[name].strip()
    if os.path.exists(KEYS):
        with open(KEYS, encoding="utf8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    if k.strip() == name and v.strip().strip('"'):
                        return v.strip().strip('"')
    return None


SUPPORTED_BLENDER = ((3, 6), (5,))   # what bounce/render/blender_render.py is written for; 4.x is refused


def _pin_parts(pin):
    return tuple(int(x) for x in str(pin or "").split(".") if x.isdigit())


def probe_version(path, pin=""):
    """-> ((major, minor, ...), None) or ((0,), "why the version could not be read"). The install folder name is used when
    it carries at least as many version parts as the pin ("Blender 3.6" is enough for pin "3.6"); an exact pin such as
    "3.6.23" in a folder that only says "3.6" runs `<blender> --version` (60 s limit) so the real release is checked."""
    v = _ver(path)
    if v != (0,) and len(v) >= len(_pin_parts(pin)):
        return v, None
    import re
    import subprocess
    try:
        r = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return (0,), "`%s --version` did not answer within 60 s" % path + _folder_note(v, pin)
    except OSError as e:
        return (0,), "`%s --version` could not start (%s)" % (path, e) + _folder_note(v, pin)
    m = re.search(r"Blender\s+(\d+)\.(\d+)(?:\.(\d+))?", r.stdout or "")
    if not m:
        tail = ((r.stderr or r.stdout or "").strip().splitlines() or ["no output"])[-1][:160]
        why = "`%s --version` printed no Blender version (exit %s: %s)" % (path, r.returncode, tail)
        if v != (0,):
            why += "; the install folder only says %s, which cannot confirm the exact pin %s" % (
                ".".join(map(str, v)), pin)
        return (0,), why
    return tuple(int(x) for x in m.groups() if x is not None), None


def _folder_note(v, pin):
    if v == (0,):
        return ""
    return "; the install folder only says %s, which cannot confirm the exact pin %s" % (".".join(map(str, v)), pin)


def blender_version(path):
    """(major, minor, ...) of a Blender executable, or (0,) when it cannot be read (see probe_version for why)."""
    return probe_version(path)[0]


def version_problem(version, pin):
    """None when this Blender may render here, else why not. version: tuple; pin: "3.6", "5", "" (any supported)."""
    if version == (0,):
        return "its version could not be read"
    shown = ".".join(str(x) for x in version)
    if not any(version[:len(s)] == s for s in SUPPORTED_BLENDER):
        return "Blender %s is not supported (the renderer is written for 3.6 LTS and 5.x)" % shown
    want = _pin_parts(pin)
    if want and version[:len(want)] != want:
        return "Blender %s is not the version pinned in settings.json (\"blender_version\": \"%s\")" % (shown, pin)
    return None


def blender_exe(required=True):
    """Find Blender: settings.json "blender", the BLENDER env var, PATH, then the usual install folders.

    Only a Blender whose version matches settings.json "blender_version" (default 3.6) is used, so a newer install
    never silently changes the look or crashes an old graphics card (OT-RND-04)."""
    cfg = load()
    pin = cfg.get("blender_version", "3.6")
    cands = [cfg.get("blender") or "", os.environ.get("BLENDER", ""), shutil.which("blender") or ""]
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("LOCALAPPDATA", "")):
            cands += sorted(glob.glob(os.path.join(base, "Blender Foundation", "Blender*", "blender.exe")),
                            key=_ver, reverse=True)
        cands += sorted(glob.glob(os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "WindowsApps",
                                               "BlenderFoundation.Blender*", "Blender", "blender.exe")), reverse=True)
        cands += sorted(glob.glob(r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"))
    elif sys.platform == "darwin":
        cands += ["/Applications/Blender.app/Contents/MacOS/Blender",
                  os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")]
    else:
        cands += ["/usr/bin/blender", "/snap/bin/blender"]
    refused = []
    for c in dict.fromkeys(cands):
        if c and os.path.isfile(c):
            version, probe_error = probe_version(c, pin)
            why = version_problem(version, pin)
            if why is None:
                return c
            refused.append("%s: %s" % (c, probe_error or why))
    if required:
        if refused:
            sys.exit("No usable Blender found:\n  " + "\n  ".join(refused) +
                     "\nInstall Blender %s LTS from https://www.blender.org/download/lts/ , or change \"blender_version\" "
                     "in settings.json if this machine is meant to render with another version." % (pin or "3.6"))
        sys.exit("Blender was not found. Install it free from https://www.blender.org/download/ "
                 "(or run: python setup_check.py) and try again.")
    return None


def _ver(path):
    import re
    m = re.search(r"Blender\s*([\d.]+)", path)
    return tuple(int(x) for x in m.group(1).split(".") if x) if m else (0,)
