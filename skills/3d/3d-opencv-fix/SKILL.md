---
name: 3d-opencv-fix
description: Fix any 3D model against its reference pictures, with OpenCV as the ruler. Works out the camera behind each picture, then measures outlines, misplaced parts, symmetry and shading by script. The agent fixes the model from those numbers, looks at one sheet instead of many renders, undoes rounds that didn't help, and checks the end result from angles it never worked on.
disable-model-invocation: true
argument-hint: "<mesh, .blend or build script> <reference pictures or mesh> [what looks wrong] [max rounds]"
---

# 3D OpenCV Fix

Arguments: `$ARGUMENTS`. A model and at least one reference are required. Ask for whichever is missing. When one of these fits better, say so before starting: `/3d-face-fix` for a face against drawings, `/3d-head-fix` for a head against a 360° video, `/3d-concept-character` to build a character from concept art.

Adapted from @gznnk_: <https://x.com/gznnk_/status/2136648780338618635>, who gave the agent OpenCV and showed the sheets it made for itself, and from the workflow @JamesDa55049936 wrote around that picture: <https://x.com/JamesDa55049936/status/2137798269770076571>. The numbers below come from tests made for this skill, on two heads and two jugs damaged on purpose in known ways.

**The script measures, you look at one sheet.** Two renders side by side look alike to an agent long before they match, and every full-size picture you open costs tokens in each later request. Let Python compare the pixels, and open only what it put together.

Work in a new folder beside the model. The original stays as it is, and every round saves its own model. Everything is scripts, run with `uv run --no-project --with opencv-python-headless --with scipy python <script>`, or `pip install opencv-python-headless scipy` in a virtual environment.

## Steps

1. **Set views aside, before opening any picture.** With four or more references, pick one by file name as **held-out**. Add two angles that no reference shows, one of them under another light. Until step 6 you don't open them, render the model from them or print how well it fits them. Only the camera of the held-out reference is solved.

