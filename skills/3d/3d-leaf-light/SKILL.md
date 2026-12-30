---
name: 3d-leaf-light
description: Light a 3D tree in real time so its leaves cast shadows on each other and let sunlight through, brighter or deeper in color by how much light still reaches each leaf, then grade the picture with a few filters measured from reference images. Also repairs foliage whose shaded side is grey, olive or black.
disable-model-invocation: true
argument-hint: "<scene, project or tree mesh> [engine] [reference images]"
---

# 3D Leaf Light

Light: `$ARGUMENTS`. A tree or a scene with trees is required. Ask for it if it is missing. Work on a copy, in the engine the project already uses. Leave the camera, the light's direction and the models as they are.

Render every picture in the background, so no window covers the user's work: Blender with `-b`, Godot on macOS with `-d --embedded --quit-after <frames>` (checked on 4.7), because its `--headless` draws nothing.

Adapted from @dycwjb5992363: <https://x.com/dycwjb5992363/status/2137423387459047570>. The author's: leaves that shadow each other in real time, translucency that follows the strength of the light, a few subtle filters, 4× MSAA (<https://x.com/dycwjb5992363/status/2137496882058563838>), and filters found by having an agent analyze pictures in a style they like (<https://x.com/dycwjb5992363/status/2137427286110716204>). The author has not said which engine it is or how the shader works. The formulas, the density grid, the numbers and the checks were worked out for this skill on test trees in Godot and by measuring the author's clip.

**A shaded leaf is lit by the leaves above it.** Sunlight that passes through a leaf comes out dimmer and deeper in color. A shadow map knows only sun or no sun, so it turns every leaf behind the first one grey or black, and the glow of a backlit crown disappears with it. The missing number is how much foliage the light has crossed.

## Steps

1. **References.** Use the user's pictures, else ask for three to five in the style they want. Measure each one, and later every render, with one script and one definition of a leaf pixel, because a looser one moves the shaded numbers more than any fix does:
   - Crop to leaves and sky, because a warm wall passes for leaves. A leaf pixel is within about 20° of the most common hue in that crop outside the sky, with saturation above 0.45 and value above 0.25. Keep the same hue limits for every render.
   - Sort leaf pixels by luminance in linear light. **Lit** is the mean sRGB color of the brightest tenth, **shaded** of the darkest tenth.
   - **Black level** is the 0.1st percentile, over the whole frame, of each pixel's largest channel.

   | The author's clip, three frames | Hue | Saturation | Value |
   |---|---|---|---|
   | Lit leaves | 39 to 44° | 0.62 to 0.80 | 0.93 |
   | Shaded leaves | 31 to 36° | 0.82 to 0.87 | 0.44 to 0.48 |
   | Sky | 185° | 0.55 to 0.69 | |

   Its black level is 31 to 52 of 255. The user's pictures replace these ranges. Without any, use them for yellow leaves. For another leaf color keep the relation: shaded leaves are a little deeper in color than lit ones, never greyer.
   Done when every measure has a range.

2. **Shadows.** Leaves are geometry, cut to their outline, with 4× MSAA. Switch on shadows from and onto the leaves, and set the light's angular size to the sun's, about 0.5°, so the edges are soft. Keep the crown as it is, even when its shadow is one solid blob. In both test runs that cut gaps into a crown, it turned bald before the shadow opened. Name it under **Still weak** instead.
   Done when single leaves throw shadows on their neighbors on the sunny side.

3. **Three lights on a leaf.** N is the normal on the side the camera sees, L the direction to the sun, `shadow` the shadow map's answer from 0 to 1, and `T` the share of red, green and blue that one leaf lets through:

   ```
   front     = max(N·L, 0) × shadow
   back      = max(−N·L, 0) × shadow × T
   scattered = gain × (exp(−τ × (1 − T)) − exp(−τ))
   color     = sun × (leaf × (front + scattered) + back) + leaf × leaf × ambient
   ```

   - `back` is the glow of a leaf with the sun behind it. `T` is already its color, so it isn't multiplied by `leaf`: doing both turns the glow dark orange. An engine that multiplies all light by the leaf color needs `back / leaf` here. The glow needs the shadow too. Without it the whole crown glows evenly from below and the shadows between leaves are gone.
   - `scattered` is light that came through other leaves. **τ** counts the leaves between this leaf and the sun. The term is 0 at the outside, rises, then fades and shifts toward the color that T lets through most. Start with a gain of 1.
   - `T` in linear light: (0.70, 0.42, 0.05) for yellow ginkgo. For another leaf, start from its color against the sun.
   - `ambient` is multiplied by the leaf color twice, because inside a crown it has already bounced off a leaf. Once is not enough: blue sky light turns the deepest yellow leaves olive. Switch the engine's own ambient off for the leaves.

