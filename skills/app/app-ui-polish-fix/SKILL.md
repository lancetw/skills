---
name: app-ui-polish-fix
description: Polish an app's interface by fixing the signs that make it look AI-generated, in its words, decoration, structure and loading - such as edge stripes, glows, emoji icons, stacked modals, vague buttons, invented numbers and a badge on every row. Counts each sign per screen before and after.
disable-model-invocation: true
argument-hint: "[URL, routes or component, default: every screen]"
---

# App UI Polish Fix

Target: `$ARGUMENTS`, or every screen of the running app when empty, starting the project's dev script if nothing is running.

Adapted from two videos by @gkurttech, part 1: <https://x.com/gkurttech/status/2136014514784989589> (drawn as an infographic by @Damon_Cole9: <https://x.com/Damon_Cole9/status/2136110569623265533>) and part 2: <https://x.com/gkurttech/status/2136422260567314558>

Each **sign** is one named habit that can be counted. It is fixed where it stands and the screen keeps its design. A sign shows a choice nobody made: one the team made on purpose, and can say why, stays. To rebuild a screen from its purpose instead, use app-slop-fix.

## The signs

| Sign | Fix | Leave |
|------|-----|-------|
| **text**: words the user can act without, such as an intro, a sentence under a clear label, a note under a button | Delete it | Errors, units, limits, prices, consequences, legal text, field labels, accessible names |
| **copy**: a heading, label or button that is a slogan or a joke | Name the thing or the action, in the words the product already uses: "Storage", "Delete forever" | Marketing pages, where the voice is a brand call: list under **For review** |
| **eyebrow**: a small label over a heading, often in capitals or a pill | Delete it. The heading names the section | A fact from data, such as a date or category; a step number inside a flow |
| **button**: a label that fits any button, such as "Submit", "OK" or "Learn more" | A verb and its object: "Save address", "Delete invoice". The accessible name follows | A dialog that only informs |
| **character**: §, ¶, arrows, a dash or a dot used to glue text together | A comma or a full stop, or two elements the layout sets apart | User content, code, number ranges, the "…" of a cut or loading text, and punctuation the language itself uses |
| **number**: a figure with no source, such as "12,000+ teams" or "3x the output" | Trace each to a query, a constant with a source or a document. No source on an app screen → delete it, or show real product data in its place. Never write a new figure | A figure bound to data. On a marketing page, list it under **For review** and ask who can back it |
| **stripe**: a colored bar down the edge of a card or row | Delete it. Space, weight and alignment separate rows | A stripe that marks the one item in a special state: an alert, the selected item |
| **glow**: a colored gradient, gradient text, a colored shadow, a blurred blob | One flat color from the project's tokens. Color goes to the one main action | A brand gradient written down in the design system; a dark scrim that keeps text on a photo readable; a scale that encodes data |
| **emoji**: an emoji as an icon in a menu, heading or button | The matching icon from the set the project has, or no icon when the text is enough | User content, reactions, a picker |
| **dot**: a colored or pulsing dot that claims something is live | Bind it to the real state and draw it only where that is true, without the pulse. No such state in the code → delete it | A dot that shows data, with a word beside it: a language, a category, a person who is online |
| **badge**: a pill on the normal case | Say the normal state in plain text, or not at all when the row already implies it. The pill stays on the exception | A state the user has to act on |
| **modal**: a dialog that opens another dialog | Do the inner task inside the first one: a field with suggestions, or a step that replaces its content. Undo replaces "Discard?" where the action can be undone | A menu or date picker attached to its field; a confirmation that opens from a page |
| **row**: a list row that opens something, but only through a small "View" | The link goes on the row's name and covers the row: `::after` with `position: absolute; inset: 0`, and `position: relative` on the row, or it covers its neighbours too. Hover and focus styles go on the whole row, with a chevron as the cue | A link inside a sentence, and a row that opens nothing. Other controls in the row stay, raised above the link |
| **pattern**: a common screen, such as a checkout, arranged unlike the apps people know | Move what is there to where those apps have it, such as the total right above the pay button | A difference the product needs |
| **size**: more font sizes than the screen has levels | One size per level, often three or four in all, from the project's type scale. Weight and color carry the rest | A chart or a code block with its own scale |
| **component**: one job drawn in several ways, such as a switch, a checkbox and a Yes/No select in one settings list | The project's own component, or the most used version when it has none. Then delete the others | Controls that behave differently, such as a choice that applies only on Save |
| **leftover**: what the first cleanup let through, such as a greeting, a stat tile nobody acts on, filters over a list that fits on one screen, details about how a record was made | Delete it in the second pass (step 4) | The only way to a feature |
| **shift**: content that moves when something loads | Reserve the space: `width` and `height`, or `aspect-ratio` | |
| **flash**: an empty message, a spinner or a second skeleton shown before the content | One skeleton in the shape of the loaded content, then the content. The empty message waits for an answer that is really empty | |
| **scrollbar**: a scrolling panel with the default bar, which pushes the columns aside on Windows | `scrollbar-width: thin`, a `scrollbar-color` from the tokens and `scrollbar-gutter: stable` | The page's own scrollbar. Never hide a bar: it shows there is more |

