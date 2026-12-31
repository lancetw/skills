---
name: 3d-tiptoe-fix
description: Fix the shape of a rigged 3D character's bare feet when they stand on tiptoe or point the toes. A script lets the skin settle like elastic flesh over bones that don't bend, stores the difference as shape keys driven by the ankle and toe angles, and measures and renders every pose before and after.
disable-model-invocation: true
argument-hint: "<rigged character file> [foot bones] [clip] [engine]"
---

# 3D Tiptoe Fix

Arguments: `$ARGUMENTS`. A rigged character is required. Ask for it if it is missing. Work on a copy. This fixes the ankle and the ball of a bare foot, from flat to fully pointed. Feet that slide or float in a clip are the job of `3d-foot-fix`, and knees, elbows and fingers of `3d-joint-fix`.

Render in the background, so no window covers the user's work: Blender with `-b`.

Adapted from @LidaMidorin's foot sheet: <https://x.com/LidaMidorin/status/2138553371154055565>. The author's: feet corrected fully automatically by simulation, and the sheet, which shows tiptoe at 30 and 60 and the foot stretched to its limit in five clay views each. How the foot was done isn't published. A video by the same author shows elbows and thighs corrected by elastic balance, with struts through the body: <https://x.com/LidaMidorin/status/2138314486478217644>. That the foot was done the same way is a guess. The solver, the shape keys, the numbers and the checks were worked out for this skill on a made-up foot and on two MakeHuman figures, one of them under three rigs, the other fixed by a second agent from an earlier draft of this text.

**Bones alone can't make this shape.** Skin that follows two bones by weights cuts the corner when they bend: the leg pinches above the heel, the top of the foot swells, and the toes curl off the floor or sink into it. So the skin is solved like flesh: every patch may turn but not stretch, struts through the foot keep its thickness, and skin far from a joint follows its bone. The result is stored as shape keys. Bones, weights and the rest shape stay as they are.

[`scripts/tiptoe.py`](scripts/tiptoe.py) does all of it inside Blender, tested in 5.3. Two feet of 1,160 vertices each take 5 to 10 seconds on an M4. `--sheet x.png` writes one sheet per foot, `x_foot.L.png` and so on.

```
blender -b model.blend -P tiptoe.py -- check --foot foot.L foot.R --sheet before.png
blender -b model.blend -P tiptoe.py -- fix --foot foot.L foot.R --out fixed.blend --sheet after.png
```

## Steps

1. **Prepare the copy.** Import a GLB or FBX into Blender first and save it. Then find for each side the **foot bone**: it runs from ankle to ball, its parent is the shin, and at least one child moves the toes. Several toe bones are fine.
   - No toe bone: add one from the ball to the tip of the toes and give it weights first. The skin can't bend at the ball without it.
   - The rest pose stands flat and barefoot, heel and toes on the floor. A foot modeled for high heels, or in a shoe, is refused or measured wrong. Stop and tell the user.
   - One foot has at most about 5,000 vertices. At 4,600 the top of the foot showed faint creases, at 18,500 it wrinkled like cloth while every number passed. The script warns above 6,000. Fix the mesh from before it was subdivided.
   - Other fixes that change weights or the mesh come before this one, because the keys only fit the weights they were solved for.

2. **Check.** Run `check`. It turns the ankle and the toes itself, ignoring clips and constraints, and prints one line per pose. Look at the sheet too. If nothing misses and the sheet looks right, say so and stop.

   | Name | Means | Must be | Test feet before, worst | After, worst |
   |---|---|---|---|---|
   | `leg` | thinnest part just above the ankle, against rest | at least 0.92 | 0.79 | 0.93 |
   | `ball` | thickness at the ball, against rest | 0.90 to 1.20 | 0.86 and 1.39 | 1.15 |
   | `lift` | how far the toe pads are off the floor, in thicknesses of the foot at the ball. Below 0 they are pressed into it | within 0.02 | -0.14 | -0.01 |
   | `sunk` | the deepest point under the floor, same unit | at most 0.02 | 0.22 | 0.00 |

   The limits were set between the test feet that looked wrong and the same feet fixed. They aren't anatomy. The floor here moves with the foot, so these numbers say nothing about the floor of a clip.