4. **Count the leaves with a density grid.** Put the crown in a box and divide it into about 32³ cells. Store in each cell its leaf area divided by its volume, as a small 3D texture. In the vertex shader, start at the leaf's base, take 12 steps toward the sun through the box, and add up density × step length. Half of that sum is τ, because leaves at random angles show the sun half their area on average.
   - Use one start point per leaf, stored with the leaf, so a leaf has one value.
   - Trees that share a mesh share the grid. The grid doesn't know about neighboring trees. Turn the direction to the sun into the tree's own space, or every rotated tree is lit from the wrong side.
   - When the sun moves, update that direction in the same frame as the light.
   - When the sun and the trees never move, `scattered` can be stored per leaf instead, separately for each tree that is turned differently.
   - No access to the engine's light function: add `scattered` as emission, multiplied by the sun's color and strength, so it dies with the sun.

5. **Match the light, filters off.** Five settings, in this order, each with its own measure:

   | Setting | What it fixes |
   |---|---|
   | Exposure, or the strength of the sun, in linear light | Lit leaves whose red or green is clipped. Clipping turns yellow leaves lemon, and no filter brings the color back. The whole picture gets darker with it, which is expected. |
   | One factor on τ for the whole crown, from 1 down | Shaded leaves too red. On the test trees 1, 0.5 and 0.25 gave shaded hues of 29, 33 and 35°. |
   | `gain` | Shaded leaves too dark, and a dull crown seen from below. |
   | `T` | A shaded hue the factor can't reach, or a glow in the wrong color. |
   | `leaf` | Lit leaves that stay too saturated. Raise its weakest channel a little. Shaded leaves turn slightly redder with it, so check them again. |

   Done when about a tenth of the lit leaf pixels or fewer are clipped and the hues of lit and shaded leaves are in range. The saturation and value of the shaded leaves are only final after black is lifted in step 7.

6. **Wind.** Flutter the leaves in the vertex shader, and make sure the shadow pass runs the same movement. Done when the shadow on the wall or ground moves with the leaves, and its edges don't crawl or flicker when the wind is off and the camera moves.

7. **Filters.** First one tone curve: it rolls off the brightest leaves and lifts black to the measured level. Let the lift fade out quickly above the darks, by each pixel's largest channel. Yellow leaves have almost no blue, so a lift per channel lands on every one of them and turns the shaded hue red. An even lift washes out the sky. Then turn the sky's hue toward the measured one.
   A small bloom on the brightest leaves and a slight softening of fine detail move none of the measures. Judge them by eye beside a reference, one at a time, and keep one only if you would miss it.

   If the scene has characters, judge the filters with one in the frame. The author agreed with a reader that this saturated look tires the eye (<https://x.com/dycwjb5992363/status/2137546840757383403>) and said it doesn't suit their own characters. If it clashes here too, say so in the report.
   Done when every measure is in range, or the report says which is not and why.

## Check

Use two views: **front**, the scene's own camera, and **under**, from below the crown toward the sun. Step 1's ranges apply only to a view the references show, which is seldom the one from below. Pick out leaves and wall with a flat-color pass, not by hue, and count a pixel as changed above 2 of 255. Then break each check on purpose and see the number move.

| Check | Must be | Break it by |
|---|---|---|
| Leaf pixels that change when the sun's shadows are switched off, both views | more than a third | feeding the leaf shader `shadow` = 1, which gives 0 |
| Hue of shaded leaves, filters off, front | in step 1's range | `scattered` = 0 |
| Sun switched off: leaf pixels brighter than ambient alone | 0 | adding a constant glow to the leaves |
| One lone leaf, sun behind it, shadows on and off, in a channel that isn't clipped | the same brightness | a second leaf between it and the sun, which must darken it |
| `scattered` alone, factor on τ at 1, on a tree turned half around: the crown's half toward the sun, split along the sun's horizontal direction, against the other half | brighter | passing the sun's direction without turning it into the tree's space, which swaps the halves |
| Pixels that show wall at both of two moments of wind | some change | leaving wind out of the shadow pass, which gives 0 |
| Frame time with `scattered` on and off, at the real number of trees | inside the project's budget, or only reported if it has none. If the display caps the frame rate, add copies of the trees until a frame takes longer than the cap | |

The numbers can all pass on a flat crown, so look: single leaves show on the sunny side, from below the glow fades from the rim of the crown inward, and the deepest part is a dark, warm leaf color, never grey, olive or black. The middle of a dense crown stays dark from below. Take the spot that looks least like the references, find the step that caused it, fix it there and render again.
Done when the checks hold and the worst spot left is a matter of taste.

## Report

- **The result** first: before and after from the same camera, in both views, beside a reference.
- The measures from step 1: references, light only, light with filters, and the settings from step 5.
- Frame time, with the graphics card, the resolution and the number of trees and leaves.
- **Still weak**: what a lighting artist would point at, worst first.
- The settings to change for another leaf color or sun, and the command that renders the views again.
