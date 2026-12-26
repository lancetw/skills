---
name: 3d-anime-character
description: Model a stylized anime character in 3D in separate passes, the way an art lead would direct it. Locks the bare proportions first, then a face of simple planes, hair in separate clumps, and the outfit one piece at a time. After every pass it compares the outline from fixed cameras with the last locked one, so drift is caught before the next pass builds on it.
disable-model-invocation: true
argument-hint: "<character> [reference images or mesh] [3D tool]"
---

# 3D Anime Character

Make: `$ARGUMENTS`. If it doesn't say who the character is, ask once, before starting. Make the remaining design choices yourself and list them in the report.

Adapted from @TeaAndCakeGames: <https://x.com/TeaAndCakeGames/status/2136273569214513469>

**One pass, one decision.** A model asked for in one go comes out as melted plastic. Each pass below settles one thing, locks it, and leaves the rest crude or absent.

Use the 3D tool the user names, else one installed here that can be scripted and can render without a window. Build with scripts, so any pass can be rerun. A head or bust only: skip what it doesn't have.

## Turnaround

Set this up before modeling. One command renders the character from fixed cameras: front, 3/4, side, back. Orthographic, same framing and resolution every time, neutral pose. It saves three sheets:

- **Outline**: solid black on white, no shading.
- **Shaded**: two-tone cel shading.
- **Head**: the shaded head alone, filling the frame. Faults in the face and hair are too small to see on the full body.

It can also render a chosen set of parts alone, so every part is its own named object.

After every pass:

1. Render the locked parts alone and diff them against their locked sheets. A difference this pass didn't set out to make is drift: undo it.
2. Open the sheets of the whole character and look at every view. Fix what reads wrong in this pass, not in a later one.
3. Lock: save the file and the sheets of this pass.

A locked part that turns out wrong is fixed in its own pass, locked again, and the passes after it are rerun. A part still wrong after about three tweaks gets deleted and built another way.

## Passes

1. **Proportions.** A smooth mannequin with a plain head: no clothes, hair, face or anatomical detail. Write the proportions down as numbers in head heights before building: total height, shoulder and hip width, waist, arm and leg length, hand and foot size. Take them from the reference when there is one.
   Done when the mesh measures to those numbers, and the black outline alone shows the intended age, build and attitude in every view.

2. **Face.** Few, large, clean planes, with edge loops around the eyes and mouth. This pass reshapes the front of the plain head, so lock the head again with it. The cheek is one simple surface from eye to jaw, the nose a small wedge, the mouth nearly flat, the chin a clear point. Leave out cheekbones, smile folds and lip volume: realistic detail is what makes it uncanny. Eyes are separate parts, set in far enough to hold up in the 3/4 and side views.
   Done when the edge between light and shadow stays one clean shape on the face as the light moves from left to right, with no blotches; the side view steps clearly from brow to nose tip to chin; and in 3/4 the far eye stays inside the outline of the face.

3. **Hair.** Bangs, side locks and back mass are separate groups, each built from tapered clumps with their own root, direction and tip. A thin cap underneath hides the scalp. One shell over the whole head is a helmet: start again.
   Done when each group can be hidden on its own, the tips and the gaps between clumps show in the outline, no root floats or scalp shows in any view, the crown is round, and the bangs leave the pupils clear in front and 3/4.

4. **Outfit.** One piece at a time, large to small: main garments, then collar, ribbons, trims, layered hems, shoes. Run the whole after-pass check for each piece. Pieces have real thickness and crisp edges, and layers sit apart instead of fusing.
   Done when nothing pokes through, nothing floats off the body in the side view, and each piece still reads at the size the character will be seen. Count poke-through instead of looking for it: paint what should be hidden in a bright test color and count its pixels in every view. Zero means something only after the count has gone up on a layer you pushed through on purpose.

5. **Finish.** Final colors, eye textures, cel shading and line work. Shapes stay locked, so the drift check compares outlines only.
   Done when the full turnaround has been looked at at full resolution, face and hair close-ups included.

## Report

- **The result** first: the file, and the final turnaround sheet.
- **Still weak**: what a character artist would point at, worst first.
- **Not checked**: posing, rigging and expressions, unless they were asked for and tested.
- The proportions used, the design choices the user may want to change, and the commands for the turnaround and for a full rebuild.
