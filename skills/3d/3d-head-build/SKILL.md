---
name: 3d-head-build
description: Build a 3D anime head from one illustration. Draws the character without hair, has that head turn 360° on video, and models it until the outline matches six frames of the turn. Then poses it like the illustration to check that the face is still the same person, and looks for dents and ridges in plain gray clay. Stops before hair and body.
disable-model-invocation: true
argument-hint: "<illustration> [360° video of the hairless head] [3D tool]"
---

# 3D Head Build

Arguments: `$ARGUMENTS`. An illustration that shows the face is required. Step 1 needs an image generator and a video generator. If one is missing and the user gave no video, ask for the video before starting, or for the six drawings that can stand in for it. For a head that already exists and only needs correcting, tell the user about `/3d-head-fix`.

Adapted from the review sheets of @Toshi_nyaruo_AI: <https://x.com/Toshi_nyaruo_AI/status/2137726189213225130>. Splitting the character into parts first comes from @fe_yukichi: <https://x.com/fe_yukichi/status/2132050622853820553>

**Two judges.** The **turn** (the video) shows every side, but a generator made it up. The **illustration** is the character, but shows one side. The turn decides the skull, the profile, the back and the ears. Where the illustration shows the face, it overrules the turn.

Use the 3D tool the user names, else one installed here that can be scripted and can render without a window. Everything is scripts. Number the revisions (P01, P02, …) and keep every file and sheet.

## Steps

1. **Material.** Skip what the user already gave.
   - **Hairless head**: the character from the front, level, bald, with ears and neck, in the illustration's own style.
   - **Parts**, each drawn alone: brows, upper lashes, eye whites, irises, lower lashes, and the ear from the front, 3/4 and side.
   - **Turn**: a video made from the hairless head. One full turn at a level camera, with the expression, size and light held still.

   Done when the hairless head has been compared with the illustration (eye shape and spacing, mouth, chin), and the turn has been watched for a face that changes, grows or nods on the way. Redo what fails. After three tries keep the best and write down its fault.

2. **Six frames.** Front, 3/4 front, right, left, 3/4 back and back. Right and left are the character's own, and both 3/4 frames show the same ear. Find each by what is inside the outline, such as where the ear sits and how wide the iris is, since generated turns run at an uneven speed: in the source's 192 frames the back was frame 110, not 96, and in profile the outline stood still for 12 frames while the ear slid 40 px. Cut all six with one crop box at one scale.
   Read these **landmarks** off every frame where they are visible: pupils, brow ends, nose tip, mouth corners, chin, eye corners (where the lids meet, without the lashes), and for each ear its highest point, lowest point and the upper end of the line where it meets the cheek. Have a fresh subagent read them again from these definitions, without your list. A gap far above the rest is a slip or two meanings of one landmark: settle it and read again.
   Then solve all six frames together: one 3D point per landmark, mirrored left and right, and one turn angle and shift per frame. The angles must follow the order of the frames. A view that shows little more than the ears can come out mirrored with a small error, so give it one more point, such as a lash that sticks out past the cheek. Lock these cameras. From here on only the mesh moves.
   What the solve can't fit is the frames contradicting each other. A landmark's **floor**, per view, is the largest of that leftover, the gap between the two readings, and 1% of the head's height, plus 1 px. A landmark drawn beside the outline, such as a brow end in profile, gets the width of the drawn line on top.
   Done when frame number, angle and floors are listed per view.

3. **Measure command.** It renders the six views through the locked cameras and gives, per view, in pixels of the video:
   - **Outline**: the mean distance between the edge of the model and the outer edge of the drawn line, measured both ways, and the worst spot. Cut the neck off both along one line, from under the jaw to the nape. If the chin moves later, move the line with it. A worst spot right at the cut only measures the cut.
   - **Inside**: the distance between landmarks. The outline can't see these. The source's right side scored 0.73 px with an ear of visibly the wrong shape.
   - **Sheet**: the frame, the model in plain matte gray, and the two outlines drawn over each other, in the same box, with the numbers above.
   - **Light sweep**: the front, 3/4 and side in gray without drawn lines, under one light that moves from left to right and then from above. A sharp edge from the jaw to the nape was plain here and nearly invisible on the sheet.

   Done when moving one ear sideways by a known amount in a scratch copy moves its landmarks by that amount times the cosine of the turn angle, and moves no other landmark.

4. **Model.** The bald head, large to small: skull and jaw, then the profile from brow to chin, then eye sockets and mouth, then ears. Start from a coarse cage under a subdivision modifier and add points only where a shape needs them. Pulling a dense mesh onto the outlines crumples everything between them: a trial run got every outline within 2.2 px, better than the source's worst view, on a head with a snout and a dented skull. Between the outlines only the gray pictures tell you the shape.
   The profile fixes only the center line. Shape the strip beside it too, or the nose and lips become one sharp keel, as in a trial run that never got rid of it.
   Brows, lashes, whites and irises are separate objects made from the parts. Keep the two halves mirrored, with edge loops around the eyes and mouth.
   Each revision fixes one thing, the worst number or the worst thing in the gray pictures, then runs the measure command and opens the sheet and the sweep. Keep it when that thing improved, no other landmark got worse by more than its floor, no outline by more than 1 px, and the sweep shows no new lump, dent, ridge or hole. Landmarks of a part you haven't modeled yet don't count. Otherwise go back.
   Done when every landmark is within its floor, every outline within 0.5% of the head's height, and the sweep would pass as an unpainted figure of this character. The outlines get there within a few revisions, long before the face is right. Also stop after five revisions in a row without a gain, and say so.

5. **Face against the illustration.** Solve the turn, nod and tilt of the illustration from pupils, eye corners, nose tip and visible ears, using only those within their floor in every view that shows them. Leave out mouth and chin, which this step judges. Render the model in that pose and lay it over the illustration by the two pupil centers, using only rotation, shift and one scale. With the distance between the pupils as 1, compare:
   - from the pupil line straight down to the mouth, and to the chin;
   - the width and opening of the eyes, as the mean of the two, since the model is mirrored;
   - how much of the iris the upper lid covers, with its full height taken from the parts.

   The pose is a guess, and these numbers move with it. Solve it again with each landmark left out in turn: the range a number covers, plus one pixel of the illustration at each end, is what the model could be. An illustration number outside its range is **off**. Inside, it is **undecided** and stays as it is.
   Then look at the two faces: same age, same mood, same person?
   Move what is off to the illustration's number, then solve the pose and run the measure command again. Whatever moved along with the fix, such as the nose or the jaw's outline when the chin comes down, may now miss the turn. That stays, and goes in the report. For everything else step 4's rule still holds.
   Done when nothing is off and the sweep is as clean as before, or after two rounds, with what is left written down.

## Report

- **The result** first: the file, the six-view sheet, and the model beside the illustration in the same pose.
- Outline and inside error per view, first revision → last, next to the floors, and why the run stopped.
- **Still weak**: what a character artist would point at, worst first.
- **Where the turn and the illustration disagree**, with both numbers, and which face numbers are undecided.
- **Not checked**: expressions, rigging, and how the head looks under hair.
- The commands that measure and rebuild it. Hair and outfit come next: `/3d-anime-character` has a pass for each.
