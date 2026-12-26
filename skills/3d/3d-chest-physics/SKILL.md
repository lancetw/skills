---
name: 3d-chest-physics
description: Give a rigged adult 3D character believable chest movement that follows from the body's motion and from what the character wears. Tunes one damped spring per side to travel and frequency figures from a published finite element study, bakes it or matches an engine's own spring bones to it, moves the garment's straps and hem along, and checks the deformed mesh by numbers.
disable-model-invocation: true
argument-hint: "<rigged character file> [none | bikini | bra | sports] [bake | realtime engine]"
---

# 3D Chest Physics

Arguments: `$ARGUMENTS`. A rigged character with a body animation is required. Ask for it if it is missing. Work on a copy.

**Adult characters only.** If the character is, or looks, under 18, stop and say so. Keep the character dressed and the movement true to life. This is for ordinary motion in games, film and avatars.

Adapted from the finite element series by @ru__ru__ru__ru, parts 1 to 8 and two extras: <https://x.com/ru__ru__ru__ru/status/2136423224183607426> (part 6, the strap that slips) and <https://x.com/ru__ru__ru__ru/status/2136700125196230899> (part 8, which corrects the numbers of parts 3 to 6). The series stops before the avatar. The travel figures and findings are the author's. The spring, its damping and the steps below were worked out from them for this skill.

**The garment decides, then the body drives.** Support raises the frequency and cuts the travel. Most characters look wrong because they move as if they wore nothing under their clothes, or like a silicone doll that hardly moves at all.

## Targets

Tip travel up and down, peak to peak, relative to the ribcage. One adult body, about 740 mL per side, whose torso moves 78 mm up and down at 2.7 steps a second in the run. A smaller chest travels less: `judge` prints the run figure for your volume. The spring is fitted to the run. The walk column is only the source's figures, and the spring gives roughly 10 to 17 mm there.

| Preset | Run, 10 km/h | Walk, 5 km/h | Hem moves with it |
|---|---|---|---|
| `none` | 85 mm | 21 mm | |
| `bikini` | 67 mm | 10 mm | about half |
| `bra` | 51 mm | 10 mm | a tenth |
| `sports` | 40 mm | 5 mm | a third |

- Use `bra` for everyday clothes. A swimsuit or top that presses hard moves less than `sports`, down to about 10 mm: how hard it presses matters more than its cut.
- Measured on people: `none` in both columns, and roughly `bra` and `sports` in the run. The bikini and the dressed walk are the author's calculation only. The hem column comes from the parts that were later corrected, so take it as a rough share of the tip's travel.
- Up-down and sideways are different springs. Without support, sideways is the slower one.
- A larger chest swings slower. Measure the volume per side on the mesh, at real-world scale, and pass it as `--ml`.

[`scripts/sway.py`](scripts/sway.py) (Python standard library) holds the frequencies and does the arithmetic. `--help` describes the CSV columns. It can also be imported.

## Steps

1. **Rig.** Write down the unit, the frame rate, and the ribcage's left, forward and up axes. One sway bone per side, child of the ribcage bone, is enough.
   - The modelled shape already hangs in gravity. Turn the spring's own gravity off for an upright character, or it sags twice. `bake` adds only the change when the character leans or lies down.
   - Weights are full at the tip and fade smoothly to zero at the collarbone, breastbone, armpit and the fold underneath. Averaged over the surface, travel is about half the tip's without support and about 70% in a sports bra, which moves as one block.
   - Skip a separate layer of sliding skin (it lagged by only 3°) and any push back on the body (1.3 mm of 78).

   Done when moving each bone 40 mm along each axis gives a smooth shape with no crease or hole, and left is the character's left.

2. **Track.** Per side, write the track CSV from the finished body animation: where the tip would be if it were rigid with the ribcage, and the ribcage's axes, in world space. A loop includes its closing frame.

