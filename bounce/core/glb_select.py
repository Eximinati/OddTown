"""Which cached GLB export the three.js renderer uses for an asset, decided by identity, never by file date.

Phase 2 closeout. `glb_assets.latest()` picked the newest sidecar by modification time, so an old, foreign or wrong-preset
export could be drawn. This module picks the one export whose sidecar proves it is the asset asked for, built from today's
source files, with the export parameters this bake needs (for a set: its lighting preset):

    select(asset_id, params)      -> (glb, sidecar)  or AssetError naming every export it rejected and why
    status(root)                  -> every sidecar in the cache, "current" or "stale" with reasons (the stale report)
    expected_params(kind, lighting)
    canonical_lighting(name)      preset aliases resolved the way bounce/render/lighting_presets.resolve does

It lives apart from glb_assets.py on purpose: glb_assets.py and tools/export_glb.py are part of every export's cache key
(glb_assets.ALWAYS), so changing either would make every export on the user's PC stale. Choosing an export does not change
what an export contains, so it does not belong in the key.

Several valid exports of one asset that differ only by Blender version are refused as ambiguous unless ODDTOWN_GLB_BLENDER
names the version to use (or `blender=` is passed).
"""
import ast
import json
import os
from pathlib import Path

import glb_assets as G

ROOT = G.ROOT
PIN_ENV = "ODDTOWN_GLB_BLENDER"


def canonical_lighting(name, root=ROOT):
    """'mystery' -> 'supernatural_mystery' (lighting_presets.ALIASES, parsed because the module imports bpy)."""
    if name is None:
        return None
    path = Path(root) / "bounce" / "render" / "lighting_presets.py"
    aliases = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ALIASES" for t in node.targets):
            aliases = ast.literal_eval(node.value)
    return aliases.get(name, name)


def expected_params(kind, lighting=None):
    """The export parameters a bake needs from an asset of this kind (tools/export_glb.py writes the same dict)."""
    if kind == "set":
        if not lighting:
            raise G.AssetError("the bake names no lighting preset, so no set export can be chosen: the three.js renderer "
                               "draws only a named preset whose lights were exported (plan.json \"lighting\")")
        return {"lighting": lighting}
    return {}


def _same_params(side_params, want, root):
    if not isinstance(side_params, dict) or set(side_params) != set(want):
        return False
    for k, v in want.items():
        if k == "lighting":
            if canonical_lighting(side_params.get(k), root) != canonical_lighting(v, root):
                return False
        elif side_params.get(k) != v:
            return False
    return True


def _sidecars(asset_id, root):
    prefix = G.node_name(asset_id.replace(":", "-")) + "-"
    folder = Path(root) / G.CACHE_DIR
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob(prefix + "*.asset.json") if p.name[len(prefix):-len(".asset.json")].isalnum())


