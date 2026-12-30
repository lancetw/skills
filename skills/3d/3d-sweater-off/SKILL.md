---
name: 3d-sweater-off
description: Animate a rigged 3D character taking off a sweater worn over its clothes, as a cloth simulation with elastic collar, cuffs and hem and hands that grip, pull and let go. Checks by script that every opening really came off over the head or hand instead of cutting through the body.
disable-model-invocation: true
argument-hint: "<rigged character file> [garment object] [engine or renderer]"
---

# 3D Sweater Off

Arguments: `$ARGUMENTS`. A rigged character is required. Ask for it if it is missing. Work on a copy. The pullover is an outer layer: the character wears a complete outfit under it, and that outfit is what the cloth slides on. Without one, stop and ask for it. No pullover in the file: model a simple one.

Render in the background, so no window covers the user's work: Blender with `-b`.

Adapted from @towa_aidev's sweater clip: <https://x.com/towa_aidev/status/2137918725504536764>. The author's: elastic rings at the sleeves and collar with a soft, stretchy body (<https://x.com/towa_aidev/status/2138053345235603802>) and a stretch rate per material (<https://x.com/towa_aidev/status/2137938736994566588>), computed offline. @slot_asuna_ai gave the method its name, DRESS, and a list of eight research topics: <https://x.com/slot_asuna_ai/status/2138084196728074616>. Neither published code or numbers. The solver, the order of the moves, the numbers and the checks were worked out for this skill on a test body made of capsules and on an adult MakeHuman figure in a T-shirt and trousers.

**The hands decide, the cloth only follows.** A sweater comes off when every opening has passed over the end of what it surrounds: collar and hem over the head, then each sleeve over its hand and the hem with it. Material settings change how that looks. A wrong path of the hands or a head that comes up too early makes it impossible.

[`scripts/takeoff.py`](scripts/takeoff.py) simulates and checks. `uv run --script takeoff.py --help` describes the scene file and lists the cloth settings. A 14 second take-off with 4,300 vertices takes about 25 seconds on an M4.

## Steps

1. **Garment.** One layer of quads, edges about 1.5 cm, no thickness, worn by the character on frame 0, with exactly four open borders: collar, hem, two cuffs. Close buttons and zips. Thickness, ribbing and knit pattern go on after the simulation.
   To model one: build a surface about 1 cm outside the capsules of step 2 in a T pose, on a regular grid, cut it along whole rows of the grid so the borders are clean, then bend it to frame 0. Start with the arms about 45° out, so the armpits have room. Let the hem reach well below the waistband.
   Give each opening its **relaxed** length, what it measures lying on a table. It is smaller than what it surrounds: the test sweaters had 0.40 m at the collar, 0.16 at the cuffs and 0.80 or 0.95 at the hem. Compare each with the girth it has to pass, head with hair or closed hand: the simulation won't refuse a collar that is too small, because a hard pull stretches it past its limit.

2. **Body.** Tapered capsules that follow the bones, wrapped around the character's clothes, hair included: two side by side for the torso, one across the chest, one from neck to shoulder on each side, neck, jaw, skull, upper arm, forearm and hand on each side, hips. A hand is one capsule as thick as the hand squeezed narrow, and its outer end is the grip point. Add thighs, shins and feet when the sweater falls in front of the legs.
   Limbs are chains from the trunk outwards. The head's chain is hips, neck, skull, and its first capsule starts below the hem, because the hem leaves over the head too. An arm's is neck to shoulder, upper arm, forearm, hand.
   Done when a render with the capsules over the character shows no clothes, skin or hair outside them, except fingers.

3. **Motion.** Animate the arms, trunk and head first, without cloth. Place the grip points, then solve the arms with IK. This order worked:

   | Move | Hands | Trunk and head |
   |---|---|---|
   | Reach | out to the side, up past the ears, down behind the neck. Never straight from hip to neck: the forearm folds into the upper arm and breaks out of the sleeve | upright |
   | Grab the back of the collar, 6 to 8 cm each side of the middle, and lift over the crown. The collar comes off the head | clear of the head by a hand's width | start to bow |
   | Reach as far forward as the arms go, then down on a wide arc. The hem comes off the head | 40 to 55 cm in front of the shoulders, ending at hip height | trunk leaning about 30°, head bowed 40 to 50° more. **Stay down until the hem is over the head**, then straighten |
   | Still holding, bring both hands together low in front. The hem lies across both upper arms | arms steep | upright |
   | One hand holds the other cuff, that arm pulls back out. Cuff and hem leave that arm | the arm moves along its own forearm, about 35 cm | |
   | Swap | same | |
   | Lower the arm and let go | straight down | |

   On the human figure, straightening up during the forward pull left the hem behind the neck in four runs and cut it through the head in a fifth. Without the low move, the capsule body kept the hem on its upper arms until they dropped at the very end, or forever at friction 0.3.
   Grabbing the front hem and lifting it, tried along three paths, never freed the collar: the arms are too short to pull that much cloth tight.
   Allow 14 to 16 seconds. A hand grabs only what is within 6 cm of its surface.

4. **Simulate.** Export the scene file. `uv run --script takeoff.py scene.json` checks the fit and the room between body parts in seconds. Clear those first, then add `out.pc2` to simulate. Read the output from the top:

   | Line | Means | Fix |
   |---|---|---|
   | `MISS … is not around … on frame 0` | the garment is not worn: an arm sticks out beside its sleeve | the garment's fit, or the capsule |
   | `tight at …` | two body parts leave no room for cloth between them. A hand that grips the other hand's cuff may touch it. Any other pair can push the cloth through the body | the motion |
   | `MISS grab …` | the hand was too far from the cloth | the motion or the time of the grab |
   | `fell behind by …` over 10 cm | the hand asks for more than the cloth can stretch, so it slid out of the grip | a shorter or slower pull |
   | `MISS … cut through …` | the limb broke out through the cloth | the `tight` line just before that time. None there: the cloth was pulled too hard, see the next row |
   | `MISS … is still around` the head | the opening never passed the crown | stay bowed longer and reach further forward, then friction |
   | `MISS … is still around` an arm | the opening never passed the hand | hands lower and closer together before the cuffs, then friction |
   | `cloth inside the body` | up to 16 mm for a few frames in the runs that came off | more than that: the `tight` line near that time |

   Fix the first line that is wrong, then run again: everything after it is a consequence.
   Done when it exits with 0 and each opening comes off during the move that should free it.

5. **Look.** Load `out.pc2` onto the garment, in Blender with a Mesh Cache modifier on an object without transforms in a scene that starts at frame 0, followed by thickness and smoothing. Render a contact sheet of about 12 moments over the real character, not the capsules, then the video at real speed. Look at the collar passing the face, the elbows, and both hands at the cuffs.
   Skin or clothes that show through where the capsules were too thin: grow that capsule and run again.

6. **Tune the feel**, one setting at a time under `cloth` in the scene file, and run the checks again after each:

   | Setting | Default | Effect in the tests |
   |---|---|---|
   | `friction` | 0.2 | 0.1: the sleeves fall off on their own before the hands get there. 0.3: the hem stayed on both arms of the human figure. 0.5 and up: it gets stuck on the head |
   | `relaxed`, per opening | | how small the opening springs back. A collar of 0.28 m instead of 0.40 ended at 0.31 instead of 0.45 |
   | `rim_stretch` | 1.8 | 1.4 still came off. 1.2 failed on both bodies: an arm cut through its cuff, or the hem stayed on an arm |
   | `stretch`, `stiffness` | 1.5, 100 | 1.05 and 800, a woven shirt: the cloth fell 14 cm behind the hands, and the sleeves slid off before the hands reached the cuffs. Time the motion for it again |
   | `grip` | 60 N | 20: the cloth slides 11 cm through the hands, a lazy pull |

## Report

- **The result** first: the file, and a video or contact sheet.
- The output of the last run, with the times at which each opening came off.
- **Still weak**: what an animator would point at, worst first. The usual ones: the hem snaps off the head within a few frames, the fingers lie beside the cloth instead of around it, and hair under the collar, which was never tested.
- **Not covered**: real time. The solver stretches further than `stretch` says at the hardest moment, about 2.0 for 1.5 in the tests, so say so when the number matters. Furniture isn't in the simulation, only the body and the floor. Knit that stretches differently along and across is left out: in an early version, switching it off hardly moved the moments at which the openings came off.
- The commands to simulate and render again.