3. **Fix.** Run `fix` with the same bones. It makes five keys per foot, `tiptoe <foot> ankle 30`, `60` and `75`, and `toes 30` and `60`, each with a driver, so they follow a clip, a Copy Rotation or an IK chain that turns the bones. Running it again replaces them.
   Leave `--limit`, the furthest the foot points, at 75° unless this character points further. It has to be over 60. The 75 was read off the author's picture. Beyond it the last key stays on.
   Done when it exits with 0.

4. **Look.** Numbers missed three faults while this was built, and only pictures showed them: a corner pulled out of the heel, spikes on the tips of the toes, and a jagged ring where the foot meets the leg. For each pose, compare the row before with the row after, zoomed in. Heel and toe tips keep the shape they had, the leg runs into the heel in one closed fold, the top of the foot is one curve from shin to toes, and the toes lie on the line of the floor.
   Then render the clip that uses the pose, at the frame where the heel is highest, from both sides and the front. If the clip lifts the heel without raising the body, the toes go through the floor: in one test by 6.8 cm. That is the clip's fault, and the user has to know.

   | Still wrong | Look at |
   |---|---|
   | `leg` or `ball` misses after the fix | where the joints sit at rest. The ankle bone starts in the middle of the ankle, the toe bone in the middle of the ball. Moving a bone changes every clip, so show the user first |
   | Tiptoe steeper than 60 | the toe keys end there. At 68 one test foot missed again |
   | Skin of the other foot or a trouser leg moves along | its weights: it follows this foot's bones |
   | `need one skin` | name the body with `--mesh` |
   | A sock, anklet or nail that is its own mesh cuts through | it doesn't get the keys. Bind it to the fixed skin with a Surface Deform modifier, or leave it off and say so. Not tested |

5. **Export.** Drivers don't leave Blender. What leaves is the keys, and their values baked into each clip.
   - glTF doesn't know a Mask modifier. A MakeHuman body came out with its hidden helper shapes in view and 22 body keys on top of the 10 for the feet. In a copy for export, delete the vertices the Mask hides and bake the other keys into the base shape.
   - glTF: export with shape keys, shape key animation and forced sampling on. FBX: with animation baked. Both came back with 0.0 mm of difference in five poses. glTF keeps four bones per vertex unless told otherwise, which alone moved one test foot by 3.7 mm. Blender brings an FBX back one frame late, so compare it one frame later.
   - Clips the engine gets from elsewhere, or IK in the engine, don't have the values. Set them in code from the angle, after animation and IK: each key rises in a straight line from the angle before it to its own, and falls again to the next one. The last one stays at 1. The driver of each key in the .blend holds the bone, its own axis, the sign and the angles in radians: the turn is the twist about that one axis, against the shin for the ankle and against the foot for the toes.
   - Five keys per foot count against the engine's limit for morph targets.

   Load the exported file again and look at the whole body and the pose there. If the project's engine can't be run, say so.

## Checks

Break each one on purpose once and see it fail.

| Check | Must be | Break it by |
|---|---|---|
| `check` on the saved file, both feet | exits with 0 | muting the driver of `ankle 60` with its key at 0. Not one at 30: without it the check still passed |
| Rest pose, before and after | no vertex moves | muting the driver of `ankle 60` and setting its key to 1 |
| Every clip in the exported file, at the frame where the heel is highest | the same key values and foot skin as in Blender, and no mesh that Blender hides | exporting without shape key animation |

## Report

- **The result** first: the file, and the sheet with before and after.
- The table of both feet, before and after.
- What the engine has to do with the keys.
- **Still weak**: what an animator would point at, worst first. On the test feet: small toes press into each other at 60, and the fold above the heel is one hard line when fully pointed.
- **Not covered**: the foot pulled up toward the shin, rolling sideways, toes moved one by one, shoes, stylized feet. None was tested. The script doesn't look for skin that cuts through itself.
