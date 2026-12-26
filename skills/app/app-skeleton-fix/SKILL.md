---
name: app-skeleton-fix
description: Audit every skeleton in an app. Measure the loaded UI in its different states first, then size each skeleton to the real thing and prove the two match; list skeletons with no stable size for review.
disable-model-invocation: true
argument-hint: "[route or component, default: every skeleton in the app]"
---

# App Skeleton Fix

Target: `$ARGUMENTS`, or every skeleton in the app when empty. Run it against the dev server, starting the project's dev script if nothing is running.

Adapted from @aidenybai: <https://x.com/aidenybai/status/2112012000272564532>, as collected in <https://aiforui.dev/prompts>

> Audit my skeleton UIs. First measure my loaded UIs in different states with Playwright, then size my Skeleton components to those real UIs

The loaded UI is the source of truth. Measure it before touching a skeleton; a skeleton adjusted by eye is a new guess.

## Setup

- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once. It does the measuring the prompt gives to Playwright. In a repo with its own Playwright suite, the same `page.evaluate` works there.

```js
// Boxes of the rows (direct children) and visible leaves under `root`, relative to it.
const boxes = (page, root) => page.evaluate((sel) => {
  const r = document.querySelector(sel); if (!r) return null;
  const o = r.getBoundingClientRect(), box = (e) => { const b = e.getBoundingClientRect(); return [b.x - o.x, b.y - o.y, b.width, b.height].map(Math.round); };
  const leaf = (e) => !e.children.length || [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim());
  return { root: [Math.round(o.width), Math.round(o.height)], rows: [...r.children].map(box),
    leaves: [...r.querySelectorAll("*")].filter((e) => leaf(e) && e.getBoundingClientRect().height).map((e) => ({ node: e.tagName.toLowerCase() + [...e.classList].slice(0, 2).map((c) => "." + c).join(""), box: box(e), lineHeight: getComputedStyle(e).lineHeight })) };
}, root);

// Holds matching requests so the skeleton stays on screen, measures it, then lets the data through and measures again.
async function compare(page, url, apiPattern, root) {
  await page.cdp("Fetch.enable", { patterns: [{ urlPattern: apiPattern }] });
  let skeleton;
  try { await page.goto(url); await page.waitForTimeout(1000); skeleton = await boxes(page, root); }
  finally { await page.cdp("Fetch.disable"); } // releases the held requests
  await page.waitForLoadState("networkidle");
  return { skeleton, loaded: await boxes(page, root) };
}
```

## Steps

1. **Inventory.** Search for skeletons by name and by look: `Skeleton`, `shimmer`, `placeholder`, `animate-pulse`, `Suspense` fallbacks, `loading.*` route files, and grey fixed-size blocks under any other class name. Pair each with the component it stands in for and the request that replaces it.
   Done when every skeleton has a pair, or is listed as an orphan.

2. **Measure the loaded UI** at 390, 768 and 1440 px wide, here with `mobile: true` at all three, so a scrollbar never changes the width, in each state real data produces: few, typical and many items; shortest and longest text; optional parts missing. Use the app's own seed data or mocks. Record the root box and the leaf boxes per state.
   Done when every pair has a size per state and width.

3. **Compare.** Run `compare()` for the typical state at each width. A skeleton fetched by the server never appears as a browser request: delay the data function locally, without committing it, and call `boxes()` in both phases. Record the difference in root height, row height, row count and the position of each leaf.

4. **Size the skeleton** to the typical state:
   - Reuse the real component's container, grid, padding and gap, so both change together. Copied pixel numbers go stale with the next edit.
   - A text line gets the real text's line height as its box, with the bar drawn inside it.
   - Media takes the real aspect ratio.
   - The row count is the one the request asks for (the page size), or the last known count.
   - The shapes are `aria-hidden`. A loading announcement the code has stays.

   One commit per skeleton. When states differ too much for one size, or the loaded component has no stable size itself, list it under **For review** with the measured range.

5. **Prove it.** Run `compare()` again. A skeleton passes when, in the typical state at all three widths, the root height and every box in `rows` are within 1 px. Look at both phases once in a screenshot. Run the project's tests, lint and type check.

6. **Report.** Hand off with:
   - **Fixed**: one row per skeleton and width: loaded height, skeleton height before, skeleton height after.
   - **For review**: skeletons with no single right size, orphans, and slow content with no skeleton at all.
   - **Skipped**: states you could not produce, and why.
