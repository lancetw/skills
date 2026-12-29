---
name: 3d-face-fix
description: Fix a 3D character's face so its outline and eyes match the drawings it was made from. Draws both as lines on top of each other at the same angle, measures the gap at even heights from top to bottom, and moves the mesh where the numbers say, in the front, 3/4 and side views together. Keeps the topology and writes a new file.
disable-model-invocation: true
argument-hint: "<mesh or .blend> <drawings of the face: front, 3/4, side>"
---

# 3D Face Fix

Arguments: `$ARGUMENTS`. A face mesh and at least one drawing of that face are required. Ask for whichever is missing. With a single drawing, say before starting that the directions it can't show will stay as they are. For a video of the head turning 360°, tell the user about `/3d-head-fix`.

Adapted from @ojigineko_tips: <https://x.com/ojigineko_tips/status/2137132559045935551>

**Compare lines, not pictures.** Two shaded faces side by side look alike until one's outline is drawn over the other's. Every fix below starts from a gap with a height, a sign and a size.

Work in a new folder beside the mesh. The original file stays as it is. Everything is scripts, with one command that measures every view.

## Steps

1. **Trace the drawings.** For each drawing, at its full resolution, save as points in its pixels:
   - the **face line**: the edge of the skin. Temple, cheek, jaw and chin in front and 3/4. Forehead, nose, lips and chin in the side view.
   - each **eye line**: the closed edge of the visible eyeball, inside the lashes.

   Where hair or a hand covers the edge, end the line and start it again after. A guessed stretch becomes a wrong face. Then trace every line a second time by another route, such as points placed by hand against a color threshold. The gap between the two is the **tracing error**.
   Done when both lines are drawn over each drawing and you have looked at them zoomed in on the chin and on each eye.

2. **Match each view before moving the mesh.** A camera a few degrees off shows gaps that aren't there, and closing them ruins a good face while every score improves.
   - Landmarks: eye corners, base of the nose, mouth corners, and the top, bottom and back of each visible ear. The ears are needed, because they sit far behind the rest. An ear's top and bottom give only a height, its back edge only a sideways position.
   - Solve all drawings together with a robust fit: turn, nod, tilt, scale and position per drawing, plus **one 3D shift per landmark, the same in every drawing and mirrored left to right**, pulled weakly toward zero. The drawn ears or nose may really differ from the mesh, and without the shift that difference bends the cameras. In a test where the drawn ears were wider than the mesh's, cameras solved from fixed landmarks were 3° to 5° off in three of four views, and the fix ended no closer to the answer. Solved together, the same fix got closer.
   - Leave out the chin and the whole face line, or the camera absorbs the error you are looking for.
   - Start from an orthographic camera. Drawings from one sheet have scales within a few percent of each other, not equal, and nod and tilt are usually a few degrees. Pull toward both weakly.
   - "3/4" and "side" are names, not angles: the source's four views came out at 27°, 44°, 83° and 89°. Solve the front and side too.
   - Solve again with each landmark left out in turn. The most the mesh's face line moves is its **camera error**, and the most the eye offsets of step 3 change is the eyes'. Tracing error plus camera error is the **noise floor**, one for the face line and one for the eyes in each view: a smaller gap counts as matched. The face line's floor is often several times the eyes' and would hide every eye gap.

   Look at the mesh's nose, mouth and ears drawn over each drawing. When nose, mouth and ears all sit off in the same direction, the camera is wrong, not the face.
   Done when angles, landmark errors and both noise floors are listed per view. Then lock the cameras for every later round. When even the largest gap of a view's face line, or of its eyes, is under the noise floor, that line is only looked at in that view, never fitted.

3. **Measure command.** From each locked camera, take the same lines off the mesh: the visible edge of the face with hair, lashes and clothes hidden, including the jaw where it crosses the character's own neck, and the edge of the eyeball that lids and lashes leave visible. Where the drawing's line has a gap, the mesh's line gets the same gap.
   - **Face line:** at about 15 even heights, the sideways distance between the lines. Minus means the mesh falls short of the drawing, plus means it sticks out. Where the line runs flatter than 45°, as under the chin, step sideways and measure up and down instead.
   - **Eyes:** the offset of both corners, the height of the highest and lowest points, and the opening's width and height against the drawing's.
   - **Drift:** how far the skin between the lines (nose, mouth, front of the cheeks) has moved from the original mesh, mean and largest. No line sees it, so it is the one number that shows a face being ruined while the lines close.
   - **Score** per view, face line and eyes apart: the mean size of the offsets, and the worst one with its height. Give every number in pixels and as a share of the distance from eye line to chin.
   - **Sheet** per view: the faded drawing, its lines in red, the mesh's in blue, a green tick with the signed number at each height, the landmarks of both, and zoomed panels of the chin and each eye.

   Count the heights where the mesh has no line near the drawn one, and report them beside the score. A round that adds one is not a gain.
   Done when shifting the whole mesh 10 px sideways in a scratch copy changes every sideways offset by 10, toward plus on the side it moves to and toward minus on the other, except where the nearest edge is now a different one.