## Setup

- **Branch**: work on a new one (`wt switch --create refactor/ui-polish`, or `git worktree add`), and run the app from it. The branch is the hand-off; don't merge it.
- **Output dir**: `<session scratchpad>/ui-polish/` (no scratchpad means `mktemp -d`), outside the repo.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so import the helpers at the top of each script. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.

```js
// signs(page): what a script can see on the screen as it is now, one row per { sign, el, detail, count }.
// arrive(page, url): loads the page with every answer 1.5 s late; returns each different screen on the way (its empty painted blocks, the lines that came and went) and each jump.
const { signs, arrive } = await import("file://<absolute path of this skill's folder>/scripts/signs.mjs");
```

## Steps

1. **Baseline.** At 390 and 1440 px wide, screenshot every screen and save `signs()` for each, with realistic data: a badge is only the normal case if most real rows wear it. Then open every dialog, and from inside it everything that opens something else, and run `signs()` again each time. Run `arrive()` once per route.

2. **Judge.** Give every row a verdict with its reason: **fix**, **leave** or **review**. Read the code first: a color or a badge that comes from data may be the only place that fact is shown, so the fact stays, as a word. `signs()` and `arrive()` point at places to look, and miss some. **text**, **copy**, **leftover**, **pattern** and **component** have no helper:
   - In `arrive()`, the screens should go from one loading state to the content. A message that came and then went, or blocks that change again before the content, is a flash. Each jump is a shift.
   - Find **text** and **copy** by reading every string on the screen, and check every button label and figure while you are there.
   - For **component**, search the code for a second version of each control (button, switch, dialog, menu, date field) and compare the screenshots side by side.
   - For **pattern**, take each screen of a common kind and look at three real, well-known apps that have it, in the browser or in published screenshots. Write down what all three do the same way, with a link to each. Memory is not a source: if you could not look, skip this sign and say so.

   Done when every helper row, every string and every common screen has a verdict.

3. **Fix**, one commit per sign, in the shared component where there is one. Use the components, tokens and words the project already has. Delete the styles, components and translation keys nothing uses any more.

   Moving something within its screen is a fix. Adding, dropping or reordering the steps of a flow, or removing a feature, goes to **For review**.

4. **Critique, then delete more.** Screenshot the result and go through every element once more: what would the user fail to do without it? Nothing → it is a leftover, delete it.

5. **Prove it.** Run the same helpers with the same data.
   - Every row marked **fix** is gone, and no new row appeared without a verdict.
   - Click each changed row at its empty middle, and each other control in it: both do their own job. Reach the row with Tab and open it with Enter.
   - Finish each flow that had stacked modals, and cancel it halfway: nothing typed is lost without a warning or an undo.
   - Every control from the baseline is still reachable, or is listed as cut with its reason.
   - Look at each pair of shots. The project's tests, lint and type check are green; a test that asserted deleted or renamed copy changes with it, and each is named in the report.

6. **Report.** Hand off with:
   - **Fixed**: one row per sign: count before → after, what changed and where, and the before and after shots as absolute paths.
   - **For review**: brand, flow and feature calls, each with what you would do.
   - **Left**: what you judged fine, grouped by reason.
   - **Go deeper**: only when much is left of one kind: app-words-fix for text, app-scale-fix for font sizes and color, app-shift-fix for shifts, app-skeleton-fix for skeleton sizes.
   - **Skipped**: screens and states you did not reach, and why.
   - The branch and its next command.
