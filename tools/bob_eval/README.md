# Bob evaluation kit (experiment only)

An optional, throw-away benchmark of [Bob](https://github.com/Bndrwe/bob) 1.0.2 against OddTown's own Blender kits.
Nothing in the engine, the renderers, the gates or the commercial registry uses these files. The report is
`docs/bob_eval/BOB_FEASIBILITY.md`.

| file | what it does |
|---|---|
| `bob/townhouse.pipe`, `bob/hourglass.pipe`, `bob/park_set.pipe` | the three test assets in Bob's language (original designs) |
| `blender_assets.py` | the same three assets built with `blender/set_kit.py`, `bounce/render/proplib.py`, `blender/hero_kit.py` |
| `render_compare.py` | renders any one GLB in Blender with fixed camera, lights, world and samples; `--copies N` is the scene-cost test |
| `run_benchmark.py` | runs everything, measures time and peak memory, checks the GLBs, prints the comparison table |
| `three_check.mjs` | loads GLBs with the project's pinned three.js in plain Node and reports what three.js sees |

## Pinned Bob build

- Source: commit `cdb261336e2c0286ad12db4316a3606a3cc390ab` (tag `v1.0.2`), MIT licence.
- Binary: `dist/bob-linux-x86_64` at that commit, identical to the `v1.0.2` release asset.
- SHA-256: `052839be3beac0a58e55f1e5ab971eaac10d49d6c1c9f2dffc4448f7409ce711` (1,105,600 bytes).
- `run_benchmark.py bob` refuses to run any other binary.
- Do not use Bob's `install.sh` / `install.ps1`: they fetch the newest build without a checksum, change your PATH and
  write an unpinned agent skill into `~/.claude/skills`.

## Run it on the owner's PC (Windows 10, i7-4790, 16 GB, Blender 3.6)

Do this when no Phase 3B render is running: free memory has dropped below 1 GB during renders. Run the steps one at a
time. The checkout goes in its own folder, so the Phase 3B working tree is not touched.

**1. A separate checkout of this branch** (PowerShell):

```powershell
cd D:\3d_animation_videoo\oddtown-phase2
git fetch origin bob-evaluation
git worktree add ..\oddtown-bob-eval origin/bob-evaluation
```

Expected: `Preparing worktree (detached HEAD ...)` and a new folder `D:\3d_animation_videoo\oddtown-bob-eval`.

**2. Bob inside WSL.** Bob is a Linux program; on Windows it only runs in WSL. Check first with `wsl --status`.
If WSL is not installed, stop here: installing it is a system change for you to decide on (it also reserves memory
while running; `wsl --shutdown` gives it back). In the WSL (Ubuntu) terminal:

```sh
mkdir -p ~/.local/bin && cd ~/.local/bin
curl -fL -o bob-1.0.2 https://raw.githubusercontent.com/Bndrwe/bob/cdb261336e2c0286ad12db4316a3606a3cc390ab/dist/bob-linux-x86_64
echo "052839be3beac0a58e55f1e5ab971eaac10d49d6c1c9f2dffc4448f7409ce711  bob-1.0.2" | sha256sum -c -
chmod +x bob-1.0.2 && ./bob-1.0.2 version
```

Expected: `bob-1.0.2: OK`, then `bob 1.0.2`. Any other checksum: delete the file and stop.

**3. Bob's half of the benchmark** (same WSL terminal, about 1 minute):

```sh
cd /mnt/d/3d_animation_videoo/oddtown-bob-eval
python3 tools/bob_eval/run_benchmark.py bob --bob ~/.local/bin/bob-1.0.2 --out /mnt/d/3d_animation_videoo/bob_eval_out
```

Expected: `wrote /mnt/d/3d_animation_videoo/bob_eval_out/bob.json`. Then `wsl --shutdown` in PowerShell to free WSL's memory.

**4. Blender's half, renders, checks and the table** (PowerShell, a normal terminal, not an agent's: EEVEE needs the
GPU context; about 10 to 20 minutes). Use the Blender 3.6 path from `settings.json`:

```powershell
cd D:\3d_animation_videoo\oddtown-bob-eval
$B = "C:\Program Files\Blender Foundation\Blender 3.6\blender.exe"
$O = "D:\3d_animation_videoo\bob_eval_out"
python tools\bob_eval\run_benchmark.py blender --blender $B --out $O
python tools\bob_eval\run_benchmark.py render  --blender $B --engine EEVEE --samples 32 --copies 12 --out $O
python tools\bob_eval\run_benchmark.py analyze --out $O
python tools\bob_eval\run_benchmark.py table   --out $O > $O\table.md
```

Expected: `wrote ...\blender.json`, twelve lines like `townhouse bob 1 <seconds> s <peak MB> MB`, `wrote ...\render_eevee.json`,
`wrote ...\analyze.json`, and `table.md` with the same rows as the cloud table in the report.

**5. three.js** (PowerShell, from the main checkout, where `npm ci` already installed three 0.187.0):

```powershell
cd D:\3d_animation_videoo\oddtown-phase2\renderers\threejs
node D:\3d_animation_videoo\oddtown-bob-eval\tools\bob_eval\three_check.mjs $O\bob\townhouse.glb $O\bob\hourglass.glb $O\bob\park_set.glb $O\blender\townhouse.glb $O\blender\hourglass.glb $O\blender\park_set.glb > $O\three_check.txt
```

Expected: six JSON lines with `"ok":true`. Send `bob_eval_out` back (the JSON files, `table.md`, `three_check.txt` and
the `renders` folder).

**Clean up afterwards** (optional): `git worktree remove ..\oddtown-bob-eval` in the main checkout, and
`rm ~/.local/bin/bob-1.0.2` in WSL.
