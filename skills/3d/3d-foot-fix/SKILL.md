---
name: 3d-foot-fix
description: Repair a recorded 3D dance or motion capture clip whose feet float, slide or sink. Finds when each foot really carries weight, pins the part of the sole that touches, lets the pelvis take the error both feet share, and checks by numbers on the deformed sole that pivots, slides and jumps survived.
disable-model-invocation: true
argument-hint: "<character file with the clip> [frame range] [slides or poses to keep]"
---

# 3D Foot Fix

Arguments: `$ARGUMENTS`. A rigged character with a recorded clip is required. Ask for it if it is missing. For a walk or run cycle use `3d-walk-run` if it is installed. A live stream is out of scope: the steps look at frames ahead.

Work on a copy, in the tool the project already uses. The captured action stays in the file, untouched, next to the fixed one. Everything is scripts: one command that fixes, one that measures. Render in the background (Blender with `-b`), so no window covers the user's work.

Adapted from Honeycomb Studio's comparison of a dance with and without MotionBuilder: <https://x.com/HoneycombMocap/status/2137866223983395125>. The post shows the goal, less floating and sliding, and names the tool, not the steps. In its fixed half the standing foot stays on one spot while its toes still lift and turn. The method, numbers and checks were worked out for this skill in Blender, on four made-up clips with known contacts, at 60 fps.

**Pin the point that touches, never the whole foot.** A dancer's planted foot is alive: it taps, rolls onto the ball and spins there. Freezing it removes the sliding and the dance with it.

## Steps

1. **Rig and sole.** Write down the up axis, the unit, the frame rate, the floor height, the leg length (thigh plus shin) and which bones are pelvis, thigh, shin, foot and toes.
   - The sole is the lowest visible surface of the shoe or foot **after deformation**, read from the evaluated mesh. Ankle bones float even in a perfect clip.
   - Pick two patches of sole per foot in the rest pose: **heel**, its back fifth, and **ball**, from the joint between the foot and toe bones to the toe tips. A patch's height is its lowest vertex.
   - The heel's **position** is the mean of its vertices. The ball's is the toe joint itself, seen from above, because the foot rolls and spins about it. The skin around it travels in a circle when the dancer spins, so pinning the skin swings the whole body. Without a toe bone, use the middle of the sole where the foot is widest.

   Done when both patches and both positions, marked on a render, sit where their names say on both feet.

2. **Measure command.** For every frame and foot: the lowest height of the sole and of each patch, the position of heel and ball on the floor plane, the foot's yaw and its heel-to-ball pitch, the knee angle, the pelvis. Run it on the capture first. Those numbers are the "before", and the reference for what must survive.

3. **Find the contacts.** Don't ask whether a foot touches the floor: in a floating clip it never does, and in a sunken one it always does. Ask whether part of it is still and near its own lowest height. Starting values:

   | A patch is | when |
   |---|---|
   | low | within 3% of leg length of its own lowest height from one second before to one second after |
   | still | slower than 0.16 leg lengths per second along the floor, averaged over 0.08 s |

   Then label every frame, in this order:
   1. **flat** when heel and ball are both low and still, **heel** or **ball** when only that one is. When both are but one is more than 4% of leg length higher, it is held up, as on tiptoe: take the lower one.
   2. **air** when the sole is more than 8% of leg length above the height where this foot usually stands, the 10th percentile of its lowest point over the clip. Without this, a leg held up in a pose counts as standing.
   3. **slide** when both patches stay low and neither is still for over 0.25 s, and the point midway between their positions ends more than a tenth of a leg length from where it began. This is a move, not a fault: drift under a standing foot is far slower.
   4. **air** for the rest, with one exception: **someone has to carry the body.** Where both feet read as air for 0.12 s or longer, look at the hips. In a real jump they fall freely, at more than 5 m/s² downward after smoothing over 0.1 s. Count 0.1 s before and after as part of the jump. Anywhere else the lower foot is planted: label it by its lower patch. This catches the spin on one foot, which the speed limit alone reads as air.
   5. Runs under 0.08 s join their longer neighbor, shortest first.

   Write the table: foot, first and last frame, label. Mark as unsure every slide, every contact under 0.15 s, every contact that only the carrying rule found, and every standing foot that the capture moves by more than 3% of leg length, because a slow shift on purpose looks the same as drift. Give the distance and put the largest first. Compare the table with a contact sheet of the feet, show it to the user, and carry on with your own reading unless they correct it.
   Done when every frame of both feet has one label and every jump, spin and held leg in the sheet is in the table.

