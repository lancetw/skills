---
name: app-slop-fix
description: Remove the 75% of a UI that is agent slop. Names what each screen is for, keeps only what serves it, rebuilds the screen from that list, and reports the measured share removed with every feature still reachable.
disable-model-invocation: true
argument-hint: "[URL, routes or component, default: every screen]"
---

# App Slop Fix

Target: `$ARGUMENTS`, or every screen of the running app when empty, starting the project's dev script if nothing is running.

Adapted from @LukeW: <https://x.com/LukeW/status/2122490348337565697>, as collected in <https://aiforui.dev/prompts>

> remove the 75% of this UI that's agent slop.

Asked to tidy, an agent trims the edges. 75% forces the real question: what is this screen for? So decide what stays, then rebuild from it. The number is the aim; the share reported is the one measured.

**Slop** is what an agent adds because screens usually have it, not because this user needs it: cards inside cards, a hero on a tool screen, badges and pills, an icon beside every label, stat tiles nobody acts on, gradients and glows, a second button for the same action, section intros, decorative motion, invented numbers or testimonials.

## Setup

- **Branch**: work on a new one (`wt switch --create refactor/slop`, or `git worktree add`), and run the app from it. The branch is the hand-off; don't merge it.
- **Output dir**: `<session scratchpad>/slop/` (no scratchpad means `mktemp -d`), outside the repo.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.

```js
// Elements that draw something, and the controls by name.
const ink = (page) => page.evaluate(() => {
  const clear = (c) => c === "transparent" || /[,/]\s*0\)$/.test(c);
  const draws = (e) => { const s = getComputedStyle(e);
    return [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) || /^(IMG|SVG|VIDEO|CANVAS|INPUT|SELECT|TEXTAREA|HR)$/i.test(e.tagName)
      || !clear(s.backgroundColor) || s.backgroundImage !== "none" || s.boxShadow !== "none" || ["Top", "Right", "Bottom", "Left"].some((d) => parseFloat(s["border" + d + "Width"]) && !clear(s["border" + d + "Color"])); };
  const shown = [...document.body.querySelectorAll("*")].filter((e) => !e.parentElement.closest("svg") && e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 0);
  return { ink: shown.filter(draws).length, controls: shown.filter((e) => e.matches("a[href],button,input,select,textarea,summary,[role=button]") || (getComputedStyle(e).cursor === "pointer" && getComputedStyle(e.parentElement).cursor !== "pointer"))
    .map((e) => (e.getAttribute("aria-label") || e.labels?.[0]?.textContent || e.textContent || "").trim().slice(0, 40) || `(unnamed ${e.tagName.toLowerCase()})`) };
})
```

## Steps

1. **Baseline.** Screenshot every screen at 390 and 1440 px wide and save `ink()` for each. Use the same data before and after. Rows of real data are content: load one row per list for the counts, and a normal amount for the shots.

2. **Name the job.** For each screen write one sentence: who opens it, to do what. Read the code, routes and docs for it; when they don't say, infer it and mark it as inferred. Then name the one main action and the information needed to take it.

3. **List what stays.** Give every element group a verdict with its reason: **keep** (the job fails without it), **merge** (two do one thing), **cut**. Being nice, common or already built is no reason to keep.
   A control that is the only way to a feature is never cut. It stays or moves to a place you name; dropping the feature itself is the user's decision. Errors, units, consequences, legal text, labels and accessible names stay. A number or warning the code makes up is slop, whatever it looks like.

4. **Rebuild** each screen from its keep list, with the components the project already has, rather than deleting around what is there. One commit per screen. Delete the components, styles, assets and translation keys nothing uses any more.

5. **Judge.**
   - `ink()` after against before. Elements hidden by CSS, folded into a menu or drawn as one image are not removed.
   - Every control name in the baseline is still reachable, or is listed as merged or cut with its reason. Walk each main flow to its end.
   - Look at each pair of shots: the main action is the first thing you see.
   - The project's tests, lint and type check are green.

   Short of 75% on a screen: go back to step 3 once and challenge each keep. Still short: report the measured share and what the rest earns. A screen that was mostly useful has less slop to lose.

6. **Report.** Hand off with:
   - **Removed**: one row per screen: its job, drawn elements before → after with the share, what went, and the before and after shots as absolute paths.
   - **For review**: features and content you would also drop, largest first, each with the reason.
   - **Skipped**: screens and states you did not reach, and why.
   - The branch and its next command.
