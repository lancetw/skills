---
name: 3d-walk-run
description: Give a rigged 3D character a walk, a jog and the change between them, built the way a physical therapist reads gait. Sets hip centers and leg lengths first, plants the feet, then solves the pelvis and knees from them, and checks every frame by joint coordinates instead of by eye. Also repairs an existing cycle.
disable-model-invocation: true
argument-hint: "<rigged character file> [walk | jog | both] [existing action to repair]"
---

# 3D Walk and Run

Arguments: `$ARGUMENTS`. A rigged character is required. Ask for it if it is missing. Default: a walk, a jog, and a change from one to the other and back.

Adapted from @nabe_ai_dev_pt, a physical therapist: <https://x.com/nabe_ai_dev_pt/status/2134499594671366246>. Their sample skeleton (MIT, Python standard library, writes BVH): <https://github.com/na-bey/gait-motion>, commit `2f1475b` or later. The version before it leans the chest backward.

**The planted foot decides, the rest of the leg follows.** Set the foot on the floor, get the pelvis height from the knee bend you want, then solve the knee. Rotating hips and knees by feel gives sliding feet and a floating pelvis.

Work on a copy. The original file and its actions stay as they are. Everything is scripts, with one command that rebuilds and one that measures.

## Conventions

- **Phase**, not frame numbers: 0 is left foot contact, 0.5 right foot contact, 1 the next left contact. Two steps make one cycle.
- **Knee** 0° is straight, bending is positive. **Shin** 0° is vertical, positive when the knee is ahead of the ankle. **Foot** 0° is its rest direction, positive toes down. **Ankle** = shin − foot, positive toes up.
- **Chest lean** is how far the chest has turned from its own direction when the character stands upright, positive forward. Spine bones often slope even then, so don't read it off a bone.
- Read angles from joint positions projected on the character's own side plane, never off a render. Hip angle is measured against the pelvis, not the floor.

## Steps

1. **Rig.** Write down the up, forward and left axes, the unit, the frame rate and which bone plays which joint. Hide the clothes and check the joints from the front and the side.
   - The hip center is the ball of the thigh bone, inside the body. The bump on the outer hip (greater trochanter) is a landmark further out. Using it as the center sets the legs too wide.
   - The pelvis moves and turns about the midpoint between the two hip centers. The root bone is often somewhere else: work out its position from that midpoint.
   - The sole is the lowest visible surface of the shoe or foot mesh after deformation, not a bone. Pick its points by where they sit in the rest pose, without hidden helper geometry. Raw skin weights may not add up to 1, so a weight threshold can lose the whole heel: the set must be as long as the foot. Read the evaluated mesh, because stored vertices ignore shape keys.
   - The rest pose is not neutral. Arms may be spread or bent and fingers splayed. Measure every angle from the conventions above, never from rest.
   - Test the skin under the foot before any tuning: heel up 50° with the toes flat, left and right, compared in mm. If the toes lift or sink, the heel lags, or the two sides differ, the toe bone or the shin holds the wrong share of it. Fix the weights in the copy and say so in the report, or count the shin in when you compute the sole.

   Done when a test pose proves each sign: chest lean moves the head forward, knee bend moves the heel back, elbow bend brings the hand forward, finger curl brings the tips to the palm, left is the character's left. Thigh and shin lengths are written down.

2. **Measure command.** It reads the saved file, not the build script's own numbers. For every frame, print: both knees, shins, feet and ankles; pelvis height, side shift, tilt and turn; chest lean; both wrists ahead of or behind the hip; lowest sole point and which part of the sole it is; thigh and shin length; slide of the planted sole. For a cycle that walks in place, subtract the steady backward speed of the floor from the slide.
   It ends with pass or fail for every check below, so tuning one thing can't quietly break another. It fails when a knee moves through less than 20°: the action isn't driving the rig, and a still pose would pass most checks.
   To repair an existing action, run this first, then follow **Repair** instead of steps 3 to 9.

