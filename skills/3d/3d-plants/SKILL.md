---
name: 3d-plants
description: Plant a 3D scene by ecotope, the smallest patch of ground where conditions are the same. Maps where sun and rain reach, where roots can hold and where people tread, then lets each overlap decide what grows there, so every plant and every bare spot has a reason. Also replants a scene whose scattered greenery looks fake.
disable-model-invocation: true
argument-hint: "<scene file or project> [region, season] [area to plant]"
---

# 3D Plants

Plant: `$ARGUMENTS`. A scene to plant is required. Ask for it if it is missing.

Adapted from @suemaruuuuuuX: <https://x.com/suemaruuuuuuX/status/2137360017087156450>

An **ecotope** is the smallest patch of ground where the conditions are the same. Plants look fake when noise decides where they go. Here the ecotope decides, and noise only varies the plants inside one.

Work on a copy, with scripts, so the planting can be rebuilt after the scene changes. Leave the buildings, light and cameras as they are.

## Steps

1. **Site.** Write down the region, the season, which way is north, and who looks after the place and how often. Take them from the user or the scene, else choose and say so in the report. They have to agree with the scene's sun: its height and direction must be possible there in that season. Upkeep changes the look most. A lawn mown every week is nearly one even carpet, so when nothing in the scene says, choose a place cut a few times a year. Then list every ground surface, everything that casts shade or keeps rain off, and every place people go: doors, gates, steps, seats, taps, bins, platforms.
   If the scene already has scattered plants, render them as the "before", then clear them from the copy, except any the user wants kept.
   Done when every ground surface in the area is on the list.

2. **Four maps.** Measure each one from the scene's geometry, on one shared grid over the ground, fine enough that the narrowest path or eave is several cells wide and a paving joint is at least one:

   | Map | Question | How to measure |
   |---|---|---|
   | Sun | How much of the day does sun reach it? | Rays toward the sun at several times of day, on an arc that passes through the scene's own sun. The shadow in the render is one moment: plant from it alone and the grass traces the shadow's edge. Tree crowns let part of the light through. |
   | Rain | Does rain reach it? | Rays up, some slanted. Roofs block, tree crowns thin. The strip under an eave stays dry even where slanted rays reach it. Rays can't show where the roof drips: add a wet line about a hand wide just outside the roof's edge. |
   | Soil | Can roots hold? | Surface by surface: open soil, thin or stony soil, gravel, joints and cracks, sealed. The joints of paving are their own cells, and so is a strip about a hand wide at the foot of every wall, post and trunk, where soil collects. |
   | Tread | Do people walk on it? | The routes people take between the places from step 1. They cut corners and go around obstacles. Most worn along the middle, fading to the sides, wider where people stop or turn. A route used daily is bare; one used now and then is narrow, broken and half grown over. |

   Add a fifth map only for something this scene has and these four miss, such as a stream bank, a steep slope or a mown lawn.
   Paint each map on the bare ground, render it from the scene's camera and from above, with the whole area in frame and roofs and tree crowns hidden, and look. Done when each map matches what you see in the scene: the dry strip follows the eave, and every door has a worn route.

3. **Ecotopes.** Split sun, rain and tread into two or three levels, keep the kinds of soil, and overlay them. Every overlap that occurs is an ecotope. Merge the ones that would grow the same thing. Write the table before placing a plant:

   | Ecotope (sun, rain, soil, tread) | Area | What grows, or covers it instead, how tall, share of ground it hides | Why this and not its neighbor's plants |
   |---|---|---|---|

   - Choose plants that live in that region, season and condition. Look them up when unsure, and mark a guess as a guess.
   - Bare ground is an answer: a worn path, the dry strip under an eave, deep shade. It still has a cover, such as packed earth, leaf litter or moss.
   - The levels are choices for this scene, not botany.

   Done when every cell belongs to one ecotope and no two rows give the same reason.

4. **Plant.** The ecotope sets the species, height and cover at each point. Inside it, an even spread is a carpet, and it shows most in the largest ecotope. Each species grows in its own drifts, from a hand to a few steps across, no two the same shape, with ragged edges that thin out into the next one. Round blobs of one species read as camouflage. Ages and sizes are mixed, with a few old plants well above the rest, and plants near shade lean toward the open sky.
   Tufts in a dense drift touch each other. The ground under them keeps the color of its soil, litter or moss: ground painted green hides thin planting from you and from nobody else.
   Borders change over a short distance: plants get shorter and sparser toward a path, and taller where feet and blades can't reach, along walls, posts and fences. Where a post stands on a path, the path wins.

5. **Check.** Count from the finished scene, not from the placement script:
   - Plants whose base stands in an ecotope that doesn't allow them: zero. Then put one on the path on purpose, see the count go up, and remove it.
   - Plants passing through anything solid, paving and furniture included, or with nothing touching the ground, or buried: zero, tested the same way.
   - Species, height and share of ground hidden, seen from straight above, match each ecotope's row in the table, give or take what leans over from next door. Where the count differs, change the plants, not the row.

   These counts can all pass on a dull carpet, so look: from above, from the scene's camera, and from eye height at each kind of border. With the overlay off, the plants alone should show where one ecotope ends and the next begins, and no stretch should look like one stamp repeated. Pick the spot that looks most scattered, ask why that plant grows there, and when the reason is wrong, fix the map or the table row that gave it, plant again and count again. Moving the plant by hand leaves the rule wrong everywhere else.
   Done when the counts hold and the worst spot left is a matter of taste. List it under **Still weak**.

## Report

- **The result** first: the file, and before and after from the same camera.
- The four maps, the ecotope map and its table, with the counts.
- **Still weak**: what an environment artist would point at, worst first.
- Region, season, routes and plants you chose that the user may want to change, and the command that replants.