4. **Tilt.** The tilt of the foot bone against its rest pose in the median flat frame is an offset of the tracker or the rig. Turn it out of the whole clip, for each foot. Then level the sole while flat or sliding. Fade that leveling over about 0.15 s: into the air where the neighbor is air, inside the flat run where it is a heel or ball contact, so those keep their pitch and roll. Leave yaw alone everywhere.
   Bake the clip once with only the offset taken out: the checks compare against it. Where leveling takes out more than 3° in the middle of a flat run, mark the row as unsure. It may be a small toe tap that step 3 read as flat.

5. **Where each foot should be.** Work out a correction to add to the captured foot, frame by frame:
   - **Height**, in every contact and slide: put the lowest sole point on the floor.
   - **Place**, in flat, ball and heel: hold one patch on one spot, the heel in heel contacts and the ball in the others. Yaw stays the dancer's, so the other end of a flat foot may move a few millimeters. When the contact rolls from one patch to the next, the new spot is where that patch is at that frame after the correction. Then shift the whole contact, from the end of one air or slide run to the start of the next, so it stays as close to the capture as it can.
   - **Slide and air**: no spot of their own. Blend the correction smoothly from the contact before to the contact after, and hold it before the first and after the last. Because only the correction is blended, the shape of the kick or slide stays the dancer's. Lift the foot, with a smooth curve, wherever the sole would dip under the floor.

6. **Pelvis first, then legs.** Average the two feet's corrections, a planted or sliding foot counting 1 and a foot in the air almost 0, smooth the result over about half a second, and move the pelvis by it. Only what is left goes to the legs. On the test clips the knees then changed by about 2° (root mean square) instead of 4 to 8° with the legs alone.
   - Where a leg still can't reach, at 99.5% of its length or the capture's own straightest if that is more, lower the pelvis, spread over 0.15 s each side. Never stretch a bone.
   - Solve thigh and shin with two-bone IK, bending in the plane the captured knee bends in. Foot and toes keep the rotation from step 4.

7. **Bake and correct again.** Key pelvis, thighs, shins, feet and toes into a new action. Skin doesn't follow bones exactly, so measure the deformed sole and repeat steps 5 and 6 on what remains, keeping the labels and spots of the first round. One or two rounds are enough. In Blender, give the captured action a fake user, or saving drops it, and assign the new action's slot, or it doesn't play.

8. **Look.** Render before and after side by side from one fixed low camera, with a grid on the floor and a shadow, legs in frame. Add a side view at floor level, where a gap of a few centimeters shows best. Stop at the unsure rows, the worst frame of each check, and the landings. A knee that pops, a foot that sticks too long and a landing that snaps show here first. If you can't watch it at full speed, say so.

## Checks

From the measure command, on the deformed sole and against step 3's table. Break each one on purpose once and see it fail. Where that means a wrong label, change the table the fix reads and judge with the original.

| Check | Must be | Break it by |
|---|---|---|
| Lowest sole point in contacts and slides | within 0.1% of leg length of the floor | measuring the capture |
| Sole below the floor, all frames | never by more than 0.1% of leg length | lowering the result by 1% |
| Held position, furthest from its spot over the whole contact, not per frame | under 0.2% of leg length | measuring the capture |
| Foot yaw everywhere, and heel-to-ball pitch in heel and ball contacts, against the capture without step 4's offset | within 2° | freezing the foot's rotation for a whole contact |
| Length of each slide, first to last frame in a straight line, midway between the two positions | within 8% of the capture | labeling it flat |
| Knee angle against the capture, every frame | within 15° | labeling a held-up leg or the jump as a contact |
| Jump in knee speed from one frame to the next, minus the capture's largest within 3 frames of it, each leg | under 200° per second | holding the correction at 0 outside contacts |
| Thigh and shin length | unchanged | moving one knee by 1% of leg length in the measured data |

**The first and third rows pass on any contact table, right or wrong**, because the fix solves for exactly those. A held leg or a jump labeled as a contact shows in the knee rows. A slide or a tap labeled flat can pass every row: its unsure mark and the renders are what show it. Look at every unsure row before you call it done.
Done when all hold, or the report names the frame that doesn't and why.

## Report

- **The result** first: the file, the new action, and the side-by-side video.
- The checks as a table, before and after, with the worst frame of each.
- The contact table, unsure rows marked, and how to change a row and run the fix again.
- **Still weak**: what an animator would point at, worst first.
- How far the pelvis moved. Hands that touch the face, a prop or a partner move with it, so name those frames.
