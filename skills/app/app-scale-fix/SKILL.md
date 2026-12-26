---
name: app-scale-fix
description: Open and screenshot every page of an app, list the 5 biggest hierarchy and density problems, define a spacing scale, a type scale and at most 5 color tokens, then rebuild using only those with no gradients. Proves it with a census of computed styles and screenshots at 1440 and 390.
disable-model-invocation: true
argument-hint: "[URL or routes, default: every page]"
---

# App Scale Fix

Target: `$ARGUMENTS`, or every page of the running app when empty, starting the project's dev script if nothing is running.

Adapted from @Voxyz_ai: <https://x.com/Voxyz_ai/status/2121981549713457427>, as collected in <https://aiforui.dev/prompts>

> Run my app, open every page in Chrome yourself and screenshot it. List the 5 biggest hierarchy and density problems first. Then define a spacing scale, type scale and max 5 color tokens. Rebuild using only those. No gradients. Screenshot at 1440 and 390, fix what looks off

## Setup

- **Branch**: work on a new one (`wt switch --create refactor/scale`, or `git worktree add`), and run the app from it. The branch is the hand-off; don't merge it.
- **Output dir**: `<session scratchpad>/scale/` (no scratchpad means `mktemp -d`), outside the repo.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.

```js
// Every distinct type style, spacing value, color and gradient in use, with counts.
const census = (page) => page.evaluate(() => {
  const tally = {}, add = (k, v) => { (tally[k] ??= {})[v] = (tally[k][v] ?? 0) + 1; };
  const clear = (c) => c === "transparent" || /[,/]\s*0\)$/.test(c);
  for (const e of document.body.querySelectorAll("*")) {
    if (e.closest("svg,img,video,canvas") || !e.checkVisibility({ visibilityProperty: true })) continue;
    const s = getComputedStyle(e), text = [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim());
    if (text) { add("type", `${s.fontSize}/${s.lineHeight} ${s.fontWeight}`); add("color", s.color); }
    if (!clear(s.backgroundColor)) add("color", s.backgroundColor);
    for (const d of ["Top", "Right", "Bottom", "Left"]) {
      for (const p of ["margin", "padding"]) if (parseFloat(s[p + d])) add("space", s[p + d]);
      if (parseFloat(s["border" + d + "Width"]) && !clear(s["border" + d + "Color"])) add("color", s["border" + d + "Color"]);
    }
    for (const g of [s.rowGap, s.columnGap]) if (parseFloat(g)) add("space", g);
    if (/gradient/.test(s.backgroundImage)) add("gradient", e.tagName.toLowerCase() + "." + [...e.classList].join("."));
  }
  return tally;
})
```

## Steps

1. **Look.** Open every page yourself and screenshot it at 1440 and 390 px wide, with its dialogs, menus, empty and error states. Save `census()` for each.

2. **List the 5 biggest hierarchy and density problems**, worst first, and print them before any edit. Each names the page, what the eye goes to, what it should go to, and the shot that shows it. "Inconsistent spacing" is a cause; "the delete button outweighs Save on /settings" is a problem.

3. **Define the scales** in the place the project keeps its tokens (theme config, CSS variables):
   - **Spacing**: one short series, such as 4 8 12 16 24 32 48 64.
   - **Type**: as few steps as the hierarchy needs, usually 4 or 5, each with its size, line height and weight.
   - **Color**: at most 5 tokens, named by role, such as background, surface, text, muted (borders too) and accent. Every tint, opacity variant, hover shade and status color takes one of the 5. Dark mode gives the same roles a second value. Text keeps 4.5:1 contrast on every background it sits on, 3:1 when large.
   - Start from the values the census shows most, so the rebuild keeps the product's look. When the product truly needs a sixth color, don't add it: list it under **For review**.

   Outside the scales: photos, logos, chart series and third-party embeds. Name each one.

4. **Rebuild** shared components first, then each page, using only those tokens, and solve the 5 problems as you go. No gradients. One commit per component or page. Delete old tokens, one-off values and overrides rather than mapping them to new names.

5. **Judge.**
   - `census()` on every page shows only token values and no gradient. Browser default styles count: an unstyled button's 13.333 px is drift. `auto` margins resolve to pixels, so check an odd value in the code before chasing it. The census names values, not elements, and sees neither border widths, radii, shadows nor layout shift; the shots cover those.
   - Screenshot every page at 1440 and 390 and look at each. Fix what looks off, then shoot again, until a full pass finds nothing.
   - Each of the 5 problems is gone in its after shot.
   - Every control still works, and the project's tests, lint and type check are green.

6. **Lock.** Where the project's linter or theme can reject values off the scale, turn that on and see it fail on an old value. Without one, add a test to the runner the project has, or list the rule for review.

7. **Report.** Hand off with:
   - **The 5 problems**: each with its before and after shots as absolute paths.
   - **Scales**: the final tokens, and distinct values before → after for spacing, type and color.
   - **For review**: what needs a design or brand call.
   - **Skipped**: pages and states you did not reach, and why.
   - The branch and its next command.