3. **Move it.** Pick one:
   - **Bake**, for film and fixed animations: `sway.py bake track.csv --garment bra [--ml 740] [--loop]`, then key the offsets on the sway bone, converted to its local axes.
   - **Realtime, own script**: port the loop in `bake`, one spring per axis, at a fixed step.
   - **Realtime, the engine's spring bones** (VRM, PhysBones, SpringBoneSimulator3D and the like): their knobs have no unit in common, so tune by response: run the bench below and change the knobs until it passes. Stiffness sets the frequency, drag the damping.
     - Tune at the rate the game runs its springs, and lock that rate. In Godot 4.7, a setting that passed gave more than twice the travel at half the frame rate, and less than half at double.
     - One stiffness for all directions fits the supported presets. `none` needs a spring per axis.

   **Bench**, for every route: put the character upright without its animation and move the ribcage bone along `sway.py bench`, reading px, py, pz as metres to the character's left, forward and up, whatever the scene's axes. Export that motion as a track, as in step 2. For a bake, bake that track without `--loop` and key it. Then record the tip and run `sway.py judge track.csv tip.csv --garment bra`, with the same `--ml`. The track is the one from the rig, not the bench file.

   Done when `judge` passes for every frame rate you ship.

4. **Garment.** Cups or cloth over the chest follow the sway bone with the same weights as the skin below. The hem, band or lower string gets at least the share in the table, also where the skin under it has faded to zero, and the straps fade from the cup's movement to none at the shoulder or neck. With a string top the slipping lower string matters most: in the source, holding it still cut the travel left from 63% of unsupported to 44%. Loose clothes on top follow less, or run as cloth.
   Done when no skin vertex lies outside the garment on any frame of the animation, counted by script.

5. **Measure.** Read the tip vertex, the same one the track was made from, from the deformed mesh and not from the bone, and run `sway.py measure track.csv tip.csv`. It subtracts the ribcage's own movement, which world-space numbers would include.

6. **Look.** Render at real speed from the front and the side, then at quarter speed to find faults. Real speed decides.

## Checks

- Bench: `judge` passes on the tip vertex of the deformed mesh, for bakes as well, and on the garment vertex over it. It also catches a reversed or swapped axis, which looks plausible in a still.
- Standing still, the tip rests where it was modelled. Look at this yourself: `judge` ignores a constant offset, so it can't see a chest that sags twice.
- Real animation: up-down travel is near `judge`'s run figure times (this ribcage's travel / 78 mm) at a similar step rate. Slower steps give much less.
- The tip reaches its lowest point just after the ribcage does, by roughly 10 to 35 ms in a run, to within one frame. Half a step late means the spring is too soft.
- Up-down repeats every step, sideways mainly every stride (two steps). Sideways near 1 in likeness to up-down means one curve is driving both.
- A loop closes in position and speed. Left and right each follow their own track.
- When the body stops, the chest swings once or twice more and is still within a second.

## When it looks wrong

| Looks like | Cause |
|---|---|
| Water balloon, keeps swinging | Damping too low, or the `none` preset under clothes |
| Silicone doll, snaps back | Frequency too high |
| Grows with every step | The frequency sits on the step rate. Real tissue without support is close to it sideways, so check the damping before the frequency |
| Different on another machine | The spring runs once per rendered frame |
| Slides over the ribs as a lump | Weights don't fade at the edges |

## Report

- **The result** first: the file, and a video at real speed.
- The preset and volume used, and the checks as a table with the target next to each number.
- **Still weak**: what an animator would point at, worst first.
- **Not covered**: sideways travel comes out too small. In the source's run it was nearly as large as up-down (74 mm against 85 unsupported, drawing a leaning V from the front), while this spring gave 20 against 88 in a trial. Its sideways frequency is right, its size is not, so say so and leave the body animation alone. The figures come from one adult body, and the change with size is extrapolated. The source gives no forward frequency, so it is set equal to up-down. The spring is linear while real tissue stiffens, so past about 1.5 times the run's travel (jumps, falls) ease the offset into a limit and say that you did.
- The commands to bake and measure again.