3. **Feet on the floor.** Set the foot's angle for each frame, from the table below to start with, then put the ankle at the height where the lowest sole point touches. The support moves from heel, to whole foot with the shin passing over it, to forefoot with the heel rising and the toes bending. Move the ankle forward by as much as the sole rolls, so nothing slides.
   Floor speed is not a free choice: it is the distance the planted foot travels under the body divided by the time it is down. Set it by feel and the pelvis bounces far too much, or the leg can't reach. Expect about 1.5 leg lengths per second in the walk and 3.5 in the jog.

4. **Pelvis height, then knees.** With thigh *a*, shin *b*, knee bend *θ* and hip to ankle offsets *Δforward*, *Δside*:

   ```
   d²     = a² + b² + 2ab·cos θ
   height = √(d² − Δforward² − Δside²)
   ```

   That is the hip above the ankle. Take off the tilt of the pelvis to get its center. Then solve the knee with two-bone IK, bending in the plane the foot points along.
   - In a walk, the front leg sets the height from the moment it lands. Ease toward its height just before contact, and let the rear knee bend as much as it has to. Handing over later, while both feet are down, leaves the front leg too short to reach the floor.
   - In flight no foot sets the height, and the pelvis falls freely: it rises *g·t²/8* above the line from takeoff to landing, with *t* the time in the air. Turn floor contact off, or the flight disappears.
   - Work the height out on every frame from a smooth knee curve. Height set at a few phases puts kinks in the knee.
   - *d* close to *a + b* makes the knee snap. Lower the pelvis or shorten the step.

5. **Leg in the air.** Drive it from the hip with two curves: knee bend, and the direction of the line from hip to ankle. Give each about four points per swing, and start and end them with the value and the speed the planted foot has there. Then raise the ankle wherever the sole would still touch. A toe that scrapes reads as a planted foot and spoils every other number.

6. **Pelvis and trunk.** Side shift, tilt and turn are separate curves whose peaks don't fall on the same frame. The pelvis moves over the standing leg while the other side drops a little, and turns forward with the leading leg. Solve the legs again after any change here.
   The chest turns the other way. Spread the difference over the spine bones there are, so no single joint takes the twist. The head stays steadier than the chest.

7. **Arms.** Each arm swings with the opposite leg. The upper arm swings about a line a little behind straight down, so the hand passes behind the hip on every back swing, in the jog too. Elbow bend is its own curve, much larger in the jog. Curl the fingers a little. Check from the front that the hands clear the body, and at 45° that they don't cross its middle.

8. **Other leg.** The right side is the left side's curves half a cycle later. Mirroring a pose in the same frame is wrong. Shift the angles and positions, not the bone channels: left and right bones can have different axes.

9. **Change of pace.** Match by phase, never by frame number, and stretch the cycle time smoothly. The upper body may start a little earlier than the legs.
   - Start and end the clip at phase 0 of the walk, so it joins the walk loop.
   - The two gaits leave the floor at different phases. Stretch each one so contact meets contact and toe-off meets toe-off, or one gait's standing foot blends with the other's swinging foot.
   - With the build scripts at hand, blend the inputs of steps 3 to 6 over about two cycles and solve every frame again. Blend how far the foot travels and how long it is down, then divide: blending the two speeds asks the leg to reach too far. Where a planted leg still can't reach, lower the pelvis over several frames.
   - With only finished actions, blend the legs and pelvis while the same foot is planted in both. Blended rotations push the sole through the floor, so measure it again and lift the whole pelvis by that depth. This short blend can make the floor speed spike.

10. **Look.** Render the skeleton, then the full character, from front, side and 45° behind. Stop on contact, deepest knee bend and push-off. Watch the loop three times through. A bad shape with correct bones is a weight problem: fix the skin weights and leave the motion alone.

## Repair

Change only what the measurements show wrong, and leave every other curve as it was. The worked example is not a target: a sound walk can differ from it.

1. Measure each foot's lowest height on its own first. A body that floats or sinks as a whole hides the other faults.
2. Compare left and right joint by joint, half a cycle apart: hip, knee, foot, toes, arm. Use each joint's angle to its parent, or one late knee makes the foot and toes look wrong too. When one joint differs, look for the time shift that makes it match. The sound side is the one whose planted foot stays level and moves at a steady speed.
3. Go through trunk, head and arms on their own. A fault that is the same on both sides never shows in that comparison.
4. Fix one fault, measure again, then take the next.
5. Finish with step 10 and all the checks.

