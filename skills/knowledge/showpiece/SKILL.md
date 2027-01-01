---
name: showpiece
description: Make or rework anything people see, hear or use, such as a web page, a voice-over, a video or a slide deck, in one unattended run, to a standard that would impress someone who makes them for a living. Studies references, gets a rough version working end to end, then spends most of the run taking in its own output the way the audience will and fixing the worst thing in it, with a fresh critic before the last pass. Takes hours and many tokens.
disable-model-invocation: true
argument-hint: "<what to make, or the work to improve> [references] [time limit]"
license: MIT
---

# Showpiece

Make: `$ARGUMENTS`. If it doesn't say what to make, ask once, before starting. After that the user is away: make every creative call yourself and note the ones they may want to change. What would need their yes, such as publishing, paying, or cloning a real person's voice, stays undone and goes into the report.

For a 3D game, scene or video use `3d-showpiece` instead, if it is installed.

Adapted from @alexalbert__'s prompt for 3D games and videos: <https://x.com/alexalbert__/status/2135109365401309225>

**The bar** is a professional in this field being impressed, down to the one icon that sits a pixel low or the one name read wrong. There is no hurry unless the user set a time limit. Finishing early is the usual way this fails.

**With a time limit**, have the rough version working by a third of it, call the critic by two thirds, and start the final version with a sixth left. When time runs out, hand over the last good version and list what is still open.

**Checking** means taking in the finished thing the way its audience will: all of it, then up close, beside a reference of the same kind. Code that should be right, or a build that finished without errors, says nothing about the result.

## How to check

| | Whole | Up close | Moment to moment | What this misses |
|---|---|---|---|---|
| **Web page or app** | in a real browser, at phone and desktop width, with content as long and as messy as the real thing | crops at full resolution; every state: hover, focus, empty, loading, error | consecutive frames through loading, scrolling and each transition, for jumps and flashes | a script that clicks the expected path proves only that path. Do the user's task with mouse, touch and keyboard, then with odd input, the back button, a reload and a direct link |
| **Speech** | a transcript of the audio against the script, compared by sound: numbers written out, homophones counted as equal; loudness, peaks, speaking speed and the length of each pause against the reference | names, numbers, foreign words, and every word with more than one reading | each join between clips: a jump in loudness, pitch, speed or background noise, a cut breath | a transcript hides misreadings, and no number tells whether it sounds human (see below) |

**Anything else**: before you build, fill in the same four cells for it. If nothing in it moves, the third is what someone gets in the first three seconds. For the last one, ask what could be wrong while every check still passes.

**Speech you can't hear.** If a model or tool here takes audio in, give it the clip and the reference. Without one:
- **Readings.** A recognizer writes the word it expects: a voice made to read 銀行 as *yínxíng* still came back as 銀行. So make the whole sentence twice more with the same voice and settings, once spelled so the word can only be read right (銀航), once so it can only be read wrong (銀形), and compare the sound itself, for example mel spectrograms aligned by dynamic time warping. Judge by the 0.3 s around the word where they differ most: averaged over the sentence, right and wrong came out nearly the same. Many voices also differ from take to take, so make the same sentence twice to see how much. The clip must lie clearly closer to the right one, by more than that. A substitute can shift the phrasing, so if the result is close, try another with the same sound. Still close: reword the sentence, or list the word under **Not checked**.
- **Delivery.** Plot pitch and loudness over time beside the reference. Flat or repeated contours and pauses in the wrong place show there. With no recording to measure, write down your own targets and call them estimates in the report. Whether it sounds human still goes under **Not checked**.

## Steps

1. **References.** Collect the best real examples: the user's first, then your own search. Cover the main part and everything around it that people usually neglect: in a page the empty state and the footer, in a recording the breaths and the silence. Keep a capture of each, to lay beside your own, and write to a file what makes it good, in terms you can check. In an existing project, its own design system or voice comes before any outside reference. They are for study: keep their source links, and don't copy them into the work.
   Done when everything you plan to make has a reference, or is listed as having none.

2. **Rough version, end to end.** Every part present and working, however crude: the whole flow, or the whole script spoken. Add a quick preview command that captures any part of it, the same way each time. It waits until that part has settled, and you confirm once that each capture shows what its name says.

3. **Check, fix the worst, check again.** Most of the run goes here. Each round:
   - Go through the four cells and your list from step 1 across the whole piece, the neglected parts included.
   - Name the one thing that is worst for the audience, fix that, and check the same place again, plus what the fix could have disturbed.

   A measurement counts once it has caught a fault: as soon as a version passes it, plant the fault it is for in a copy and see it reported. Do that again when you change the measurement. What only an eye or ear can judge is the critic's job.

   Something still wrong after about three tweaks gets thrown out and rebuilt another way. Keep the last good version until the new one is better.

   Done when a whole round finds nothing a professional would point at, or when the time kept for the next step begins.

4. **Fresh critic.** What you have now is a first draft. Give a new subagent the brief, the references, the four cells, and the work itself: captures, audio, and the running build if there is one. Leave out your reasoning and what you think of it, and tell it not to read the source. If it can't take the work in directly, as with most agents and audio, give it the transcript, measurements and plots, and have it say what it couldn't judge. Ask for a picky expert's list, worst first, with the exact place of each fault. No subagents available: do it yourself from the output alone, and say so in the report.
   Then go through step 3 again with that list. Confirm each point in the work before you act on it.

5. **Final version.** Previews stay small and fast until here. Make the release build, or export at full quality, then open exactly the file or address the user will get and check it from beginning to end: it shows faults the previews hid. Fix what you find and export again.

## Report

- **The result** first: where it is, and how to open, play or use it.
- **Still weak**: what a picky expert would still point at, worst first.
- **Not checked**: what you couldn't see, hear or try, and why.
- Creative calls the user may want to change, and anything waiting for their yes.
- The commands for the preview and the final version.
