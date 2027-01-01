---
name: 3d-joint-volume
description: Keep a rigged 3D character's forearms, elbows, shoulders, knees and fingers thick when they twist or bend. A script adds helper bones that each turn part of the way, hands the skin's existing weights over to them without repainting, and measures and renders every joint before and after.
disable-model-invocation: true
argument-hint: "<rigged character file> [forearms | elbows | shoulders | knees | fingers | all] [clip] [engine]"
---

# 3D Joint Volume

Arguments: `$ARGUMENTS`. A rigged character is required. Ask for it if it is missing. Default: forearms, elbows, shoulders and knees, both sides. Work on a copy.

Render in the background, so no window covers the user's work: Blender with `-b`.

Adapted from @KASGAMESTUDIO: <https://x.com/KASGAMESTUDIO/status/2138607853392773198>. The author's: joints cave in for lack of bones, not muscles. Three helpers share the twist along the forearm, three share the bend at the elbow, the shoulder works the same way, and each finger joint gets one. From the author's replies: the elbow's three turn 1/4, 1/2 and 3/4 of the bend (<https://x.com/KASGAMESTUDIO/status/2138665862664265910>), and knees work too (<https://x.com/KASGAMESTUDIO/status/2138772546204184654>). How the skin is shared among them isn't published. The rule below, the twist shares of 1/3, 2/3 and all, the shoulder's second set of three, the script, the numbers and the checks were worked out for this skill on a made-up arm and a MakeHuman body.

**Skin that follows two bones takes the straight line between them.** Halfway through a bend of θ it ends up at cos(θ/2) of its distance from the joint: 0.71 at 90°, 0.5 at 120°. Helpers in between make every step small. A vertex's weights already say how far it turns, so each one goes to the two bones whose turn is closest to its own, and its average turn stays the same. Nothing is repainted.

[`scripts/helper_bones.py`](scripts/helper_bones.py) does this inside Blender, tested in 5.3:

```
blender -b --disable-autoexec model.blend --python-exit-code 9 -P helper_bones.py -- check --bend lowerarm_l calf_l --raise upperarm_l --finger index_02_l --twist hand_l --sheet before.png
blender -b --disable-autoexec model.blend --python-exit-code 9 -P helper_bones.py -- add   (the same bones) --out fixed.blend --sheet after.png
```

It exits with 0 when every joint passes, 1 when one misses or is refused, and 9 when it crashes. The other steps have no command: write a short script for each and keep it with the output. `--disable-autoexec` keeps scripts inside a downloaded character from running; the helpers still work with it.

## Steps

1. **Name the bones.** Import a GLB or FBX into an empty Blender scene first and save it. Each option takes the bone *below* the joint. List both sides, and all joints in one `add`: a forearm's helpers start at the elbow, so a later `add` for the elbow is refused.

   | To fix | Option | Bones |
   |---|---|---|
   | Forearms, twisted | `--twist` | hands |
   | Elbows, knees | `--bend` | forearms, calves |
   | Shoulders | `--raise` | upper arms |
   | Fingers | `--finger` | every finger and thumb bone that bends |

   - `straight at rest`: the script can't tell which way the joint folds. Add the bone's own axis, `lowerarm_l:x`, `:-x`, `:z` or `:-z`, and look at the sheet to see that it folds the right way.
   - `already sits where the helpers of … go`, from `add`: the rig has a twist or half bone there. Leave that joint out, or start from the file before it was added. A half bone at the elbow, such as `3d-joint-fix` adds, stops `--bend` there but not `--twist`.
   - `outside the skin`: the bone and the mesh don't line up. Stop and tell the user.

   Done when every joint the user asked for has its bone listed, or a reason it was left out.

