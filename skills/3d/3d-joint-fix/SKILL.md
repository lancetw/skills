---
name: 3d-joint-fix
description: Fix a rigged 3D character's knees, elbows or fingers that fold like a garden hose, cave in or turn angular when they bend. Removes the code that keeps skin from touching, repaints the weights narrow inside the bend and wide outside it, adds one bone that turns half as far, and checks by numbers on the deformed mesh, before and after export.
disable-model-invocation: true
argument-hint: "<rigged character file> [knees | elbows | fingers | all] [clip] [engine] [reference photos]"
---

# 3D Joint Fix

Arguments: `$ARGUMENTS`. A rigged character is required. Ask for it if it is missing. Default: knees and elbows. Shoulders and hips turn in every direction and are out of scope: name them in the report if they look bad. For shoulders and twisted forearms, tell the user about `/3d-joint-volume`.

Work on a copy, in the tool the project already uses. If a script builds the character, make the fix there too, or the next build brings the fault back. Everything is scripts: one command that fixes, one that measures. Render in the background (Blender with `-b`), so no window covers the user's work.

Adapted from two posts. @Dopamingsa0 shows a knee before and after, and doesn't say how it was fixed: <https://x.com/Dopamingsa0/status/2138254545855942917>. In the fixed half the bent knee is rounder in front and thicker from front to back. @HuNorris15105 names the two causes, code that keeps skin from touching and careless weights: <https://x.com/HuNorris15105/status/2138240457335304628>. From the replies: switch that code off and turn one joint alone (<https://x.com/DimmensCK/status/2138514442203926839>), and hold the volume with extra joints while the inside overlaps (<https://x.com/Machinception/status/2138370810020839925>). The weight formula, the numbers and the checks were worked out for this skill in Blender, on a made-up leg and finger, and on a made-up character whose knees and elbows a second agent fixed from an earlier draft of this text.

**Skin inside a bend is meant to touch and overlap.** Thigh and calf press together, and nobody sees the overlap. Code that pushes them apart digs a hollow behind the knee, and no weights can repair a joint while it runs.

## Steps

1. **Look at the fault.** Copy the file. Switch off animation and IK, leave drivers on, and turn one joint alone to 45, 90 and 120°, and to the furthest the clips bend it. Render each in plain clay, along the hinge axis and from the inside of the bend at an angle. Use the user's photos of that joint at those angles, else find some.

2. **Measure command.** Everything is read from the deformed skin of this limb, without clothes, in the plane the joint bends in. **P** is the joint's center, the head of the lower bone. **θ** is how far the joint has turned from its rest pose. **Outside** is the kneecap, the point of the elbow, the knuckle. **Inside** is the opposite side.
   - Cast rays from P. Start each at the number of skin layers around P, which is the faces the whole ray leaves minus those it enters. Take 1 off at each face it leaves and add 1 at each it enters. The ray is out of the body at 0. The first hit is wrong where skin overlaps.
   - **Outside**: 9 rays spread evenly from square to the upper bone to square to the lower one. The shortest, divided by the length of the outside ray at rest.
   - **Inside**: the ray opposite the middle one, divided by its length at rest.
   - **Hole**: that inside ray enters the body again after leaving it. Its size is the gap between. Look at every degree: the test leg had one 47 mm deep that was open for only 4°.

   Run it on the original. If P is outside the skin at rest, or a ray there has no length, the rest pose itself is broken and the ratios mean nothing until step 3 is done.

3. **Remove what keeps skin apart.** Look for shape keys, Shrinkwrap, collision, cloth or smoothing modifiers on the skin, helper bones that push, and code that moves vertices after skinning. Judge each by which vertices it moves and how far, at rest too, not by its name. Switch them off one at a time and measure.
   Delete from the copy those that move skin at this joint, drivers before their keys, and list them for the user. Keep any that do another job, such as a muscle flexing or a skirt colliding with the leg. When one does both, keep the part away from the joint and clear the rest.
   Done when the mesh is moved by its bones alone at this joint. Measure again: this is the "before".

4. **Joint center.** At rest, P should lie midway between outside and inside, give or take 15% of the depth. Too far inside, and the bent joint gets thin. Too far outside, and a hole opens in a deep bend. Moving a bone changes every clip that uses it, so if it is off by more, show the user before you move it.
   Count the rings of vertices too. The outside needs about nine across the wide zone of step 5. With five, 16 to 19% was lost at 90° whatever the weights. Add rings if there are fewer. Where the budget has no room for them, as on most game fingers, report the number you reach instead.

