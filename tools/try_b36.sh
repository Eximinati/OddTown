#!/bin/sh
# Time-boxed probe: one small frame of a baked segment with Blender 3.6.  usage: tools/try_b36.sh <seg> <frame> [outdir]
cd "$(dirname "$0")/.."
B36="C:/Program Files/Blender Foundation/Blender 3.6/blender.exe"
W=$(ls -dt bounce/clips/blackboard_1b/segs/${1:-6}/.render-work/*/ | head -1)
OUT=${3:-renders/phase_1b/igpu_test36}
mkdir -p "$OUT"
"$B36" -b --python bounce/render/blender_render.py -- "$W/bake.json" "$OUT" --res 270x480 --samples 4 --blur 0 --quality final --only ${2:-3} > renders/phase_1b/logs/igpu_test36.log 2>&1
grep -v "^\s*$" renders/phase_1b/logs/igpu_test36.log | cut -c1-220 | tail -${4:-8}
ls "$OUT"
