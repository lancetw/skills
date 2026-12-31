---
name: 3d-anime-fit
description: Make a finished 3D anime character from a reference sheet by fitting a ready-made base mesh to it. Reads the face off the drawing as points, solves a clean quad face and body to them, corrects the outlines by hand, then adds outfit, hair and cel shading one layer at a time, each checked before the next.
disable-model-invocation: true
argument-hint: "<front view> [side and back views] [polygon budget] [hair: solid | cards] [3D tool]"
---

# 3D Anime Fit

Arguments: `$ARGUMENTS`. Required: a drawing of the character from the front, face level, both eyes open. Side and back views make the hidden half less of a guess. In one message, before starting, ask for whatever is missing of these:

- the front view;
- the **polygon budget**: a limit for the whole model, in faces or triangles, or low, medium, high, or "you choose". For scale, the author's dressed character has 21,535 faces in low poly and 210,908 subdivided;
- the **hair**: solid locks with thickness, or hair cards (thin sheets).

After that the user is away: make the other choices yourself and list them in the report. The base is a woman's body, and its `breast` and `glutes` ratios go down to 0. For anything that isn't human, or with no drawing at all, tell the user about `/3d-anime-character`.

Adapted from @toyxyz3: <https://x.com/toyxyz3/status/2138197822147297465>. The method and the fitting tool, Face Lab, are toyxyz's [Anime Character AI Guide](https://github.com/toyxyz/Anime-Character-AI-Guide): guide and base mesh under CC BY 4.0, code under MIT. This skill puts its stages in order for a run without the user, and adds the move into Blender.

**Fit first, layers after.** The collar sits on the neck and the bangs on the forehead. Move the chin after they are built and they get built again. So face, body and outlines are finished and saved before any cloth or hair exists.

## Setup

Clone the guide at commit `22ed72c23f65a1c6ffe12110f6e3625a2ecdfd8e` into a work folder: 110 MB to download, 280 MB on disk. On a slow line that took half an hour, so run it in the background. It needs Node.js 20 or later and no packages. Run its commands from `Face_Lab/`. Keep the user's drawings and all results outside the clone and out of version control.

`Guide.md` is long. `Sections.json` gives the lines of each section, and the IDs in brackets below say which to read before that step. Start with REF-1 to REF-4. Where the guide stops to ask the user, use the answers from the start.

## Steps

1. **Face** [HEAD-0, EYE-0, and "Fit with one front view" or "Using a 2D side view" in `Face_Lab/Engine/AGENTS.md`]. Write the job file: pixel positions of eye corners, lids, iris, nose, lips, jaw and chin.
   - `node Engine/agent.cjs --schema` lists every field. Take the structure from `Engine/FrontExample.json` (front only) or `Engine/GuidedExample.json` (front and side), and replace every coordinate and parameter with this character's. "Eye level" in the schema is halfway between `upper` and `lower`, not the center of the iris: a few pixels off there shifts the lids by as much.
   - Read positions off zoomed crops with a grid on, then convert them to the pixels of the full picture. Have a fresh subagent read them again without your list and write them to a file. Wait for that file, then settle every point where the two differ by more than the width of the drawn line, or by 1% of the face width where no line is drawn.
   - `outer` is where the lids meet. Under a thick outer lash that corner is hidden, further out than the last visible white. Placed on the visible white, it made the whole eye 10% narrower.
   - Points under hair go in `estimated`. The tool fills depth from its 12 stored faces, and that is a guess too: name it in the report.
   - Solve with `node Engine/agent.cjs <job> <new folder>`. Look at `Preview.png`, `Lines.svg` (target in color, mesh in black) and the errors and warnings in `Report.json`. With a side view the tool fits its features and not its whole outline, so read `profileRmsPx` as information: the guide's own example ends at 5.9 pixels.
   - `Report.json` compares the mesh with the points you typed, so a point read wrong still scores well. Lay the front view of the solved face over the drawing as well: lash tips, white, iris, brows and chin must land on the drawn ones.

   Done when every eye, lip and jaw line of the solved face lies on the drawing to within the width of the drawn line, each warning is fixed or explained, and the face reads as this character.

2. **Body** ["Body fitting" and "Agent task" in `Face_Lab/Wrap/README.md`]. Copy the solved `Fit.json` and add a `body` block of ratios. `node Wrap/fit.cjs --body-ranges` lists them. Measure the body under the clothes, without hair, hat or heels.
   - Choose `low` or `final` first (for "you choose", `final`) and tune on that one. With the same ratios the `final` body is thinner, by up to 8% at the top of the thigh.
   - The head keeps its size, so every length you change also changes the **head count** (height divided by crown to chin). Go in this order: `frame` until the head count fits, then `torso`, `leg`, `neck` and `arm`, then `frame` again, and the widths last.
   - The tool draws no picture of the body. Render the OBJ straight from the front and side with the tool from step 4, scaled to the drawing's height. Give each landmark one rule that works on both pictures, such as waist = narrowest row, hips = widest row, chin = read from the side. After each run, write down its height, its width and its depth from the side, next to the drawing's.
   - A solve takes seconds, so repeat until they agree. Hip, glute and thigh ratios move the same outline: when fixing one breaks another, solve them together with a least-squares fit to the outlines. In the test, going round one ratio at a time drifted away.
   - `bodyAdjusted: true` means the mesh cut into itself, so the tool pulled **every** ratio toward its default. Compare `bodyApplied` with what you asked for, and ease the one extreme ratio yourself.
   - The skin is about 7,600 triangles in `low` and 30,500 in `final`. Eyes, brows and lashes add about 12,500 to either, more than the whole `low` skin. Pick the skin that leaves room for the outfit and hair. On a tight budget, rebuild the eye parts simpler.

   Done when the head count is within 2% of the drawing, and shoulders, waist, hips, crotch, knees, ankles and fingertips are within 1% of the body height, in height and width, and in depth if there is a side view.

