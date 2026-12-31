---
name: 3d-pose
description: Put a rigged 3D character into a believable still pose, asked for in words or shown in a picture. Finds and adjusts the pose on Karada Pose, a free doll whose joints stop where a body's do, turns the character's own bones the same way in Blender, and checks limbs, feet and clothes by numbers and side by side. Without a character it gives the doll's picture, stick figure or pose file.
disable-model-invocation: true
argument-hint: "[rigged character file] <pose in words | picture> [view] [stick figure | pose file]"
---

# 3D Pose

Arguments: `$ARGUMENTS`. A pose is required, in words or as a picture. Ask for it if it is missing. With a character (.blend, .glb, .vrm or .fbx, with bones) the result is that character in the pose. Without one it is the doll's picture, and the stick figure or pose file if asked.

One still pose at a time. No movement between poses, no face, and no rackets or chairs in the hands.

The doll, its poses and the limits of its joints are the work of @hanageruge, public domain (CC0): <https://x.com/hanageruge/status/2138119547752452318>, <https://github.com/hanageruge/karada-pose>. The skeleton is by Paul Kotelevets of Blender Studio, the body from MakeHuman, both CC0. The author says the limits come from published studies, many read only in the abstract, that no clinician has checked them, and that the doll is for drawing and not for medical use. The two scripts here, the search by landmarks, the transfer to another character and the checks were made for this skill.

**The doll holds the pose, the character copies it.** The doll knows how far a shoulder turns and what moves along with it. Your character's bones don't. So put the pose right on the doll and apply it again. Only the last centimeters, where a hand has to touch this character's own face or hip, are set on the character.

## Steps

1. **Open the doll.** Load `https://hanageruge.github.io/karada-pose/?lang=en` in a browser you can run JavaScript in, and wait until `globalThis.karadaPose?.figure` exists. Evaluate all of [scripts/doll.js](scripts/doll.js) there. It sets `globalThis.doll` and returns the number of poses. Do that again after every reload. If evaluating stops after a set time, start the call without waiting, keep its result on `globalThis` and read it later: the first `like` takes some seconds.
   Pictures come back as PNG data URLs. Save them as files and look at them.
   `view` is where the camera stands: 0 in front, 90 on the figure's own left, 180 behind. `tilt` is how many degrees it is above.

2. **Find the nearest pose.** Left and right are always the figure's own.
   - **From words:** `doll.find('sprint')` finds poses that hold every word, in English or Japanese. Try several words for the same thing. Then `await doll.sheet(ids)` puts up to 20 of them in one picture. Choose by eye, not by name.
   - **From a picture:** read the pixel positions of the nose and of the shoulders, elbows, wrists, hips, knees and ankles that you can see, at least 6: `const ref = { nose: [x, y], shoulderL: [x, y], … }`. Tell left from right by the body, not by the side of the picture. Estimate joints under clothes and leave out those that something else hides. `const found = await doll.like(ref)` ranks every pose, both ways round, with the camera that fits. `await doll.sheet(found.slice(0, 5))` shows the best five from that camera. The first is not always right: with positions 25 pixels off on a picture 1024 high, the true pose came first in 4 of 8 tries and in the first five every time. An error above about 12 cm usually means left and right are swapped.

   `doll.take(id, { mirror })` puts the doll in it.

3. **Adjust the doll.** `doll.state()` gives every part with its angles, where the joints are in centimeters to the figure's left, up and forward, what touches the floor and whether the doll would stand.
   - `doll.set('kneeL', 'bend', 70)` turns one joint. The answer says what it reached and what stopped it. If it stops short, a body doesn't do that: bring the parts nearer the trunk along, or tell the user. Don't switch the limits off unless the user wants the impossible.
   - `doll.move('handR', [x, y, z])` moves a part by meters to the figure's left, up and forward. A long move can stop short: repeat it.
   - `doll.hand('R', 'fist')`: flat, spread, point, peace, thumb, pinkie, fingerHeart, ok, flick, claw, gun, clasp, heart, fist. `clasp` and `heart` need both hands and change the other one too.
   - With a picture, `doll.compare(ref)` finds the camera and says how far each landmark still has to go. Depth can't be read from one picture: where two poses fit, choose the one that stands.

   Look at `await doll.turn()`, five sides in one picture, after each round. "Falls" is right for a sprint or a throw and wrong for someone standing still. Done when the doll reads as the asked pose from every side. Without a character, go to step 6.

