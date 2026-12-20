"""Read one section of a manual instead of the whole file (progressive disclosure).

    python tools/oddtown.py docs <file> --list                 headings with their sizes in bytes
    python tools/oddtown.py docs <file> --section "words"     the first section whose heading contains all the words

Markdown headings (#, ##, ###) start sections; a section runs to the next heading of the same or a higher level.
A Python file's module docstring counts as one section named "docstring".
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADING = re.compile(r"^(#{1,4})\s+(.*\S)\s*$", re.M)


def _path(name):
    p = (ROOT / name).resolve()
    if ROOT not in p.parents or not p.is_file():
        raise ValueError("no such file in the project: %s" % name)
    return p


def sections(name):
    """-> [(level, heading, start, end)] of a markdown file (character offsets), or the docstring of a .py file."""
    p = _path(name)
    text = p.read_text(encoding="utf8")
    if p.suffix == ".py":
        doc = ast.get_docstring(ast.parse(text)) or ""
        return [(1, "docstring", 0, len(doc))], doc
    found = [(len(m.group(1)), m.group(2), m.start()) for m in HEADING.finditer(text)]
    out = []
    for i, (level, head, start) in enumerate(found):
        end = len(text)
        for lv, _, st in found[i + 1:]:
            if lv <= level:
                end = st
                break
        out.append((level, head, start, end))
    return out, text


def listing(name):
    secs, text = sections(name)
    return "\n".join("%s%s  (%d bytes)" % ("  " * (lv - 1), head, len(text[a:b].encode("utf8"))) for lv, head, a, b in secs)


def section(name, words):
    secs, text = sections(name)
    want = [w.lower() for w in re.findall(r"[\w.-]+", words)]
    for lv, head, a, b in secs:
        h = head.lower()
        if all(w in h for w in want):
            return text[a:b].rstrip() + "\n"
    raise ValueError("no heading in %s contains %r. Headings:\n%s" % (name, words, listing(name)))