3. **Outlines** [MESH-1, HEAD-1, HEAD-2]. The solved fit is a start. Lay the mesh's outline over each drawing at the same scale and pose, and correct where it drifts: jaw into neck, nose, shoulders, waist, limbs.
   - Correct the face in `Edit.json` and solve again, then rebuild the body from the new `Fit.json`. First run the untouched `Edit.json` into a new folder and compare the two `Fit.obj` files: they must be identical, or your edits start from a different face.
   - What the ratios can't reach gets moved in the 3D tool, after step 4. That comes last, because every new solve replaces the mesh.

   Done when the outline is within 1% of the body height in every view that was drawn, or the spot is in the report with the reason. Save this as the **approved fit**.

4. **Into the 3D tool.** Use the one the user names, else one installed here that can be scripted and can render without a window. Everything from here on is scripts.
   - `Body_Fitted.obj` is the skin: head and body in one mesh, in quads. `Body_Fitted.glb` has the same skin in triangles, plus eyes, brows and lashes. Render the untouched GLB from the front first, to compare with. Then take the skin from the OBJ and the other parts from the GLB, and delete the GLB's `Connected_skin`. Leave the `Head_Fitted` files out, or the head is there twice.
   - Both are in meters, Y up, facing +Z. Blender's importers turn both the same way, facing −Y.
   - The skin comes without UVs, rig or expressions. Unwrap it before painting. The blink and mouth shapes in the solver's `Fit.glb` belong to another mesh and can't be copied over by vertex number.

   Done when a render from the front lies on the outline of that first one, and the skin is one connected piece made of quads, open only at the two eye sockets. Then make the last corrections from step 3. A 45° view in plain gray, cast shadows off, must show no dent, ridge or blotch while a light moves from left to right. The base mesh has creases of its own: render a fit with default ratios the same way and count only what is new. Save the approved fit again.

Build every piece of steps 5 and 6 the way the author's timelapse does: low poly first, then subdivided, then points moved on the dense mesh. Keep the low version, for the budget and for later changes.

5. **Outfit** [OUT-0, OUT-1, MESH-2]. One garment at a time, from the body outward. First a plain shell with no belts, trims or outlines. Trace each opening on it: one waist and two leg holes for shorts, one hole per finger for fingerless gloves. Look from below. Then thickness, a turned-in hem, and details.
   Keep the whole skin. List the parts that are covered from every side, and let the user decide about hiding them. Blender's Mask modifier can't carry that choice into a glTF: exported without applying modifiers all the skin is back, and with it the hidden skin is gone for good.
   Done when the plain shell already reads as the garment, and nothing pokes through.

6. **Hair** [HAIR-0, HAIR-2, HAIR-3]. Build it the way the user chose, all of it. Large masses first, seated on the scalp, with a cover underneath. Behind an ear, the hairline follows the line where the ear joins the head, not the ear's outer rim, or a strip of skin shows.
   If the drawing shows eyes or brows through the bangs, read HAIR-4: a soft see-through gradient on that part of the hair, with no holes cut in it.
   Done when no scalp shows, and no root floats, with hats and ribbons hidden.

7. **Finish** [SHD-0]. Unwrap, paint, then a material each for skin, hair, cloth and metal, tuned under one light. The face gets a painted shadow map that follows the light's direction, so its shadow stays one clean shape. Then render, fix the worst thing, and render again.
   Cel shading made of nodes is lost in glTF: a Shader to RGB material came back plain white. Deliver the tool's own file as well, or bake the look, or rebuild the shader in the engine, and say which.

8. **Delivery** [QA-6]. Export, open the export in an empty scene, and run the checks on that.

After steps 5, 6 and 7, compare the skin with the approved fit. A vertex that moved without a reason is drift: undo it. When a fault shows up late, repair the first step where it can be seen and redo what sits on top of it.

## Checks

| Check | How | Must be |
|---|---|---|
| Budget | Count triangles in the export, outfit and hair included | under the limit, in the unit the user gave |
| Fit kept | Distance of each skin vertex from the approved fit | zero, except where you meant to move it |
| Coverage | Paint what must stay hidden (scalp, covered skin, inner faces) in one flat test color. Render every 15° around, at every 15° of height from −75 to 75°, plus nearly straight down and up | no pixel of that color |
| Openings | The same renders | every designed opening still open |
| Face in the light | Turn the light once around the head | one clean shadow shape, no flip, no patch |
| Export | The same views, before export and after reopening | same shape, parts and materials, or the difference is in the report |

Zero in the coverage row counts only after the color has shown up on a layer you pushed through on purpose.

## Report

- **The result** first: the file, and a sheet with the drawings above the renders from the same angles.
- The checks as a table, and the triangle count next to the budget.
- **Still weak**: what a character artist would point at, worst first.
- **Guessed**: every part no drawing shows.
- **Covered skin** the user could hide, and what the export would lose.
- **Not checked**: rig, posing and expressions, unless they were asked for and tested.
- **Credit**: the model contains toyxyz's base mesh. Anyone who shares or sells it must credit toyxyz, link the guide and CC BY 4.0, and say what was changed. Give the user that line ready to paste.
- The choices the user may want to change, and the commands for each stage.
