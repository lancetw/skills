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
- Read angles from joint positions projected on the character's own side plane, never off a render. Hip angle is measured against the pelvis, not the floor.

## Steps

1. **Rig.** Write down the up, forward and left axes, the unit, the frame rate and which bone plays which joint. Hide the clothes and check the joints from the front and the side.
   - The hip center is the ball of the thigh bone, inside the body. The bump on the outer hip (greater trochanter) is a landmark further out. Using it as the center sets the legs too wide.
   - The pelvis control sits midway between the two hip centers.
   - The sole is the lowest surface of the shoe mesh after deformation, not a bone.

   Done when a test pose proves each sign: chest lean moves the head forward, knee bend moves the heel back, left is the character's left. Thigh and shin lengths are written down.

2. **Measure command.** For every frame, print: both knees, shins, feet and ankles; pelvis height, side shift, tilt and turn; chest lean; lowest sole point and which part of the sole it is; thigh and shin length; slide of the planted sole. For a cycle that walks in place, subtract the steady backward speed of the floor from the slide.
   Repairing an existing action: run this first, and change only what it shows wrong.

3. **Feet.** For each frame on the floor, set the foot's angle, then put the ankle at the height where the lowest sole point touches. The support moves from heel, to whole foot with the shin passing over it, to forefoot with the heel rising and the toes bending. Move the ankle forward by as much as the sole rolls, so nothing slides.
   Floor speed is not a free choice: it is the distance the planted foot travels under the body divided by the time it is down. Set it by feel and the pelvis bounces far too much, or the leg can't reach.

4. **Pelvis height, then knees.** With thigh *a*, shin *b*, knee bend *θ* and hip to ankle offsets *Δforward*, *Δside*:

   ```
   d²     = a² + b² + 2ab·cos θ
   height = √(d² − Δforward² − Δside²)
   ```

   That is the hip above the ankle. Take off the tilt of the pelvis to get its center. Then solve the knee with two-bone IK, bending in the plane the foot points along.
   - In a walk, the front leg sets the height from the moment it lands. Ease toward its height just before contact, and let the rear knee bend as much as it has to. Handing over later, while both feet are down, leaves the front leg too short to reach the floor.
   - In flight no foot sets the height: give the pelvis its own curve and turn floor contact off, or the flight disappears.
   - *d* close to *a + b* makes the knee snap. Lower the pelvis or shorten the step.

5. **Pelvis and trunk.** Side shift, tilt and turn are separate curves whose peaks don't fall on the same frame. The pelvis moves over the standing leg while the other side drops a little, and turns forward with the leading leg. Solve the legs again after any change here.
   The chest turns the other way. Spread the difference over the spine bones there are, so no single joint takes the twist. The head stays steadier than the chest.

6. **Arms.** Each arm swings with the opposite leg. Elbow bend is its own curve, much larger in the jog. Check from the front that the hands clear the body, and at 45° that they don't cross its middle.

7. **Other leg.** The right side is the left side's curves half a cycle later. Mirroring a pose in the same frame is wrong.

8. **Change of pace.** Match by phase, never by frame number, and stretch the cycle time smoothly. The upper body may start a little earlier than the legs.
   - With the build scripts at hand, blend the inputs of steps 3 to 5 over about two cycles and solve every frame again.
   - With only finished actions, blend the legs and pelvis while the same foot is planted in both. Blended rotations push the sole through the floor, so measure it again and lift the whole pelvis by that depth. This short blend can make the floor speed spike.

9. **Look.** Render the skeleton, then the full character, from front, side and 45° behind. Stop on contact, deepest knee bend and push-off. Watch the loop three times through. A bad shape with correct bones is a weight problem: fix the skin weights and leave the motion alone.

## Checks

All of them hold on every frame, from the measure command:

- Thigh and shin keep their length.
- A planted sole is within 0.1% of leg length of the floor, never below it, and the point in contact does not slide. Contact moving from heel to toe is not sliding.
- Walk: one foot is always down, and both are at each contact. Jog: both are off the floor twice per cycle, unless the user wants a shuffle.
- The knee bends twice per cycle: a small bend just after contact, a large one in the air. It is already bending well before the toes leave the floor.
- In the jog the knee's deepest bend comes before the thigh's furthest forward point.
- The pelvis goes down after contact in the jog. In the walk it is lowest around the double support and highest over the standing leg.
- During a change of pace, the floor speed under the planted foot goes from one gait's to the other's without shooting past it, and two planted feet agree on it to within 1% of leg length. If they don't, spread the blend over more cycles.
- The right knee matches the left knee half a cycle later.
- The loop ends one frame before phase 1, and position and speed carry over the seam.

## Worked example

One stylized character, leg length 763 mm, 30 fps. A starting point to scale and exaggerate, not normal human values.

| | Walk (32 frames) | Jog (20 frames) |
|---|---|---|
| Knee by phase | 0: 5°, .13: 17°, .38: 4°, .5: 14°, .59: 44°, .72: 63° | 0: 19°, .15: 45°, .35: 26°, .65: 99°, .85: 32° |
| Hip by phase (+ forward) | 0: 23°, .47: −15°, .81: 26° | .35: −12°, .75: 41° |
| Last floor contact | .59 | .35 |
| Ankle ahead of pelvis at contact | 270 mm | 200 mm |
| Pelvis up and down, total | 33 mm | 49 mm |
| Pelvis to each side | 24 mm | 12 mm |
| Pelvis tilt, turn | 3.4°, 4.8° | 3.1°, 6.3° |
| Chest lean | 2–4° | 6–9° |
| Elbow | 11–30° | 64–97° |

## Report

- **The result** first: the file, the actions and their frame ranges, and a video or contact sheet.
- The checks as a table, before and after when repairing, with the worst frame of each.
- **Still weak**: what an animator would point at, worst first.
- **Not covered**: kneecap, muscle bulge and cloth, unless asked for. Forces and muscle activity can't be read from this, so it is no use for medical gait analysis.
- Style choices the user may want to change, and the commands to rebuild and measure.
