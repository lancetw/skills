---
name: 3d-gouache-tree
description: Make a 3D tree that looks painted in gouache, opaque watercolor in flat shapes. Gives each leaf cluster one of three or four fixed colors by where the light is and how deep it sits in the crown, casts the shadow from a hidden mesh, and builds a near version with real leaves and a mid-distance version with cards. Also repaints an existing tree whose leaves look noisy.
disable-model-invocation: true
argument-hint: "<tree mesh, or a species> [near | mid | both] [engine or 3D tool] [reference image]"
---

# 3D Gouache Tree

Make: `$ARGUMENTS`. If it names neither a tree mesh nor a kind of tree, ask once, before starting. Default: both versions, in the tool the project already uses. Work on a copy, with scripts, so the tree can be rebuilt when the light or the palette changes.

Adapted from @oters1225: <https://x.com/oters1225/status/2136760662130819115>. The fixed colors, coloring by light and depth across the whole tree, the hidden shadow mesh, UV animation, near leaves as geometry, and mid cards that correct their angle and have a plain plate behind them are the author's, made in Unreal Engine 5.9. The source is not public. The formulas, the lighter top of each clump, the soft normals, moving the hidden mesh, the numbers and the checks were worked out for this skill on test trees in Blender.

**Paint shapes, not leaves.** A painter blocks in a few big light and dark shapes and lets leaves show only at their edges. Every rule below keeps single leaves from breaking those shapes up.

Two sizes of foliage matter. A **clump** is a rounded mass that a painter would block in as one shape. A tree has about 8 to 20. A **cluster** is a handful of leaves inside a clump, and later one card. On a conifer a clump is one flat, drooping bough, and a leaf is a small spray of needles.

The **core** is where the crown spreads from: one point in the middle of a round crown, the line of the trunk in a tall, narrow one. "Out of the crown" below always means away from the nearest point of the core. On a spruce, measuring from a single middle point painted a black belt around the tree while every number still passed.

## Steps

1. **Tree.** Get a trunk, branches and clumps with visible gaps between them, from the user's mesh, the project's own tree tool, or a script. Without gaps there is nothing for the dark shapes to fill, and no coloring brings them back.
   The author grew the trees in TreeLab, <https://github.com/EX3D/treelab> (code MIT, textures under their own terms in `CREDITS.md`). It runs in a browser and loads `.glb` files, but has no button to export a tree as a mesh, so budget a script for that. Ask before downloading it.
   Record for every leaf its cluster, and for every cluster its clump, center and radius.
   Done when the crown, rendered as one flat color against the sky, already reads as the species.

2. **Palette.** Pick three flat greens, dark, middle and light, from the reference or the scene. The near version gets a fourth, darker than the rest, for the deepest gaps. No gradient, no texture and no random tint per leaf: the light adds all other variation.

3. **Color by cluster.** Every leaf in a cluster gets the same color. Score each cluster with three numbers from 0 to 1:
   - **Light**: (cos + 1) / 2 of the angle between the direction out of the crown at the cluster and the direction to the light.
   - **Depth**: how far inside the crown it sits, from 1 at the core to 0 at the crown's outline. Divide by the crown's radius in that direction, or at that height for a trunk line.
   - **Top**: (cos + 1) / 2 of the angle between the direction from its clump's center to the cluster and straight up. It gives every clump a lighter top and a darker underside.

   Score = 0.6 × light + 0.6 × top − depth. Sort the clusters by score and cut the list into the palette. Shares of 35, 38 and 27% from dark to light, or 15, 25, 33 and 27% with four colors, are a start.
   Don't measure depth along the ray to the light. That counts the far side as both unlit and deep, and it turns into one dark mass.
   When the light moves during play, only the light part changes: store the other two per cluster and add it in the shader, with fixed cuts.
   Render the crown unlit, from the sunny side and from the shaded side. Done when both show a few connected shapes at thumbnail size, no color covers more than about half of the shaded side, and the share of neighboring crown pixels that differ in color is less than half of what random colors per leaf give at the same size.

4. **Light.** One plain diffuse shader, no gloss. Leaves point everywhere, so with their own normals each one catches the light differently and the shapes turn to noise again. Give every leaf a **soft normal**, halfway between the direction out of the crown and the direction out of its cluster.
   Most engines flip the normal on the back of a two-sided leaf, which darkens half the leaves. Undo the flip, or feed the soft normal to the shader as plain data. In Blender, render with EEVEE: Cycles turns a leaf black when its soft normal leans away from the camera.
   Done when the lit crown looks the same with every leaf's front and back swapped, and no longer does when you put the flip back on purpose.

