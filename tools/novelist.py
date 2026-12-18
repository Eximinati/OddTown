"""Run the novelist as its own fresh AI, for tools that have no helper agents (Codex, OpenCode, Antigravity, Cursor).

    python tools/novelist.py <clip> --with codex|opencode|agy|claude     (use the tool you are running in)
    python tools/novelist.py <clip>                                       (no such command: prints what to do by hand)

A fresh process has read none of the engine, so it cannot shrink the story to fit what already exists.
Write bounce/clips/<clip>/bible/brief.md first. The finished bible is checked when it ends."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNNERS = {
    "claude": ["claude", "-p", "{p}", "--permission-mode", "acceptEdits"],
    "codex": ["codex", "exec", "--sandbox", "workspace-write", "--skip-git-repo-check", "{p}"],
    "opencode": ["opencode", "run", "{p}"],
    "agy": ["agy", "-p", "{p}", "--mode", "accept-edits"],
}


def prompt(clip):
    # one line, no quotes: Windows passes it through a .cmd launcher
    return ("Read .claude/agents/oddtown-novelist.md and follow it exactly for the clip %s. Read bounce/clips/%s/bible/brief.md first. "
            "Write only inside bounce/clips/%s/bible/. Do not run commands, draw anything or use git." % (clip, clip, clip))


def command(clip, tool):
    """-> the command to run, or None when that tool has no command line here."""
    exe = shutil.which(RUNNERS[tool][0]) if tool in RUNNERS else None
    return [exe] + [prompt(clip) if a == "{p}" else a for a in RUNNERS[tool][1:]] if exe else None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip")
    ap.add_argument("--with", dest="tool", choices=sorted(RUNNERS))
    a = ap.parse_args(argv)
    bible = ROOT / "bounce" / "clips" / a.clip / "bible"
    if not (bible / "brief.md").is_file():
        sys.exit("Write %s first (see production/workflows/story_bible.md)." % (bible / "brief.md"))
    cmd = command(a.clip, a.tool)
    if not cmd:
        print("Open a NEW, empty chat in your AI tool, in this folder, and paste this:\n\n  " + prompt(a.clip) +
              "\n\nWhen it has finished, come back here and run:  python tools/oddtown.py bible check " + a.clip)
        return 2
    for attempt in (1, 2):          # the second go is for fixing what the check found
        subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, timeout=1800)
        checked = subprocess.run([sys.executable, str(ROOT / "tools" / "oddtown.py"), "bible", "check", a.clip], cwd=ROOT,
                                 capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(checked.stdout + checked.stderr, flush=True)
        if not checked.returncode or attempt == 2:
            return checked.returncode
        (bible / "problems.txt").write_text(checked.stdout + checked.stderr, encoding="utf-8")
        cmd = command(a.clip, a.tool)
        cmd[cmd.index(prompt(a.clip))] = prompt(a.clip) + " Your files are already there: fix every problem listed in bounce/clips/%s/bible/problems.txt." % a.clip


if __name__ == "__main__":
    sys.exit(main())
