import subprocess, json, os, sys, time
from PIL import Image
import numpy as np
S = "C:/Users/ARIDAK~1/AppData/Local/Temp/claude/s/509529653066/scratchpad"
NEW = "D:/3d_animation_videoo/oddtown-studio"; OLD = S + "/old_tree"
B36 = "C:/Program Files/Blender Foundation/Blender 3.6/blender.exe"; B53 = "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
presets = {"suspense": "suspense", "dramatic": "dramatic_confrontation", "mystery": "supernatural_mystery", "bright": "bright_everyday", "warm": "warm_afternoon"}
res = {}
def board(p):
    a = np.asarray(Image.open(p).convert("RGB"), float); h, w, _ = a.shape
    return [int(round(v)) for v in a[int(.05*h):int(.12*h), int(.2*w):int(.65*w)].reshape(-1, 3).mean(0)]
def run(tag, tree, exe, bake, engine, samples):
    out = "%s/matrix/%s" % (S, tag); os.makedirs(out, exist_ok=True)
    cmd = [exe, "-b", "--python", tree + "/bounce/render/blender_render.py", "--", bake, out, "--res", "360x640", "--samples", str(samples),
           "--blur", "0", "--quality", "preview", "--only", "57"] + (["--engine", "cpu"] if engine == "cpu" else [])
    t = time.time(); p = subprocess.run(cmd, capture_output=True, text=True)
    png = out + "/0057.png"
    res[tag] = {"board_rgb": board(png) if os.path.exists(png) else None, "seconds": round(time.time() - t, 1), "rc": p.returncode}
    print(tag, res[tag], flush=True)
for key in presets:
    bake = "%s/diag/bake_%s.json" % (S, {"suspense": "suspense", "dramatic": "dramatic_confrontation", "mystery": "supernatural_mystery", "bright": "bright_everyday", "warm": "warm_afternoon"}[key])
    for ver, tree in (("old", OLD), ("new", NEW)):
        run("b36_eevee_%s_%s" % (key, ver), tree, B36, bake, "eevee", 8)
bake = S + "/diag/bake_suspense.json"
for ver, tree in (("old", OLD), ("new", NEW)):
    run("b36_cycles_suspense_" + ver, tree, B36, bake, "cpu", 16)
    run("b53_cycles_suspense_" + ver, tree, B53, bake, "cpu", 16)
json.dump(res, open(S + "/matrix/results.json", "w"), indent=1)
print("MATRIX DONE")
