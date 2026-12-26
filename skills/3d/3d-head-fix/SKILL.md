---
name: 3d-head-fix
description: Fix the shape of a 3D head model using a video of that head turning 360°. Turns the video into a black and white matte, measures the mesh against it frame by frame, and moves vertices only where held-out frames say the fit got better. Keeps the topology and the stylization, and writes a new file.
disable-model-invocation: true
argument-hint: "<mesh or .blend> <360° video> [matte video]"
---

# 3D Head Fix

Arguments: `$ARGUMENTS`. A head mesh and a video of that head turning 360° are both required. Ask for whichever is missing.

Adapted from @slot_asuna_ai: <https://x.com/slot_asuna_ai/status/2133557607961133330>

> 頭部が水平に360度回転する参照動画を解析し、既存の顔メッシュの形状精度を向上させてください。

**Measure the shape, never eyeball it.** An agent looking at renders calls a wrong head good. Every claim that the mesh got better is a number from frames the fit never saw. Renders are for the user.

Work in a new folder beside the mesh. The original file stays as it is. Everything is scripts with one command that reruns the whole chain.

## Steps

1. **Matte.** Make a soft 8-bit black and white matte of the subject from the source frames themselves, with a matting model. Keying, regenerating or re-timing the video can shift the outline by pixels, which then becomes shape error. `rembg` with `birefnet-general` works (MIT, about 1 GB to download once). RMBG-2.0 needs a license for commercial use.
   Done when the matte has the source's width, height, frame count and frame rate, frames whose area or outline jumps against their neighbors are listed, and a contact sheet shows the 50% contour drawn on the source.

2. **Region.** Name what the mesh and the video both contain. A bust, stand, hair or neck that only one of them has is masked out of every measurement, in both.

3. **Camera and angles, with the mesh rigid.** Solve the focal length or orthographic scale, camera pitch, turn axis and turn direction once for the whole video, and an angle per frame. Generated turntables rarely turn at an even speed or through exactly 360°. Use landmarks (eye corners, nose tip, ears, chin) as well as the outline, since a round skull barely constrains the angle. Vertices stay put in this step, or a wrong camera gets baked into the shape.
   Done when the landmark residual in pixels is reported per frame.

4. **Noise floor.** Measure how far the video disagrees with itself: outlines half a turn apart should be near mirror images, and neighboring frames should change smoothly. Give each frame and each stretch of outline a weight from that. An error smaller than the floor counts as matched.

5. **Baseline.** Set aside about a fifth of the frames, in short blocks spread around the turn, before any fitting. Record on both sets, per frame and per region (skull, brow, cheek, nose, jaw, ear): outline distance in pixels and as a share of head height, and mask overlap (IoU). Also record cross-sections at fixed heights and the curvature distribution of the mesh.

6. **Fit.** Choose from shape from silhouette, visual hull and multi-view mesh fitting what these inputs support, and say why. Move vertices with a smooth displacement field, coarse first, then finer only where the error is above the floor.
   - Vertex count, order, faces, UVs, weights and materials stay identical. Shape keys move with the basis. Eyes, lashes and other separate parts follow the surface they sit on.
   - Outlines cannot see eye sockets, the mouth, the inner ear or the underside of the nose. There the original's local shape rides along with the surface around it.
   - Large eyes, a tiny nose, a flat cheek or a sharp chin are the character. Pull toward the original mesh, never toward smoothness or a real face.
   - A mesh that was symmetric stays symmetric.

7. **Judge.** Keep a round only when all of these hold, otherwise restore the previous mesh:
   - the held-out outline error fell by more than the noise floor allows for chance;
   - no region got worse beyond the floor;
   - no new flipped or self-intersecting faces;
   - the curvature peaks of the features are still there.

   Then write down what the largest remaining error suggests, change one thing and go again. Stop when the held-out error reaches the floor, or after three rounds in a row without a gain. No gain at all is a valid result: say so and hand back the original.

## Report

- **Result** first: held-out error before → after, next to the noise floor, with the worst region named.
- One image of before and after side by side at the same angles, lighting and pose: front, 45°, profile, back 45°, back.
- The table per region, the cross-section overlays and the curvature comparison.
- **What the video cannot tell**: regions no outline or landmark covered, and frames that were weighted down and why.
- The new mesh, the matte, and the one command that reruns it all.