4. **Map the bones.** The script only reads the character's file.

   ```
   blender -b --python-exit-code 1 --python scripts/apply_pose.py -- CHARACTER --list
   ```

   It prints each bone, its parent, its place at rest and its constraints. Write `map.json` from that:

   ```
   {"armature": "…", "pelvis": "…", "spine": ["lowest", "…", "chest"], "neck": ["…"], "head": "…",
    "L": {"clavicle": "…", "upperArm": "…", "foreArm": "…", "hand": "…", "thigh": "…", "shin": "…", "foot": "…", "toes": "…",
          "fingers": [["thumb, 3 bones from the palm out"], ["index"], ["middle"], ["ring"], ["little"]]},
    "R": {…}}
   ```

   L is the character's own left. Go by place and parent, not by name. `neck`, `clavicle`, `toes` and `fingers` can be left out. Map the bones that carry the skin, not the controls. Of several in the same place, take the one whose children go on down the limb: the script finds the sleeve and twist bones beside it and turns them along (`helpersMoved`). The script switches off IK and copy constraints on the bones you map, because they would win over the pose, and lists them as `constraintsOff`.
5. **Apply.** Save the result of `doll.bones()` as `bones.json`, then:

   ```
   blender -b --python-exit-code 1 --python scripts/apply_pose.py -- CHARACTER --pose bones.json --map map.json --out posed.blend --views 0,90,180,270
   ```

   The character may rest in a T or an A pose and face any way. Its proportions stay its own. The pose is keyed on the first frame of a new action, and the character's file is only read. Feet and hands that rest on the doll's floor are set on the character's floor by bending knee or elbow. The `RESULT` line feeds the checks. `--tilt` sets the height of the camera, so the view and tilt of `like` or `compare` show the character as in the user's picture. Add 360 to a negative view.

   Put its pictures beside `await doll.turn([0, 90, 180, 270])`. The two are not at the same scale, so compare angles, not sizes. A different build moves the places where parts meet: a hand on the chin can end up over the mouth, a hand on the hip inside it, sleeves inside the chest. The numbers can't see this. On the test character every check passed while the hand covered the eyes. So look close wherever a hand is near the body:

   ```
   … --views 0,90 --close head --shift handR=0,-7,-4
   ```

   `--close` adds pictures 40 cm wide around a part of the map, 20 pixels to the centimeter. Read the gap to the left or right and up or down at view 0, and forward or back at view 90. `--shift` moves a hand or foot by that many centimeters to the character's left, up and forward, and turns the two bones above it. Give it once per hand. `shiftMissedCm` above 0 means the limb is too short. A shift over about 10 cm, or another hand shape, belongs on the doll. Done when the checks hold and the character does what was asked.

6. **Deliver.**
   - Character: `posed.blend` and one picture from the side that shows the pose best. For another format, export from `posed.blend` and look at the export once.
   - Doll: `await doll.picture({ view, tilt })` with no background, `white: true` for white.
   - Stick figure for image generators: `await doll.stick({ view, tilt })`, 18 points on black.
   - Pose file: `doll.json()`. The Karada Pose page opens it, and so does `doll.open(text)`.

## Checks

From the `RESULT` line. Where the last column names a way, break the check once and see it fail.

| Check | Must be | On two test characters | Break it by |
|---|---|---|---|
| `offDegrees`: limbs and fingers against the doll | nothing above 5°, apart from a limb that was shifted or had to reach the floor. `palm` up to 10°, which comes from the shape of the hand | 0° in the air. Up to 7° in a leg and 37° in an arm that had to reach the floor, 32° in an arm shifted by 8 cm. `palm` 7 and 9° | swapping `thighL` and `shinL` under `turn` in `bones.json` |
| `aboveFloorCm`: feet and hands that rest on the floor | within 0.5 cm of 0 | 0. Hands stayed 2 to 4 cm up in two lying or crawling poses, because the arm was too short or the forearm touched first | `--shift footR=0,5,0` on a standing pose |
| `aboveFloorCm`: seat, back, knees, thighs | a few cm at most, more only for thin limbs or thick clothes | up to 7 | |
| `lowest` | not more than 1 cm under the floor | 0 | `--shift` that pushes the foot of a bent leg 5 cm down |
| `leftBehind`: skin or cloth that stays where the limb was | empty, or only loose hair and skirts | empty, or long hair | `self.helpers = {}` in a copy of the script, on a character whose sleeves have bones of their own |
| Left and right | the script stops if the toes point backward. Without `toes` in the map it can't tell, so look | | swapping L and R in the map |
| Side by side, four views | the same pose, no part inside another that the doll keeps apart | | |

If `leftBehind` names a sleeve, find the bone that carries it and say so in the report.

Done when all hold, or the report says which one doesn't and why.

## Report

- **The result** first: the file, and the character beside the doll, and beside the user's picture if there is one.
- The pose it started from, with its id, and what was changed on it.
- The checks as a table.
- Where the character had to differ from the doll because of its build.
- **Still weak**: what an animator would point at, worst first, such as shoulders that crease or cloth that needs a simulation.
