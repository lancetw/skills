---
name: 3d-sweater-off
description: Animate a rigged 3D character taking off a sweater, hoodie or other pullover worn over its clothes, as a cloth simulation with elastic collar, cuffs and hem and hands that grip, pull and let go. Checks by script that every opening really came off over the head or hand instead of cutting through the body. Also repairs a take-off where the cloth clips or gets stuck.
disable-model-invocation: true
argument-hint: "<rigged character file> [garment object] [engine or renderer]"
---

# 3D Sweater Off

Arguments: `$ARGUMENTS`. A rigged character is required. Ask for it if it is missing. Work on a copy. The pullover is an outer layer: the character wears a complete outfit under it, and that outfit is what the cloth slides on. Without one, stop and ask for it. No pullover in the file: model a simple one.

Render in the background, so no window covers the user's work: Blender with `-b`.

Adapted from @towa_aidev's sweater clip: <https://x.com/towa_aidev/status/2137918725504536764>. The author's: elastic rings at the sleeves and collar with a soft, stretchy body (<https://x.com/towa_aidev/status/2138053345235603802>) and a stretch rate per material (<https://x.com/towa_aidev/status/2137938736994566588>), computed offline. @slot_asuna_ai gave the method its name, DRESS, and a list of eight research topics: <https://x.com/slot_asuna_ai/status/2138084196728074616>. Neither published code or numbers. The solver, the order of the moves, the numbers and the checks were worked out for this skill on a test body made of capsules.

**The hands decide, the cloth only follows.** A sweater comes off when every opening has passed over the end of what it surrounds: collar and hem over the head, then the hem over both hands, then each cuff over its hand. Material settings change how that looks. A wrong path of the hands makes it impossible.

[`scripts/takeoff.py`](scripts/takeoff.py) simulates and checks. `uv run --script takeoff.py --help` describes the scene file. A 14 second take-off with 4,300 vertices takes about 25 seconds on an M4.

## Steps

1. **Garment.** One layer of quads, edges about 1.5 cm, no thickness, worn by the character on frame 0, with exactly four open borders: collar, hem, two cuffs. Close buttons and zips. Thickness, ribbing and knit pattern go on after the simulation.
   Give each opening its **relaxed** length, what it measures lying on a table. It is smaller than what it surrounds: the test sweater had 0.40 m at the collar, 0.16 at the cuffs, 0.80 at the hem. Relaxed length × `rim_stretch` has to exceed the girth it must pass, head with hair or closed hand. With a collar of 0.40 m and a head of 0.56, a `rim_stretch` of 1.4 came off and 1.2 got stuck.

2. **Body.** Tapered capsules that follow the bones, wrapped around the character's clothes, hair included: two side by side for the torso, one across the chest, one from neck to shoulder on each side, neck, jaw, skull, upper arm, forearm and hand on each side, hips. A hand is one capsule as thick as the hand squeezed narrow, and its outer end is the grip point.
   Limbs are chains from the trunk outwards. The head's chain starts below the hem, at the hips, because the hem leaves over the head too.
   Done when a render with the capsules over the character shows no clothes, skin or hair outside them, except fingers.

3. **Motion.** Animate the arms and head first, without cloth. This order worked:

   | Move | Hands | What comes off |
   |---|---|---|
   | Reach | out to the side, up past the ears, down behind the neck. Never straight from hip to neck: the forearm folds into the upper arm and breaks out of the sleeve | |
   | Grab the back of the collar, 8 cm each side of the middle, and lift over the crown | clear of the head by a hand's width, head bowed 25 to 40° | collar |
   | Pull forward and down in front of the chest | about 40 cm in front of the body | hem, over the head |
   | Still holding, bring both hands together low in front | wrists at the height of the hips, arms steep | hem, down both arms |
   | One hand holds the other cuff, that arm pulls back out | the arm moves along its own forearm | first cuff |
   | Swap | same | second cuff |
   | Lower the arm and let go | straight down | the sweater falls |

   Skipping the fourth move is the usual mistake: the sweater turns inside out, the hem stays around both upper arms, and it hangs there forever. Grabbing the front hem and lifting it, with or without a second grip near the collar, never freed the collar in the tests, because the arms are too short to pull that much cloth tight.
   Allow about 14 seconds. Hands grab when they are at the cloth, within 6 cm.

4. **Simulate.** Export the scene file and run `uv run --script takeoff.py scene.json out.pc2`. Read the output from the top:

   | Line | Means | Fix |
   |---|---|---|
   | `MISS … is not around … on frame 0` | the garment is not worn: an arm sticks out beside its sleeve | the garment's fit, or the capsule |
   | `tight at …` | two body parts leave no room for cloth between them. A hand that grips the other hand's cuff may touch it. Any other pair can push the cloth through the body | the motion |
   | `MISS grab …` | the hand was too far from the cloth | the motion or the time of the grab |
   | `fell behind by …` over 10 cm | the hand asks for more than the cloth can stretch, so it slid out of the grip | a shorter or slower pull |
   | `MISS … cut through …` | the limb broke out through the cloth | the `tight` line just before that time |
   | `MISS … is still around …` | the opening never passed the end | the move in step 3 that frees it, then friction |

   Fix the first line that is wrong, then run again: everything after it is a consequence.
   Done when it exits with 0.

5. **Look.** Load `out.pc2` onto the garment, in Blender with a Mesh Cache modifier on an object without transforms, followed by thickness and smoothing. Render a contact sheet of about 12 moments over the real character, not the capsules, then the video at real speed. Look at the collar passing the face, the elbows, and both hands at the cuffs.
   Skin or clothes that show through where the capsules were too thin: grow that capsule and run again.

6. **Tune the feel**, one setting at a time under `cloth` in the scene file, and run the checks again after each:

   | Setting | Default | Effect in the tests |
   |---|---|---|
   | `friction` | 0.3 | 0.1: the sleeves fall off on their own before the hands get there. 0.5 and up: the hem gets stuck on the head |
   | `relaxed`, per opening | | how small the opening springs back. A collar of 0.28 m instead of 0.40 ended at 0.34 instead of 0.43 |
   | `stretch`, `stiffness` | 1.5, 100 | 1.05 and 800, a woven shirt: still comes off, but the cloth fell 17 cm behind the hands |
   | `grip` | 60 N | 20: the cloth slides 10 cm through the hands, a lazy pull |

## Report

- **The result** first: the file, and a video or contact sheet.
- The output of the last run, with the times at which each opening came off.
- **Still weak**: what an animator would point at, worst first. Hair under the collar and fingers around the cloth are the usual ones.
- **Not covered**: real time. The solver stretches further than `stretch` says at the hardest moment, about 2.0 for 1.5 in the tests, so say so when the number matters. Furniture isn't in the simulation, only the body and the floor. Knit that stretches differently along and across is left out, because it made no visible difference to the take-off.
- The commands to simulate and render again.
