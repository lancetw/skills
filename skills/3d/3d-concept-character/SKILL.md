---
name: 3d-concept-character
description: Build a 3D character that matches its concept art. Draws the character in an A-pose from eight angles, lays the same grid over every drawing and every render, and keeps correcting the mesh until the landmarks fall in the same place in all eight. Takes hours and many tokens.
disable-model-invocation: true
argument-hint: "<character, or its concept art> [face] [3D tool] [time limit]"
---

# 3D Concept Character

Make: `$ARGUMENTS`. If it doesn't say who the character is, ask once, before starting. Steps 1 and 2 need an image generator. With none available, ask for the eight views in that same message. After that the user is away: make the remaining choices yourself and list them in the report.

Adapted from @EvanFurniss: <https://x.com/EvanFurniss/status/2137652826583322942>

**Read positions off a grid.** A concept and a render side by side look alike long before they match. Under the same grid, "the nose is two cells too far back" is something you can see, fix and check.

Use the 3D tool the user names, else one installed here that can be scripted and can render without a window. Everything is scripts, so any round can be rerun.

## Steps

1. **Concept in an A-pose.** One full-body picture from the front: arms straight and about 45° away from the body, legs slightly apart, relaxed face, plain background, even light, no perspective. When the user's art shows another pose, redraw that same character in this one. Hair or clothes that hide the body's outline get a second concept without them.

2. **Eight views.** The same character every 45° around, each drawn with the front view as its reference, at the same size and pose. When the face has to be a close likeness, or the user says `face`, make eight more of the head alone: on the full body the head is only about three grid cells tall. The body views then settle where the head sits and how big it is, and a second run of steps 3 to 5 on the head set shapes the head, face and hair.
   Generated views contradict each other, most often in the hair. Check them two ways:
   - In one row, with lines across at the crown, chin, shoulders, crotch and soles: same heights, same haircut, outfit and age.
   - Each view against the opposite one (180° away) flipped left to right, outlines on top of each other. The two outlines of one character are the same, so a gap is a pose or an angle drawn wrong.

   Redraw what fails. After three tries keep the best one and write down what is wrong with it.

3. **Landmarks, then cameras.** Read these off every view where they are visible, from zoomed crops with a grid on: crown, chin, nose tip, ears, shoulders, elbows, wrists, waist, hips, crotch, knees, ankles, toes. On the head set: hairline, brows, eye corners, nose tip and base, mouth corners, chin, jaw corners, ears. Each is one fixed point on the character, such as the center of a joint and not the edge of the outline, and left and right are the character's own. Have a fresh subagent read them all a second time without your list. The gap that nine out of ten landmarks stay under is the **reading error**.
   Then solve all the views together: one position in 3D per landmark, one scale, and per view the turn and the axis the character turns around. Drawn angles are rarely true 45° steps. Cameras are orthographic and locked from here on.
   Done when the turns and the leftover error are listed per view, and a landmark that stays far off in one view has been read again.

4. **Rough model and measure command.** Build each part as a stack of cross-sections along its landmarks, sized from the concept's edges. For torso, head and legs take the width from the front view and the depth from the side view. Cut the arms square to their own length, with the thickness from the views where they stand clear of the body. Every landmark is attached to the mesh and moves with the surface around it. The command renders all eight views and lays the same grid over concept and render: square cells, numbered rows and lettered columns, 24 rows from crown to soles (crown to chin for the head set), middle column on the turn axis. Per view it gives, in cells:
   - **Landmarks**: how far each is from the concept's.
   - **Edges**: at each row line, how far every edge of the render's mask is from the concept's, inner edges too, such as between arm and torso. Pair each with the nearest edge facing the same way.
   - **Mismatch**: the share of the two masks together that only one of them covers. A shape can pass every landmark and still be wrong here.
   - **Sheet**: concept, render, and both outlines over each other, all under the grid, with the worst spot marked.

   Done when moving one landmark by a known amount moves its projected position by the expected amount in each view and moves no other landmark.

5. **Correct, render all eight, measure, look.** Most of the run goes here. First list the **disputed spots**, where the drawings contradict each other: follow the front and the side, and leave the spot out of every number in the view that lost. Add to the list whenever two views ask for opposite things. Then go part by part: body, head, face, hair, clothes. Each round:
   - Take the place on this part with the largest error, whichever view shows it. Work out which way the mesh has to move from two views at once: the front gives width, the side gives depth.
   - Change that one thing. Shape comes first, on a mesh dense enough to sculpt. Clean topology waits for step 6.
   - Keep the round only when the total mismatch over all eight views fell and no landmark or edge in any view is worse than its best so far by more than the reading error. Otherwise undo it, try half the step once, then move on to the next place. Judging only the place you aimed at lets two views push it back and forth forever.
   - A limb, hair group or garment that still looks wrong or lumpy on the sheets after about three kept changes gets deleted and built another way. Keep the new one when the total mismatch fell, and start its best values over.
   - Open the sheets after each part, and at least every ten rounds. Numbers miss a face that looks younger than the concept, flat cheeks, or hair that reads as a helmet.

   A part is done when all its landmarks and edges are within the reading error in every view and its sheets show nothing a character artist would point at, or after ten different places on it in a row without a gain. With a time limit, share it out over the parts before starting, so the head gets its turn. Say in the report how each part ended.

6. **Finish.** Colors and materials from the concept, lit like the concept. For a game or an animation, build a clean low-poly mesh over the shape, with edge loops at every joint that bends, bake the detail into a normal map, and run the measure command on that mesh too.

## Report

- **The result** first: the file, and one sheet with all eight concepts above all eight renders at the same scale.
- Mismatch and mean error per view, rough model → final, next to the reading error, and how each part ended.
- **Still weak**: what a character artist would point at, worst first.
- **Disputed spots**, and which drawing was followed.
- **Not checked**: rigging, posing and expressions, unless they were asked for and tested.
- The choices the user may want to change, and the commands for the measurement and for a full rebuild.