2. **Check.** Run `check`. It turns each joint alone, without the clips and the rig's own constraints, except on bones that follow that joint. `kept` is the least share of its distance from the joint, or from the forearm's axis, that any vertex keeps. It must be at least 0.90. If nothing misses and the sheet looks right, say so and stop.

   | Joint | Helpers | Test body before, worst | After, worst |
   |---|---|---|---|
   | Forearm twisted 90° | 3 | 0.71 | 0.97 |
   | Elbow bent to 140° | 3 | 0.67 | 0.98 |
   | Shoulder, arm overhead | 6 | 0.51 | 0.97 |
   | Knee bent to 140° | 3 | 0.41 | 0.96 |
   | Finger bent to 100° | 1 | 0.73 | 0.93 |

   The shoulder has two sets of three because skin there follows both the collarbone and the chest. With one set, riding on the collarbone, dropping it 15° moved the armpit by up to 31 mm and tore a ragged fold. With two it moves by 2.4 mm.

   More bones at the elbow didn't pay. Measured another way, by rays from the elbow to the outside of the skin with the forearm turned 140°, the thinnest spot kept 0.34 without helpers, 0.76 with one, 0.87 with three and 0.86 with five.

   Done when every joint has a number and a sheet.

3. **Add.** Run `add` with the same bones. Every mesh the rig moves is changed, clothes included, so clothes with the skin's weights keep moving with it. The bones that were there, their clips and the rest shape don't change. Helpers follow clips and IK.
   Done when it exits with 0.

4. **Look.** `kept` measures thickness only. On each sheet, compare each row before with the row after it, from both sides: one round outside, one fold inside, no corner, no spike. Then render the user's clip where each joint bends most, and the collarbone 20° up and 15° down.

   | Still wrong | Look at |
   |---|---|
   | A dark notch where the fold inside a deep bend ends | the helpers open it: a thin crease on the test knee at 140° became a notch. At half that bend there was none. If the clip bends that far in view, show the user both rows and let them choose |
   | A corner that more bones don't round off | the weights jump from one bone to the next within one or two rings of vertices. They need a wider change first |
   | The twist sits at the elbow instead of along the forearm | the clip turns the forearm bone, not the hand. `--bend` keeps the elbow thick then, 0.71 before and 0.98 after at 90°, but the turn isn't spread |
   | Skin caves in although `kept` is high | something moves it after the bones: shape keys, collision or smoothing. `3d-joint-fix`, if installed, finds and removes it |

   Done when every sheet and every one of those renders has been opened, and each fault seen is fixed or listed in the report.

5. **Export.** Constraints and drivers don't leave Blender. What leaves is their movement, baked into each clip.
   - Blender's glTF and FBX exporters bake it by default. Loaded into Blender again, both came back with 0.0 mm of difference in six poses. Blender starts an FBX clip at frame 1, so compare it with that shift. glTF keeps four bones per vertex. The script stays within four unless a vertex had more, and there the smallest are dropped.
   - Preserve Volume hides this fault in Blender and is lost on export. The script switches it off.
   - Clips the engine gets from elsewhere, or IK in the engine, leave the helpers still, and the joint caves in as it did without them. Rebuild them in code, after animation and IK. The number in a helper's name is its share in percent, 33 and 67 being 1/3 and 2/3. These rules gave Blender's pose in all 75 frames of a test clip:

     | Helper | Rule |
     |---|---|
     | `helper lowerarm_l 25`, `helper upperarm_l 25` and the knees and fingers | turns from rest by its share of the lower bone's own turn, both measured against the bone above |
     | `helper hand_l 33` | turns about its long axis by its share of the hand's twist. That twist is the part of the hand's own turn about the hand's long axis, without its bend |
     | `helper upperarm_l chest 25` | starts where the chest alone would carry it, and goes its share of the way to the upper arm's position and rotation |

   - Elbow, shoulder and forearm add twelve bones per arm.

   Load the exported file again and compare the skin with Blender's in the frames where the joints turn most. If the project's engine can't be run, say so.
   Done when the last check below passes on the exported file.

## Checks

Break each one on purpose once and see it fail.

| Check | Must be | Break it by |
|---|---|---|
| `check` on the saved file, every joint | exits with 0 | muting the helpers' constraints, then their drivers: the forearm's run on drivers |
| Rest pose, before and after | every vertex within 0.01 mm | moving one helper in pose mode |
| Every delivered clip, loaded again, at the frame where a joint turns most | each helper turned its share, within 1° | exporting with the constraints and drivers muted |

A joint no clip turns passes the last check whatever happens. Turn it in a test clip, or report it as not checked.

## Report

- **The result** first: the file, and the sheets.
- The table of every joint, before and after.
- What the engine has to do with the helpers.
- **Still weak**: what a rigger would point at, worst first.
- **Not covered**: hips, wrists, ankles, and twist along the upper arm or thigh. None was tested.