4. **Fix.** Only gaps above their own noise floor. With four or more drawings, keep one 3/4 out of the fit and only measure it. It catches a wrong camera, but not drift. Each view can only correct what lies across its own line of sight: the front gives width, the side gives depth, both give height. When both fit and the 3/4 doesn't, the roundness of the cheek between them is wrong.
   - Solve for all views at once: the smallest smooth move that closes the gaps, fading out within about a fifth of the distance from eye line to chin. Fixing one view at a time undoes the last one.
   - **Smooth along the mesh, not through space.** Penalize the difference between each vertex's move and the mean move of the vertices it shares an edge with, and let the move fade by holding vertices more firmly the further they are from any line. A field that fades with straight-line distance, such as radial basis functions, also drags skin that is near in space but not along the surface. In a test with a known answer, the same solve ended further from the answer than the untouched face with such a field, and closer with the smoothing along the mesh, at every strength tried.
   - **Hold what no line measures.** The skin between the lines enters the same solve as points that stay where they are, in depth too. The landmarks from step 2 enter it as well, so a nose or mouth that is off in the drawings can still move. In a test with a known answer, the lines closed to a few px without this while the skin between them drifted by about 40 px, and the face ended up two to four times further from the answer than before the fix.
   - The outline is wherever the surface turns away from the camera, so after a move different vertices form it. Every round, take the lines off the moved mesh, then solve the whole move again from the original mesh. Moves added on top of each other pile up drift.
   - Parts that nearly touch without sharing an edge, such as the two lips or the chin and the inside of the mouth, are tied together in the solve. Otherwise they pass through each other.
   - Lashes and brows follow the skin under them in every round.
   - Once the face line fits, move the eyes on their own: shift, scale and tilt each opening. **Start with a tight patch**: full strength inside the opening, the mesh's or the drawn one, whichever is larger, fading to zero at 1.3 times its half-width and half-height from its center. When a face flips or the lids cut into each other, widen to 1.6, then 1.9, and keep the first without folds. If 1.9 still folds, scale the opening less and report the gap left. In a test with a known answer, an opening that had to grow a lot folded 36 triangles at 1.3 and 4 at 1.6. At 2.4 none folded, but the patch undid everything the face line had gained. The eyeball moves only when the iris is off too.
   - When every fitted view is done and the 3/4 kept out has improved with them, add it to the fit and solve once more. Say in the report that it no longer checks anything.
   - Vertex count, order, faces, UVs, weights and materials stay identical. Shape keys move with the basis.
   - A mesh that was symmetric stays symmetric: views from the left and the right correct the same half.

5. **Judge.** Measure every view again. Keep the round only when the gap you aimed at shrank, no view's face line or eyes got worse by more than their noise floor, the view kept out of the fit included, the mean drift is within the face line's noise floor or the landmark gaps that called for it, the largest drift sits next to a line that moved at least as far, the nose, mouth and ears still sit on the drawn ones, there are no new flipped or self-intersecting faces, and a light swept from left to right shows no new dents. Otherwise restore the previous mesh.
   Drawings of one face often contradict each other. When a gap closes in one view only by opening in another, leave it between the two and write down the spot and both numbers.
   Then take the next largest gap. Stop when every view is at its noise floors, or after three rounds in a row without a gain.

## Report

- **Result** first: each view's scores before → after next to their noise floors, which view was kept out of the fit, the drift, and the worst gap left.
- The sheets before and after, and a shaded render beside each drawing at the same angle.
- **Where the drawings disagree**, with the numbers, for the user to pick a side.
- **What no line covered**: stretches under hair, and directions without a drawing.
- The new mesh, and the commands that measure and rebuild it.