5. **Shadow.** The leaves cast none. A **hidden mesh** that only casts shadows does it: one closed, low-poly blob per clump, nearly as big as the clump. The shadow then stays still while leaves flutter and cards turn to the camera.
   Blobs that big poke through the leaves and leave dark discs on the lit side. Shrinking them breaks the shadow on the ground into dots. Instead **move the hidden mesh away from the light, along its rays, by about one clump radius**. For sunlight the shadow on the ground stays the same, because the mesh slides along its own shadow. When the sun moves, move the mesh with it. Keep it above the ground.
   Done when there is a shadow on the ground, it is identical with every leaf turned at random, and the lit side has no disc.

6. **Near version.** Every leaf is geometry, cut to the leaf's outline, with no transparent texture. Four colors. In Unreal, make it a Nanite mesh.

7. **Mid version.** Each cluster becomes a card: a flat patch of leaves, three colors.
   - **Turn cards toward the camera, not all the way.** A fixed card disappears when seen from the side, and a card that fully faces the camera makes the crown look the same from everywhere. Use normal = normalize(N + 1.25 × V), with N the card's own direction out of the crown and V the direction to the camera. It never turns more than about 53° from the camera and it moves smoothly. Turning a card only once it gets too thin makes it snap.
   - **Take the card's up direction from the camera**, not from the world. With the world's up, cards spin when the camera looks down on the tree: up to 175° for one degree of camera movement on a test tree, against 3°.
   - Turn only the geometry. Color and soft normal stay those of the unturned card, or the light swims when the camera moves.
   - **Put a plate behind the leaves**: a ragged flat disc in the card's own color, about 0.6 of the patch's radius, with the leaves loose enough at the rim to show sky between them. A larger plate, or a dense patch, turns the clumps into smooth cotton balls. The plate closes the holes and removes detail that would flicker at this distance. A darker plate does the opposite, because every gap between leaves becomes a new edge.

   Done when a full circle of the camera at three heights finds no card more than 60° from the camera and no card that turns or spins more than about 10° per degree of camera movement, and the near and mid versions have light and dark shapes in the same places. Compare them at the **switching distance**. Where a leaf is about 3 pixels long on the target screen is a start.

8. **Movement.** Leaves flutter by UV animation: scroll or sway the texture coordinates of the leaf patch over its plate, with a different phase per cluster. Leave an empty margin around the patch, wider than the largest offset, or leaves get cut off in a straight line. Near leaves have no texture to slide, so push their vertices with a noise texture, and move the point where it is read around a circle so that the motion loops.
   Branches that bend are a separate system. The author uses Unreal's Dynamic Wind on the tree's bones. Add it only when the engine has such a system or the user asks. The hidden mesh then bends with the branches, but ignores the flutter.
   Done when a whole cycle loops without a jump, no leaf is cut, and the ground shadow doesn't flicker.

## Check

Count on the finished tree, then break each one on purpose and see the count move. A count that stays at 0 after the break is measuring nothing, such as a render without any shadow.

| Count | Must be | Break it by |
|---|---|---|
| Leaf colors stored on the mesh | 3 for mid, 4 for near | tinting one leaf |
| Clusters with more than one color | 0 | recoloring one leaf |
| Ground shadow pixels that change when leaves turn | 0 | letting the leaves cast shadows |
| Cards more than 60° from the camera, full circle | 0 | switching the turning off |

The counts can all pass on a dull tree, so look at it lit: from the sunny side, from the shaded side, from below, and at thumbnail size, beside the reference if there is one. Light shapes sit toward the light, dark ones fill the gaps, and leaves show at the edges of the shapes and against the sky. No color forms a belt at one height. Take the spot that looks least painted, find the step that caused it, fix that step's rule and rebuild. Recoloring clusters by hand is lost at the next rebuild.
Done when the counts hold and the worst spot left is a matter of taste.

## Report

- **The result** first: the files, with near, mid and the switching distance rendered from the same camera, and the reference or the old tree, if there is one, beside them.
- The palette, the direction of the light, and the four counts.
- **Still weak**: what a painter would point at, worst first.
- What was left out or assumed: moving sun, wind on branches, versions for the far distance.
- The command that rebuilds the tree.
