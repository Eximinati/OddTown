# Phase 3B run 3 on the owner's Windows PC

For the Claude Code (or Codex) session on the owner's PC (i7-4790, Intel HD 4600, 16 GB, Blender 3.6, EEVEE), in the same
checkout that drew the run-2 catch preview. The run redraws only what the run-2 review changed. Diagnostic previews
only: nothing is approved, published or merged, and `assets/manifest.json` is never touched.

**Limits:** one Blender job at a time. Each job stops by itself when free RAM falls below **1.5 GB**
(`--min-free-gb`, checked every 2 s, and before Blender starts). Stop the whole run on any failure, driver reset or
freeze, and report it; don't work around it. No 1080p clips (the only 1080x1350 pictures are single stills).

## 1. Get the code and check it (no render)

```powershell
git fetch eximinati phase3b-romance-universe
git checkout --detach eximinati/phase3b-romance-universe
git log -1 --oneline                                   # the commit the coordinator names (it adds tools\p3b_pc_run.py)
python -m unittest tests.test_phase3b_iteration2 tests.test_phase3b_romance
python tools\p3b_pc_run.py list                        # 16 jobs, all "-"
```

If `eximinati` isn't a remote yet: `git remote add eximinati https://github.com/Eximinati/OddTown.git`.

## 2. First look: three frames of the hug

```powershell
python tools\p3b_pc_run.py hug --frames 1-3
```

Open `renders\phase_3b\run3\hug\frames\0001.png` to `0003.png`: Elio and Iris in Petal Square at sunset, side-on, date
outfits, nothing black or garbled. If good, go on. A test slice is never marked done, so the full job redraws them.

## 3. The run, one command per job (in this order)

Each command draws into `renders\phase_3b\run3\<job>\`. A finished job writes `done_r3.json` and is skipped next time,
so after a stop you can run the same command again. `python tools\p3b_pc_run.py all` runs every job not yet done, in this
order.

| Job | Command | What it draws | Output |
|---|---|---|---|
| Approval sheets | `python tools\p3b_pc_run.py characters` | 54 pictures (5 views x 3 outfits x 2, 12 faces each) and the two sheets | `renders\phase_3b\run3\characters\` |
| Portraits | `python tools\p3b_pc_run.py portrait_elio_casual` (and `_date`, `_fantasy`, `portrait_iris_casual`, `_date`, `_fantasy`) | 2 stills each, 1080x1350, frames 30 and 92 | `renders\phase_3b\run3\portrait_<lead>_<outfit>\frames\` |
| Side by side | `python tools\p3b_pc_run.py duo_stills duo_clip` | 2 stills 1080x1350 (frames 34, 110), then the 5.4 s clip 540x960 | `...\duo_stills\`, `...\duo_clip\` |
| Dialogue | `python tools\p3b_pc_run.py dialogue` | the 9 s clip, 540x960 | `...\dialogue\` |
| Lanternfall | `python tools\p3b_pc_run.py env_lanternfall_day env_lanternfall_dusk_clear env_lanternfall_moonlit` | 1 still each, 720x1280 | `...\env_lanternfall_<look>\frames\0012.png` |
| Hug | `python tools\p3b_pc_run.py hug` | 4.6 s clip, 540x960 | `...\hug\` |
| Hands | `python tools\p3b_pc_run.py hands` | 5 s clip, 540x960 | `...\hands\` |
| Catch | `python tools\p3b_pc_run.py catch` | 6.4 s clip, 540x960 | `...\catch\` |

Skipped on purpose: the Rowan Lane, Rowan Home and Petal Square environment stills (unchanged since run 2).

Each clip folder holds `frames\`, `contact_sheet.png`, `preview.mp4` (when ffmpeg is on PATH), `timing.json` (seconds
per frame, lowest free RAM) and `blender.log`. A job fails, and isn't marked done, when Blender exits with an error or
draws fewer frames than the bake has.

## 4. Send back

`python tools\p3b_pc_run.py list`, every job's `contact_sheet.png` (and `characters\elio_approval_sheet.png` /
`iris_approval_sheet.png`), the four `preview.mp4` clips plus `duo_clip`, and each `done_r3.json`. On a RAM stop, send
the message it printed and the job's `blender.log`.