5. **Half bone and weights.** With two bones, the outside of any joint shrinks to about cos(θ/2): 0.92 at 45°, 0.71 at 90°, 0.5 at 120°. Wider or narrower weights don't change that. One more bone does.
   - Add a bone at P, a child of the upper bone, with the direction and roll of the lower one, that always turns half as far. In Blender: Copy Rotation from the lower bone, local to local, influence 0.5. It follows IK too. Check that it turns by half the angle about the same axis. With the roll 90° off, the outside fell from 0.96 to 0.78.
   - Take the weight each vertex already gives to the upper and the lower bone together, and share it out again. Leave other bones' weights alone.

   ```
   D     = depth of the joint at P, outside to inside, at rest
   axis  = the line through P halfway between the directions of the two bones, at rest
   s     = distance from P along the axis, positive toward the lower bone
   u     = 1 outside, 0 inside: (1 + cos of the angle around the axis) / 2
   width = D × (0.5 + 2 × smooth(u))
   q     = smooth(s / width + 0.5)
   upper = max(1 − 2q, 0)    half = 1 − |2q − 1|    lower = max(2q − 1, 0)
   ```

   `smooth(x)` is x²(3 − 2x), with x held between 0 and 1. The inside is narrow so both halves keep their shape and fold into one crease. The outside is wide so it bends in an arc. Keep `width` at or below the length of the shorter bone, about 1.5 D on a finger. Use the same formula on both sides of the body.
   Done when the checks below hold in the tool.

6. **Clothes.** Give sleeves, trousers, socks and straps that cross the joint the weights of the skin right under them, half bone included, and any shape key you kept there. Count the skin points that lie outside the cloth over them, at rest and at every test angle. Done when bending adds none. Name any that already show at rest.

7. **Export.** Blender's Preserve Volume looks like a fix and is lost in glTF and FBX: 0.98 outside at 90° came back as 0.70. Leave it off. The half bone came back unchanged in both, but only because its movement was baked into the clip. Put one character in each FBX file: with six in one file, Blender baked every clip onto every character and the wrong one played. A clip that doesn't know the bone leaves it still, and the outside dropped to between 0.79 and 0.85 on the test models. So bake it into every clip, or rebuild the half turn in the engine, after animation and IK, for clips from elsewhere.
   The exported file has no constraint left, so turning a joint by hand there proves nothing. Export a second file with a test clip that turns each joint from 0 to 135°, load it at the clip's own frame rate, and run the measure command on that. It says nothing about the clips you deliver, so check the half bone in each of those too. If you can run the project's engine, look there too. If not, say so.

8. **Look.** Before and after side by side, same camera, at every test angle, then the clip that bends the joint most. Compare with the photos: round outside, one closed crease inside, no hollow, no corner. A small pit where the crease ends was still there on the test character. If the numbers hold and the shape still isn't right, for example a missing kneecap, a corrective shape driven by the angle can add it. That comes last, because it hides bad weights. It wasn't tested for this skill.

## Checks

On the deformed mesh, for every joint you fixed. Break each one on purpose once and see it fail.

| Check | Must be | Test leg, two bones with wide weights | Test leg, fixed | Break it by |
|---|---|---|---|---|
| Outside at 90° | at least 0.93 | 0.70 | 0.96 | muting the half bone's constraint |
| Outside at 120° | at least 0.88 | 0.49 | 0.93 | the same |
| Inside at 90° | at least 1.35 | 0.71 | 1.56 | using the outside's width on the inside too |
| Largest hole, every degree up to the furthest | under 1% of D | 42% of D, at 126° | none | the same, measured up to 135° |
| Rest pose against the end of step 3 | no vertex moves by more than 0.1% of D | | | shifting the half bone 2 cm in pose mode |
| Stored weights per vertex | sum to 1, and no more bones than the engine takes, often 4 | | | adding the half bone's weight without taking it from the other two |
| Both outside rows on the exported test clip | the same within 0.03 | | | Preserve Volume on, half bone off |
| Delivered file, loaded again: every clip, at the frame that bends the joint most | the half bone turned half as far as the lower one, within 1°, about the same axis | | | exporting with the half bone's constraint removed, which gives 0° |

Done when all hold, or the report names the joint and angle that don't and why.

## Report

- **The result** first: the file, and before and after at 90° side by side.
- The checks as a table for each joint, before and after.
- What step 3 removed, and what it was for.
- The new bone, and what the engine has to do with it.
- **Still weak**: what a rigger would point at, worst first, shoulders and hips included.