def judge(asset_id, side_path, params=None, root=ROOT, current=None):
    """-> (sidecar or None, [reasons it may not be used]). params None = only check it is a current export of the asset."""
    try:
        side = json.loads(Path(side_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, ["the sidecar cannot be read (%s)" % e]
    if not isinstance(side, dict):
        return None, ["the sidecar is not a JSON object"]
    spec = G.ASSETS.get(asset_id)
    why = []
    if side.get("id") != asset_id:
        why.append("it is an export of %r, not %r" % (side.get("id"), asset_id))
    if spec and side.get("kind") != spec["kind"]:
        why.append("its kind is %r, expected %r" % (side.get("kind"), spec["kind"]))
    if side.get("exporter") != G.EXPORTER_VERSION:
        why.append("exporter version %r, current is %d" % (side.get("exporter"), G.EXPORTER_VERSION))
    if params is not None and not _same_params(side.get("params"), params, root):
        why.append("exported with parameters %s, this bake needs %s" % (json.dumps(side.get("params"), sort_keys=True),
                                                                        json.dumps(params, sort_keys=True)))
    if spec and spec["kind"] == "set":
        lp = (side.get("params") or {}).get("lighting")
        if canonical_lighting(lp, root) != side.get("lighting"):
            why.append("its lights are for preset %r but its parameters say %r" % (side.get("lighting"), lp))
    current = current if current is not None else G.sources(asset_id, root)
    recorded = side.get("sources") or {}
    changed = sorted(f for f in set(current) | set(recorded) if current.get(f) != recorded.get(f))
    if changed:
        why.append("its source files changed since the export: %s%s" % (", ".join(changed[:4]),
                                                                       " (+%d more)" % (len(changed) - 4) if len(changed) > 4 else ""))
    else:
        want = G.key(asset_id, side.get("blender"), side.get("params") or {}, root)
        glb_rel, side_rel = G.paths(asset_id, want)
        if side.get("key") != want or Path(side_path).name != Path(side_rel).name:
            why.append("its key %r does not match the key of its own inputs (%s)" % (side.get("key"), want))
    glb = Path(side_path).with_name(Path(side_path).name[:-len(".asset.json")] + ".glb")
    if not glb.is_file():
        why.append("its GLB file is missing")
    elif not why:
        why.extend(G.check(glb, side))
    return side, why


def select(asset_id, params, root=ROOT, blender=None):
    """-> (repo-relative glb path, sidecar) of the one usable export, else AssetError with every rejection's reason."""
    if asset_id not in G.ASSETS:
        raise G.AssetError("%r is not an exportable asset (have: %s)" % (asset_id, ", ".join(sorted(G.ASSETS))))
    blender = blender or os.environ.get(PIN_ENV) or None
    current = G.sources(asset_id, root)
    good, bad = [], []
    for p in _sidecars(asset_id, root):
        side, why = judge(asset_id, p, params, root, current)
        if not why and blender and side.get("blender") != blender:
            why = ["made with Blender %s, %s=%s" % (side.get("blender"), PIN_ENV, blender)]
        (bad if why else good).append((p, side, why))
    run = ("blender -b --factory-startup --python tools/export_glb.py -- --assets %s%s" %
           (asset_id, " --lighting %s" % params["lighting"] if params.get("lighting") else ""))
    if not good:
        detail = "; ".join("%s: %s" % (p.name, ", ".join(w)) for p, _, w in bad[:4])
        raise G.AssetError("no current GLB export of %s%s in %s%s. Export it: %s" % (
            asset_id, " for %s" % json.dumps(params, sort_keys=True) if params else "", G.CACHE_DIR,
            " (rejected: %s)" % detail if detail else "", run))
    if len(good) > 1:
        raise G.AssetError("%d current exports of %s differ only by Blender version (%s): set %s to the version to use"
                           % (len(good), asset_id, ", ".join(sorted(str(s.get("blender")) for _, s, _ in good)), PIN_ENV))
    p, side, _ = good[0]
    return (Path(p).relative_to(Path(root)).as_posix()[:-len(".asset.json")] + ".glb"), side


def sidecar_digest(glb, side):
    """What a frame cache must know of an export: the sidecar's whole content (lights, world, cutaways, params ...)
    and the GLB's bytes."""
    canon = json.dumps(side, sort_keys=True, separators=(",", ":")).encode()
    import hashlib
    return hashlib.sha256(canon).hexdigest()[:20] + ":" + str(side.get("glb_sha256", ""))


def status(root=ROOT):
    """The stale-export report: every sidecar in the cache, current (usable for its own parameters) or stale, with reasons.
    Nothing is deleted or regenerated here."""
    out = []
    folder = Path(root) / G.CACHE_DIR
    for p in sorted(folder.glob("*.asset.json")) if folder.is_dir() else []:
        try:
            side = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            side = {}
        asset_id = side.get("id") if side.get("id") in G.ASSETS else None
        if asset_id is None:
            out.append(dict(file=p.name, id=side.get("id"), state="stale", reasons=["not an exportable asset id"]))
            continue
        _, why = judge(asset_id, p, side.get("params") or {}, root)
        out.append(dict(file=p.name, id=asset_id, params=side.get("params") or {}, blender=side.get("blender"),
                        state="stale" if why else "current", reasons=why))
    return out


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="list the GLB exports in the three.js asset cache: current or stale (why)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    rows = status()
    if a.json:
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            print("%-7s %s %s%s" % (r["state"], r["file"], json.dumps(r.get("params") or {}, sort_keys=True),
                                   "" if r["state"] == "current" else "\n        " + "\n        ".join(r["reasons"])))
        print("%d export(s), %d stale" % (len(rows), sum(r["state"] == "stale" for r in rows)))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
