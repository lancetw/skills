---
name: 3d-sport-motion
description: Give a rigged 3D character a sport or exercise move, or repair one it has, such as a jump shot, a squat or a judo throw. Writes down from real sources what the move must look like, builds it from the contacts up, then sends it round three gates (numbers, pictures, an examiner who didn't build it) and repairs only what they find.
disable-model-invocation: true
argument-hint: "<rigged character file> <the move, or the clip to repair> [what bothers you about it] [target engine]"
---

# 3D Sport Motion

Arguments: `$ARGUMENTS`. A rigged character and a move, or a clip to repair, are required. Ask for what is missing. If they are installed, use `3d-pose` for one still pose, `3d-walk-run` for a plain walk or jog, and `3d-foot-fix` for a captured clip whose only fault is its feet.

Work on a copy, in the tool the project already uses. Existing clips stay in the file, untouched, next to the new one. The mesh, its weights and the bones stay as they are: a fault that sits there goes to the user. Everything is scripts: one command that builds, one that measures, one that renders a sheet. Render in the background (Blender with `-b`), so no window covers the user's work.

Adapted from @menrva33's Booca All Sports, 1,928 motions on one figure: <https://x.com/menrva33/status/2138226255048667557>, code and skills at <https://github.com/marcohildebrandmh-ops/booca-all-sports>, commit `ba802ff`. From there: the gates, the examiner, and the limits marked ¹. The other limits and every "break it by" were worked out for this skill in Blender at 60 fps, on a made-up figure. The 30% in **Support** rests on four clips only.

**Whoever builds a move can't see its faults.** In that project nearly every motion had one its builder had missed, and forearms wound up by more than 270° passed every number until a person looked. Numbers say where to look, pictures say what is wrong, and someone who didn't build it decides.

## Steps

1. **Rig.** Write down the up and forward axes, the unit, the frame rate, the floor height, gravity in scene units, and which bone plays which joint. **L** is the leg length, hip joint to sole. Sizes below are shares of it.
   Say now what this character can't do. Without finger bones a hand never closes around a bar, and a heel weighted to the shin creeps while the foot stands still.
   Done when a test pose proves each sign: knee bend moves the heel back, elbow bend brings the hand forward, wrist and forearm turn the way you think, left is the character's left.

2. **Target, before touching a curve.** Look the move up: a study with joint angles, a federation's rules or teaching page, slow-motion footage. Open what you cite. Write two tables to a file:
   - **Phases**: name, start and end in seconds, the key angles and heights, what leads. Each number carries its source, or the word "estimate". Where sources disagree, follow one and say which.
   - **Contacts**: each foot, hand and prop, from when to when, on what, and which body parts press together. Flight is where nothing touches.

   Show both to the user and carry on unless they correct you.
   Done when every moment of the clip lies in one phase and every number has a source or says "estimate".

3. **Measure command.** It reads the saved file, the deformed skin and the props, not the build script's own values, at 60 samples a second. It prints the worst frame and size for every row of **Gate 1** and ends with pass or fail. Contact times go into the command. A switch leaves out the Target row, for the examiner. For a repair, run it now: that is the "before".

4. **Build**, in this order. Each layer stands on the one before.
   1. **Contacts.** Pin what the contact table says is down. A foot rolls over its ball, so pin the toe joint there and not the ankle.
   2. **Center of mass**, then the pelvis from it. Weigh each part at its middle, and divide by the sum: head 7%, chest 16%, belly 16%, hips 11%, each upper arm 2.7%, forearm 1.6%, hand 0.6%, thigh 14.2%, shin 4.3%, foot 1.4%. In flight nothing but gravity acts, so the center of mass draws a parabola while the pelvis goes wherever arms and legs push it. Time in the air sets the speed upward at takeoff: *g·t/2 + (landing height − takeoff height)/t*, both heights those of the center of mass. Speed just before takeoff and just after landing must match that curve. The spin of the whole body stays constant too, so arms going one way turn the rest the other way. On the ground, slow the body down while the feet carry weight: row **Support** shows a body that glides to a stop after the weight has gone.
   3. **Legs** by two-bone IK, knees over the feet. No reach may pass 99.5% of the limb, or that of the rest pose if it is longer. From 98% of the limb on the joint turns very fast, so go there only where the target says straight, and slow down over several frames. One arm asked to reach 2% past its length turned 19° in a single frame, and it looked fine on the sheet. At a takeoff the legs are open when the feet leave, and ease into it over several frames: a knee that snapped straight or was still bent came back from the examiner in three of four test runs.
   4. **Trunk and head**, then **arms**. In throws, hits and kicks the hips reach their top speed first, then chest, upper arm or thigh, and the hand or foot last. A wrist that has to bend too far means the elbow is in the wrong place. Move the elbow.
   5. **Props.** A held prop takes its path from the hand. A second hand on it follows the prop. When it leaves, it starts with the position and velocity it had in the hand, then flies on gravity alone.

   **Repair** instead: change one thing at a time, the smallest that does it. Fade a small correction in and out over about 0.15 s, one of the whole body over 0.6 to 1 s ¹. If it did more harm than good, undo it. A repair on top of a repair ends in a knot. A finding that means rebuilding a whole phase, such as another arm path or another aim, is a new move: ask the user before you start.

5. **Gate 1: numbers.** Run the measure command, fix, run it again. Then break each row that applies once, in a copy, and see it fail.

6. **Gate 2: pictures.** Contact sheets in plain clay, floor and props in frame. The whole body at six moments from two sides, then close-ups of hands, wrists, elbows, shoulders, hips and knees at the **first**, middle and **last** frame (in a loop, the two ends of the movement), and at every frame gate 1 named. Around each takeoff and landing, five frames in a row from the side. Compare with the sources from step 2. Faults sit at the ends of a clip and on the side you didn't render.

7. **Gate 3: the examiner.** Start a fresh agent. Its whole brief is the path of `examiner.md`, next to this file, plus the clip's name, the move in the user's words, and a folder of its own with a copy of the file and the commands that measure and render. Your target tables, what you repaired and what you think of it stay out of that folder and that brief.
   If no second agent can run, say in the report that nobody independent has examined the clip. Your own second look doesn't count as this gate.

8. **Repair only what is listed**, by the examiner or by a red row. Check a surprising finding yourself first, because examiners are wrong too. Before each repair write down which bones and frames it has to move. Everything else is frozen: compare the curves before and after. Then go back to gate 1, with a new examiner. Keep the file of every round. If a round adds more than it clears, in rows over their limits or in faults you or the examiner can see, deliver the one before it.
   Done when the examiner lists no fault of the motion, or after the third round. Faults of the character are the user's call, and `3d-joint-fix`, if installed, repairs joints whose skin caves in. What is still open then goes into the report. If the move itself won't come right, offer a simpler one from the same sport.

Several moves: three to six at a time through all gates, not one gate for all of them.

## Gate 1

**A number over the limit is a question.** Look at the frame before you change it: a dancer's foot slides on purpose, somebody on a rope doesn't fall, and an elbow in a full-speed baseball pitch reaches 5° in the first row. If it is right as it is, keep it and say why.

| Check | Limit | Break it by |
|---|---|---|
| **Jumps**: each bone's rotation against its parent, compared with what its neighbors predict, *(−x₋₂ + 4x₋₁ + 4x₊₁ − x₊₂) / 6* | 3°. Leave out only the 2 frames either side of a landing, and the foot and toes at a takeoff. The pelvis's path, the same way: 1% L. In a loop, across the seam too | turning a forearm 6° for one frame |
| **Flight**: a parabola fitted to the center of mass | within 15% of gravity, and within 1% L of the curve from the side and of a straight line from above | lifting the whole body 5 cm for one frame |
| **Contacts**: a pinned joint, over the whole contact | moves under 1% L, and the skin is within 1% L of the floor. No skin deeper in the floor than that, in any frame | letting a foot drift 4 cm |
| **Support**: the spot where the floor pushes back. Over all parts and heavy props, *Σm((z̈+g)x − z·ẍ) / Σm(z̈+g)*, the same for y, z from the surface the feet are on, accelerations as second differences over ±5 frames. When the body stands still, it is the spot below the center of mass | inside the outline of what touches the floor while the center of mass is slower than 5% L a second, at most 30% L outside while it moves. Where heel skin follows the shin, use the whole sole as it lies under the foot bone. Leave out 5 frames next to flight, a landing until the sole is flat, and frames with under a third of the weight on the floor | leaning the body forward by 0.3 L and holding it there |
| **Knees**: knee and foot point the same way, seen along the leg, when bent over 20° | within 25° | swinging the knee out by 65° |
| **Ankles**: shin tipped toward the toes, away from square to the sole | 45°, short peaks to 55°. People reach 40° to 45° with the heel down² | tipping it to 65° |
| **Wrists** against the forearm | 70° up or down, 90° when the palm carries weight. 30° sideways, short peaks to 40° ¹. Share out the whole angle of a slanted bend by its direction, seen from the forearm | bending one to 88° |
| **Forearm turn**: from thumb toward the upper arm (0°), around the forearm, when the elbow is bent over 20° | 100° either way | turning the hand on by 170° |
| **Grip**: the prop as the hand sees it | moves under 1% L while held, touches the palm side of the hand, and points the way it should | letting it slide 5 cm, moving it 6 cm off the hand, and turning it end for end |
| **Release**: the prop's speed against that of its own center in the last frame the hand carried it. For a hit or kick, against the point that struck it. After that, gravity as in Flight | up to 1.2 times the hand, 1.5 times a racket or foot ¹ | making it leave 1.6 times as fast |
| **Body in body**, prop in body: how deep skin lies inside a part that isn't its neighbor, less what it does at rest. Inside means a winding number over 0.5 | 1.7% L, 3.5% L where two people grip ¹ or the contact table presses two parts together | putting a hand into the belly |
| **Target**: every sourced number in the phase table, measured. Print the estimates without a verdict | inside the source's range. If it gives none, within 5°, 0.05 s, or 5% of a length or speed | — |

² Two groups averaged 40° and 42° in a lunge test, <https://pmc.ncbi.nlm.nih.gov/articles/PMC7979904/>, which cites 45° for army recruits.

## Report

- **The result** first: the file, the clip, and a video or sheet.
- Gate 1 as a table, before and after for a repair, with the worst frame of each row and why any row over its limit is right.
- The examiner's last verdict, how many rounds it took, and the faults that sit in the character.
- The target table with its sources. Say plainly which numbers are estimates.
- **Still weak**: what a coach of that sport would point at, worst first.
- **Not checked.** The move is made for animation. It is not training or medical advice.
