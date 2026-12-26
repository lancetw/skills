---
name: 3d-showpiece
description: Make a 3D game, scene or video in one unattended run, to a standard that would impress someone who makes them for a living. Studies references, gets a rough version working end to end, then spends most of the run looking at its own frames and fixing the worst thing in them, with a fresh critic before the last pass. Takes hours and many tokens.
disable-model-invocation: true
argument-hint: "<what to make> [reference images, videos or links] [time limit]"
---

# 3D Showpiece

Make: `$ARGUMENTS`. If it doesn't say what to make, ask once, before starting. After that the user is away: make every creative call yourself and note the ones they may want to change.

Adapted from @alexalbert__: <https://x.com/alexalbert__/status/2135109365401309225>

**The bar** is a professional in this field being impressed, down to the one tree or patch of water in the background. There is no hurry unless the user set a time limit. Finishing early is the usual way this fails.

**Looking** means opening the image: the whole frame, then crops at full resolution, beside a reference of the same thing. Code that should look right, or a render that finished without errors, says nothing about the picture.

## Steps

1. **References.** Collect pictures and footage of the real thing: the user's first, then your own search. Cover the main subject, each background element (ground, sky, water, plants, crowds), the light, and how things move. Write down what makes each one look real. They are for study: keep their source links, and don't ship them in the work.
   Done when everything you plan to show has a reference, or is listed as having none.

2. **Rough version, end to end.** Every part present and running, however crude: the full length of the video, or the game from start to finish. Add a quick preview command that saves a still or a run of consecutive frames from any moment and camera, the same way each time.

3. **Look, fix the worst, look again.** Most of the run goes here. Each round:
   - Look at stills from across the whole piece, close-ups and background included.
   - Look at consecutive frames for flicker, popping, sliding feet, jitter and motion with no weight.
   - If it is interactive, play it with real input the way a player would: start, move, turn the camera, fail, restart, try to break it.
   - Name the thing that looks worst, fix that, and look at the same frames again, plus what the fix could have disturbed.

   Something still wrong after about three tweaks gets thrown out and rebuilt another way. Keep the last good version until the new one looks better.
   Done when a whole round finds nothing a professional would point at.

4. **Fresh critic.** What you have now is a first draft. Give a new subagent the brief, the references, stills and consecutive frames, and the running build if it is interactive. Leave out your code, your reasoning and what you think of it. Ask for a picky expert's list, worst first, with the frame and place of each fault. No subagents available: do it yourself from the frames alone, and say so in the report.
   Then go through step 3 again with that list. Check each point against the frame before you act on it.

5. **Final version.** Previews stay small and fast until here. With a time limit, set aside enough of it for this step before you start step 3. Render at full quality, or make the release build, then look at that output from beginning to end: sharper settings show faults the previews hid. Fix what you find and render again.

## Report

- **The result** first: where it is, and how to open or play it.
- **Still weak**: what a picky expert would still point at, worst first.
- **Not checked**: what you couldn't look at or play, and why.
- Creative calls the user may want to change.
- A few stills from the final version, and the commands for the preview and the final render.