2. **Line up with each reference, once.** Solve the angle, height, shift and scale (or lens and distance) of the working references in one least-squares fit. Export the triangles once and draw them with OpenCV, far to near, one value per part, because a 3D tool is too slow inside a fit. Draw at double size and shrink, or thin parts come out fat, and go on only when each part overlaps the 3D tool's own mask by 0.99 or more. Where parts pass through each other, split the triangles in four first, or their order comes out wrong. Compare with the same parts cut out of the pictures by hue. Points you can name in both, such as corners or eye corners, help when there are any.
   - **Let each separate part shift and turn in the same fit**, about its own center and by the same amount in every picture. A part in the wrong place otherwise bends the cameras, and what it had to move is your first fault. On one jug, holding the parts still left five times the squared error and showed neither the low handle nor the shifted lid. On another, the fit gave every shift within 0.003 and the tilt within 0.2°, and the cameras within 1°.
   - **Hold what the pictures can't tell.** The largest part stays still. Around a round body, a handle that swung sideways looks the same as cameras that all turned, so hold the handle's sideways shift at 0. A round part's spin is held too. Name these in the report as guesses.
   - Use quarter-size, blurred masks and sharpen them in two or three passes. Take central differences with a fixed step per value (about 1° or 1% of the model's size): a step relative to a value that starts at 0 never moves it. A good start takes about a minute.
   - **Give all pictures of one set the same lens or scale, height and tilt**, unless they clearly differ. Free per picture, they bend to hide a shape fault: a chin pushed up tilted the back camera by 2.3° and the cap by 5°. In perspective, fit the ratio of lens to distance.
   - Start from the angles the file names give, then with all of them 20° more and 20° less, then with each view on its own turned to its mirror angle, since "side" doesn't say which side. In perspective, do this at three distances. Wrong fits look believable, with several px left in every view and sometimes absurd distances. The right one shows up from several starts with the same numbers, far below the rest. A gap in the same place in every view, where nothing should be wrong, is the camera and not the model.
   - Solve the held-out camera last, alone, with everything else locked, so its picture doesn't help place the parts.
   - Then lock the cameras, and put the parts back where they were: moving them is the work of step 5. After a large shape repair the cameras may be solved once more, and every number is then measured again from the original model on. Scaling or cropping each picture to its own outline hides errors: a model 10% too small scored an overlap of 0.81 with a fixed camera and 0.99 after such a crop.

   Done when model and reference outlines are drawn over each working reference and you have looked at them once, on one sheet.

3. **Render and measure commands.** Render the model from every working camera, plus front, 45°, side and back where no reference covers them, in a tool that needs no window. Same light and resolution every time. Per view save **color** on the reference's background, for Outline and Shading, and **parts** in flat colors without light or smoothing and **normals**, for Change.

   Cut the subject, and each part that has its own color, out of the reference and out of the model's color render with the same code. A cut-out sits a pixel or two off the true edge, and this way both are off by the same amount. A second way of cutting doesn't show it, because both can be off alike. Fill slits and specks in every mask, the seams between joined parts too, or a few background pixels beside an eye become the worst error. Keep real openings, such as the inside of a handle or the space between arm and body, and measure their edges too.
   The **noise floor** is one number for all views: the lowest mean outline distance that step 2 left on any part in any view, and at least 0.5 px. The best match shows how well these pictures can match at all. A higher leftover elsewhere is a fault in that part's shape, not noise. The floor applies to mean outline distances only. The worst distance only says where to look.

   | Measure | Finds | Blind to |
   |---|---|---|
   | **Outline** against the reference, whole and per part: mean and worst distance with its place, and overlap (IoU) | Wrong proportions, parts in the wrong place | Anything inside it: a dent in the cheek left the overlap at 0.9997 or more in all six views |
   | **Mirror**: each vertex against its twin on the other side, for a model that should be symmetric | One-sided dents and bulges, with their size | Which side is wrong: try the repair on each and let Shading or the outline decide |
   | **Shading**: fit the reference's color as a smooth function of the model's normals (9 spherical harmonic terms, per material), and map what the fit can't explain | Whether a repair inside the outline is right: compare the leftover before and after on the pixels the repair touched. Mending the dented cheek cut it by 40 to 55% there in three views and left the rest as it was | Where the faults are: eyes, creases and cast shadows are always brightest on the map. Useless on line art or painted light, and for a part that moved as a whole |
   | **Gap**: distance from one part to the nearest surface of its neighbor, negative inside it, as a heat map | Floating parts, open seams, parts through each other | Which gaps are meant to be there. Measure it only where the pictures or the user show parts that should touch or stay apart |
   | **Change** since the last kept round: model against model, outlines and normals | Damage outside the place you worked on | Whether the change is good |

   When a reference is a mesh or has a depth map, measure depth against it too, and skip the shading fit.
   Keep plain color difference out of it. Turning the light by 90° on an unchanged model marked 52 to 78% of its pixels as different, and a real dent less than 1%.
   Done when moving one part by a known distance shows as that distance under Change in every view that can see it, denting a scratch copy changes the normals pass there, and two runs on one model give the same numbers.

4. **Look for faults in this order**: whole parts moved, turned or scaled, then large shapes, then small ones. A cap that floats hides the back of the head and spoils every number around it. Start with what the user said looks wrong. List each fault with its size, place and the measure that shows it.

5. **Rounds.** One fault per round.
   - Take the direction from two views at once: the front gives width, the side gives depth. When a single view shows the fault, fit the repair to that outline, leave out the stretches that belong to other parts, and write down what stays a guess, such as how wide the repair is.
   - Move and turn a whole part as an object, both in one round, because the outline can't tell them apart. Step 2 already gives the amounts.
   - Move vertices only for a part's shape. Where the shape has a rule, restore it instead of pushing: copy the good twin of a symmetric part, or give each ring of a turned one its median radius and even spacing. Otherwise push with a smooth falloff.
   - Change the model only. Apart from the one new solve in step 2, cameras, light, masks and the measure command stay locked: a fault moved out of sight is not fixed.
   - Keep the round when the mean outline distance around the place you repaired fell by more than the floor, or to within it, and no part's mean rose by more than the floor. Measure around the place, not over the whole part: mending a temple took the worst distance from 8.8 to 2.0 px and moved the head's mean by 0.12. For a fault inside the outline, Shading or Mirror has to fall clearly in every view that sees the place, while the outlines hold. When Gap or Change jumps, look at the place. Otherwise put the last kept model back.
   - The command itself adds a line to the log: what changed, the numbers before and after, kept or undone.
   - **Look at one sheet, not at renders**: the two or three worst places, cropped from the full-size pictures with the same box, as columns, with reference, last kept and this round as rows, at most 1500 px on the long side. Hide the part in front when that is where the fault is, and use normals or a plain grey material for a surface inside the outline. Open it when a fault rests on Shading, Mirror or your eye, when a part is finished, and before the last round. Outline numbers alone settle the other rounds.

   After two undone rounds on one place, change the method, not the amount. Stop when the list is empty and every mean, of the parts and around the repaired places, is within the floor, after three undone rounds in a row, or at the user's limit, 12 rounds if none was given.

6. **Held-out views.** Open them now. The held-out reference must have improved like the others. In the angles without a reference, compare original and final and look for new damage. If something got worse, the fixes fit the pictures and not the shape: find the round that did it from the saved models, undo it, and measure all views again. After that these views no longer prove anything, so say so in the report.

## Report

- **The result** first: the new file, and one sheet with reference, original and final from every angle, held-out ones marked.
- Each fault: its size, the repair, and which measure showed it.
- Per view: mean and worst outline distance and overlap, before → after, and the noise floor.
- Rounds kept and undone, and why it stopped.
- **Guesses**: what step 2 held still, symmetry, if a repair relied on it, the extent of repairs only one view could see, and surfaces judged by eye.
- **Still weak**: what a modeler would point at, worst first.
- The commands that render, measure and build the sheet again.