## Checks

All of them hold on every frame, from the measure command:

- Thigh and shin keep their length.
- Each foot is planted in some frames. If it never lands, the slide check has nothing to measure and must fail.
- A planted sole is within 0.1% of leg length of the floor and never below it. The point in contact slides less than that per frame: take the lowest point of one frame and follow it to the next. Contact moving from heel to toe is not sliding.
- A foot in the air stays clear of the floor until it lands.
- Walk: one foot is always down, and both are at each contact. Jog: both are off the floor twice per cycle, unless the user wants a shuffle.
- The knee bends twice per cycle: a small bend just after contact, a large one in the air, and it straightens again between them. Ripples under 2° don't count as bends.
- In the walk the knee is already bending well before the toes leave the floor. In the jog it is near its straightest there.
- In the jog the knee's deepest bend comes before the thigh's furthest forward point.
- Each wrist goes both behind and ahead of the hip on its own side, and no part of the hand passes through the body.
- The pelvis goes down after contact in the jog. In the walk it is lowest around the double support and highest over the standing leg.
- During a change of pace, the floor speed under the planted foot goes from one gait's to the other's without shooting past it, and two planted feet agree on it to within 1% of leg length per frame. If they don't, spread the blend over more cycles.
- During a change of pace, no knee, ankle or elbow bends further than it does in the walk or the jog.
- The chest never leans backward, and the head stays close to level.
- Hips, knees and feet on the right match the left half a cycle later.
- One loop lasts exactly one cycle, no pose plays twice in a row, and position and speed carry over the seam. Scene playback ends one frame before phase 1. A clip that repeats by its own length, such as a Blender NLA strip, needs the closing key that repeats the first frame inside its range. Without it every loop drops a frame. Test two loops the way the clip will be used.

One number to report, not to pass: the largest jump in pelvis height and in each knee during a change of pace, next to the largest in the walk and the jog. The jump is the change in speed from one frame to the next. Look at the worst frame and list it under **Still weak**. Slowing down is where it usually shows.

## Worked example

One stylized character, leg length 763 mm, 30 fps. A starting point to scale and exaggerate, not normal human values.

| | Walk (32 frames) | Jog (20 frames) |
|---|---|---|
| Knee by phase | 0: 5°, .13: 17°, .38: 4°, .5: 14°, .59: 44°, .72: 63° | 0: 19°, .15: 45°, .35: 26°, .65: 99°, .85: 32° |
| Hip by phase (+ forward) | 0: 23°, .47: −15°, .81: 26° | .35: −12°, .75: 41° |
| Foot by phase (+ toes down) | 0: −17°, .10 to .33: 0°, .47: 7°, .59: 54°, .69: 49°, .78: 24°, .88: −10° | 0: −6°, .08: 0°, .15: 2°, .24: 14°, .35: 49°, .5: 85°, .75: 32°, .86: −5° |
| Toes bend back | 85% of the foot angle past 4° | same |
| Last floor contact | .59 | .35 |
| Ankle ahead of pelvis at contact | 270 mm | 200 mm |
| Pelvis up and down, total | 33 mm | 49 mm |
| Pelvis to each side | 24 mm | 12 mm |
| Pelvis tilt, turn, each way | 3.4°, 4.8° | 3.1°, 6.3° |
| Chest lean | 2–4° | 6–9° |
| Upper arm behind straight down | 5° ± 16° | 13° ± 31° |
| Elbow | 11–30° | 64–97° |
| Wrist from its own hip | 160 mm behind to 220 mm ahead | 120 mm behind to 330 mm ahead |

## Report

- **The result** first: the file, the actions and their frame ranges, and a video or contact sheet.
- The checks as a table, before and after when repairing, with the worst frame of each.
- **Still weak**: what an animator would point at, worst first.
- **Not covered**: kneecap, muscle bulge and cloth, unless asked for. Forces and muscle activity can't be read from this, so it is no use for medical gait analysis.
- Style choices the user may want to change, and the commands to rebuild and measure.
