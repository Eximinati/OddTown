# Characters

The easiest way: **tell Claude who you want** ("make a gym coach with a beard and a red shirt"). It runs everything
below for you. This page is for when you're curious, or want to use your own Roblox clothes.

**33 characters come ready to use.** See them all in `assets/cast_lineup.jpg`, or list them:

```
python make_video.py cast
```

## Way 1: Mix and match (easiest, no account, works offline)

Take a character and swap their shirt, pants, hair or skin with pieces from other characters:

```
python new_character.py coach --like dad --shirt-from principal --hair-from gary --skin brown --height 1.15
```

| option | what it does |
|---|---|
| `--like ben` | start from Ben |
| `--shirt-from mia` | wear Mia's shirt |
| `--pants-from dad` | wear Dad's pants |
| `--hair-from zoe` | Zoe's hair (and hats) |
| `--bald` | no hair or hat |
| `--skin tan` | light, fair, tan, brown, dark, yellow (classic Roblox), green, blue, or a colour like `#E0AC86` |
| `--height 1.15` | 1.0 = kid, 1.1-1.2 = grown-up |
| `--role "the coach"` | a note about who they are |

Then see them: `python tools/cast_picture.py coach` (saves `cast_lineup.png`).

> Making characters needs **Roblox installed** on your computer (free from roblox.com/download), because the body
> shapes come from it. Making videos with the existing characters doesn't need it.

## Way 2: Your own clothing picture

If you have a Roblox shirt or pants template image (a .png, 585x559 pixels; you can draw your own):

```
python new_character.py sam --like ben --shirt my_shirt.png --pants my_pants.png
```

## Way 3: Use any Roblox item (needs a free Roblox API key)

Roblox only lets programs download clothing with a key. An **API key** is Roblox's official, safe way: it is NOT
your password, it can only do what you allow, and you can delete it any time.

> **Never give anyone your password or your browser "cookie" (.ROBLOSECURITY).** Anyone who asks for those, or a
> tool that needs them, can steal your account. This project never asks for them.

**Make the key (about 3 minutes):**

1. Go to **https://create.roblox.com/dashboard/credentials** and sign in to Roblox.
2. Click **Create API Key**.
3. Name it `town-story-engine`.
4. Under **Access Permissions**, open **Select API System**, pick **legacy-asset**, click **Add API System**, then
   in **Select Operations** tick **manage**.
5. Under **Security**, in **Accepted IP Addresses**, add `0.0.0.0/0` (means "from any computer"; or your own IP
   if you know it).
6. Pick an expiration date if you like, then click **Save & Generate Key**.
7. Click **Copy Key to Clipboard**. (You only see it once.)
8. Open the file **`keys.env`** in this folder (with Notepad), paste it after `ROBLOX_API_KEY=` so the line looks
   like `ROBLOX_API_KEY=abc123...`, and save. **Don't paste it into a chat.**

It must be a key on **your own** account (keys made for a group don't work for this).

**Use it:** the catalog id is the number in an item's web address: roblox.com/catalog/**6456894334**/Cool-Shirt

```
python new_character.py sam --like ben --shirt 6456894334 --pants 6460587931 --hair 119537025570923
python new_character.py sam --copy-user SomeRobloxName      # copies what that account is wearing
```

**If it says "refused the API key":** check step 4 (legacy-asset, manage) and step 5 (IP addresses), and that the
key hasn't expired. Delete the key at the same page any time to turn it off.

## Characters in other looks (Voxel, Faceless, anything new)

For a block character, a new look can change everything you see but not the body underneath. Build it the same way as
the Roblox-like cast, so walking, poses, sitting, holding things and jumping work with no extra work:

- **Six parts, same rig (R6):** head, torso, two arms, two legs. Arms and legs are 1 x 2 x 1 studs, the torso is
  2 x 2 x 1. Put them together with `blender/cast_rig.py` `assemble(...)`, which sets the shoulder, hip and neck
  pivots. Sizes and pivots: `bounce/BOUNCE_ANIMATION_GUIDE.md`, part 3.
- **Elbows and knees do not bend.** Each arm and leg is one stiff piece, exactly like the Roblox-like cast. *Draw*
  an elbow, wrist, knee and ankle into the shape (folds, a joint ring, a notch), and give it a hand with a thumb
  and a shoe with a sole.
- **Movement comes from the engine, not the character.** Use the normal plan.json verbs and the pose library
  (`hands_on_face`, `shrug`, `arms_crossed`, `hands_on_head` and so on). The library already follows the
  overhead-arm and planted-feet rules. Give the cast record a `performance` block (copy one), so each person moves
  in their own way.
- **Standard size.** Keep everyone the same height (the new looks have no size setting), so the camera knows where
  heads are.
- **Where it goes:** the record in `assets/style<NN>/cast/<id>.json`, the builder in `blender/`, one line for the
  look in `bounce/core/styles.py`, and entries in `assets/manifest.json`.
- **Check it:** `python tools/rig_check.py` builds every character and measures it against the rig.

## Storybook designs (jointed bodies)

Bram (Blocky), Rook (Voxel), Vesper (Faceless), Liora (Fantasy) and Bolt (Robotic) follow the owner's design pictures in
`production/styles/reference/`: their own proportions, and **elbows and knees that bend**.

- The body is `blender/jointed_rig.py`. A builder gives it upper arms, forearms, thighs and shins that each hang from
  their joint, plus a `DIMS` table of lengths. Every design is scaled so its head is at the same height as everyone
  else's, so cameras still aim at faces.
- The same verbs and poses drive them. Elbows and knees bend by themselves as a limb swings (walking, sitting).
- To set a joint yourself: `larm.bend`, `rarm.bend`, `lleg.bend`, `rleg.bend` (degrees), and `larm.fold` / `rarm.fold`
  (turns the forearm in across the body). Ready-made: `fold_arms`, `chin_hand`, `hand_on_hip`. On block characters
  these do nothing extra.
- A walk or a jump sets the arms down when it ends, so give a pose after it finishes (or with no move in that beat).
  A folded arm is always kept in front of the chest.
- Any characters can share a story, whatever their look: put them all in plan.json's `cast`. Everyone's head sits at the
  same height, so staging and cameras work the same.
- When the cast has a storybook design in it, the video gets the gentler `cinematic` colour pass instead of `vivid`
  (plan.json `"grade"` or `--grade` overrides it).
- The thumbnail tool only draws the older downloaded avatars, not these (or any studio-made look) yet.
- Their record says `"rig": "jointed-10"`; `python tools/rig_check.py` checks head height, feet on the floor and joints.
- Compare each with its picture: `python tools/design_shots.py`.

## Where characters live

- `avatars_classic/<name>.json`: the recipe (skin colours, shirt, pants, accessories).
- `assets/avatars_classic/<name>/`: the built character the renderer uses.
- `assets/cache/`: downloaded Roblox files (everything the bundled characters need is already here).
