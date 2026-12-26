---
name: app-ui-polish-fix
description: Polish an app's interface by fixing ten signs that make it look AI-generated - colored edge stripes, needless text, stacked modals, slogan copy, leftovers of a first cleanup, a badge on every row, layout shift, rows with one tiny link, screens unlike any real app, and loading states that flash. Counts each sign per screen before and after.
disable-model-invocation: true
argument-hint: "[URL, routes or component, default: every screen]"
---

# App UI Polish Fix

Target: `$ARGUMENTS`, or every screen of the running app when empty, starting the project's dev script if nothing is running.

Adapted from @gkurttech's video of ten signs: <https://x.com/gkurttech/status/2136014514784989589>, drawn as one infographic by @Damon_Cole9: <https://x.com/Damon_Cole9/status/2136110569623265533>

Each **sign** is one named habit that can be counted. It is fixed where it stands and the screen keeps its design. To rebuild a screen from its purpose instead, use app-slop-fix.

## The ten

| Sign | Fix | Leave |
|------|-----|-------|
| **stripe**: a colored bar down the edge of a card or row | Delete it. Space, weight and alignment separate rows | A stripe that marks the one item in a special state: an alert, the selected item |
| **text**: words the user can act without, such as an intro, a sentence under a clear label, a note under a button | Delete it | Errors, units, limits, prices, consequences, legal text, field labels, accessible names |
| **modal**: a dialog that opens another dialog | Do the inner task inside the first one: a field with suggestions, or a step that replaces its content. Undo replaces "Discard?" where the action can be undone | A menu or date picker attached to its field; a confirmation that opens from a page |
| **copy**: a heading, label or button that is a slogan or a joke | Name the thing or the action, in the words the product already uses: "Storage", "Delete forever" | Marketing pages, where the voice is a brand call: list under **For review** |
| **leftover**: what the first cleanup let through, such as a greeting, a stat tile nobody acts on, filters over a list that fits on one screen, details about how a record was made | Delete it in the second pass (step 4) | The only way to a feature |
| **badge**: a pill on the normal case | Say the normal state in plain text, or not at all when the row already implies it. The pill stays on the exception | A state the user has to act on |
| **shift**: content that moves when something loads | Reserve the space: `width` and `height`, or `aspect-ratio` | |
| **row**: a list row that opens something, but only through a small "View" | The link goes on the row's name and covers the row: `::after` with `position: absolute; inset: 0`, and `position: relative` on the row, or it covers its neighbours too. Hover and focus styles go on the whole row, with a chevron as the cue | A link inside a sentence, and a row that opens nothing. Other controls in the row stay, raised above the link |
| **pattern**: a common screen, such as a checkout, arranged unlike the apps people know | Move what is there to where those apps have it, such as the total right above the pay button | A difference the product needs |
| **flash**: an empty message, a spinner or a second skeleton shown before the content | One skeleton in the shape of the loaded content, then the content. The empty message waits for an answer that is really empty | |

## Setup

- **Branch**: work on a new one (`wt switch --create refactor/ui-polish`, or `git worktree add`), and run the app from it. The branch is the hand-off; don't merge it.
- **Output dir**: `<session scratchpad>/ui-polish/` (no scratchpad means `mktemp -d`), outside the repo.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.

```js
// The signs a script can see on the screen as it is now. Scrolls while it runs, then goes back.
const signs = (page) => page.evaluate(() => {
  const found = new Map(), seen = (e) => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 0;
  const name = (e) => e.tagName.toLowerCase() + [...e.classList].slice(0, 2).map((c) => "." + c).join("");
  const add = (sign, e, detail) => { const k = [sign, name(e), detail].join("|"); found.set(k, { sign, el: name(e), detail, count: (found.get(k)?.count ?? 0) + 1 }); };
  const words = (e) => (e.innerText ?? "").replace(/\s+/g, " ").trim(), all = [...document.body.querySelectorAll("*")].filter(seen);
  const CONTROL = "a[href],button,summary,[role=button],[role=link]", pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const vivid = (c) => { pen.clearRect(0, 0, 1, 1); pen.fillStyle = c; pen.fillRect(0, 0, 1, 1); const [r, g, b, a] = pen.getImageData(0, 0, 1, 1).data; return a > 60 && Math.max(r, g, b) - Math.min(r, g, b) > 40; };
  const clear = (c) => c === "transparent" || /[,/]\s*0\)$/.test(c);

  for (const e of all) {
    const s = getComputedStyle(e), r = e.getBoundingClientRect(), up = e.parentElement.getBoundingClientRect();
    if (r.height < 16 || e.closest("svg")) continue;
    for (const [side, other] of [["Left", "Right"], ["Right", "Left"]]) {
      const w = parseFloat(s["border" + side + "Width"]);
      if (w >= 2 && w > parseFloat(s["border" + other + "Width"]) && vivid(s["border" + side + "Color"])) add("stripe", e, "border " + s["border" + side + "Color"]);
    }
    const inset = s.boxShadow.match(/(\w+\([^)]*\)) (-?[\d.]+)px 0px 0px 0px inset/);
    if (inset && Math.abs(inset[2]) >= 2 && vivid(inset[1])) add("stripe", e, "shadow " + inset[1]);
    for (const p of ["::before", "::after"]) {
      const q = getComputedStyle(e, p), w = parseFloat(q.width);
      if (q.content !== "none" && q.position === "absolute" && w >= 2 && w <= 8 && parseFloat(q.height) >= r.height * 0.8 && Math.min(parseFloat(q.left), parseFloat(q.right)) <= 1 && vivid(q.backgroundColor)) add("stripe", e, p + " " + q.backgroundColor);
    }
    if (r.width >= 2 && r.width <= 8 && !words(e) && r.height >= up.height * 0.8 && Math.min(r.left - up.left, up.right - r.right) <= 1 && vivid(s.backgroundColor)) add("stripe", e.parentElement, "strip " + s.backgroundColor);
  }

  const lists = all.map((e) => ({ e, items: [...e.children].filter((c) => seen(c) && c.tagName === e.children[0].tagName && words(c)) })).filter((l) => l.items.length > 2);
  const badges = all.filter((e) => {
    const s = getComputedStyle(e), r = e.getBoundingClientRect(), t = words(e), c = e.closest(CONTROL);
    return t && t.length <= 20 && !e.children.length && r.height <= 32 && r.width < 160 && Math.abs(r.width - r.height) > 4 && parseFloat(s.borderRadius) >= 3 && !e.matches("code,kbd,input,select,textarea")
      && (!clear(s.backgroundColor) || (parseFloat(s.borderTopWidth) > 0 && parseFloat(s.borderLeftWidth) > 0)) && !(c && words(c) === t);
  });
  const counted = new Set();
  for (const { e, items } of lists.toReversed()) { // inner lists first
    const worn = items.map((i) => badges.filter((b) => i.contains(b) && !counted.has(b))).filter((b) => b.length);
    if (worn.length < 2 || worn.length < items.length / 2) continue;
    const tally = {}; worn.flat().forEach((b) => { counted.add(b); tally[words(b)] = (tally[words(b)] ?? 0) + 1; });
    add("badge", e, worn.length + " of " + items.length + " rows: " + Object.entries(tally).map(([t, n]) => t + " " + n).join(", "));
  }

  const from = [scrollX, scrollY];
  for (const { e, items } of lists) {
    if (e.closest(CONTROL)) continue;
    const small = items.slice(0, 3).map((row) => {
      const controls = [...row.querySelectorAll(CONTROL)].filter(seen), box = row.getBoundingClientRect();
      if (!controls.length || row.matches(CONTROL) || row.querySelector("input,select,textarea") || box.width < 200 || box.height > 160 || words(row).length < controls.map(words).join(" ").length + 4) return null;
      row.scrollIntoView({ block: "center", behavior: "instant" });
      const r = row.getBoundingClientRect(), at = [0.1, 0.3, 0.5, 0.7, 0.9].map((x) => document.elementFromPoint(r.left + r.width * x, r.top + r.height / 2));
      const hit = at.filter((h) => h && row.contains(h) && (h.closest(CONTROL) || getComputedStyle(h).cursor === "pointer")).length;
      return hit < 3 && controls.map((c) => c.getAttribute("aria-label") || words(c)).join(", ") + ": " + hit + " of 5 points across the row respond";
    });
    if (small.every(Boolean)) add("row", e, small[0]);
  }
  scrollTo({ left: from[0], top: from[1], behavior: "instant" });

  const open = all.filter((e) => e.matches("dialog[open],[role=dialog],[role=alertdialog],[aria-modal=true]"));
  const modals = open.filter((e) => !open.some((i) => i !== e && e.contains(i) && words(i) === words(e))); // a wrapper is not a second modal
  if (modals.length > 1) add("modal", modals.at(-1), modals.length + " open at once: " + modals.map((m) => words(m).slice(0, 30)).join(" / "));
  return [...found.values()];
});

// Loads a page with every answer 1.5 s late. Returns each different screen on the way (its empty painted blocks, the lines that came and went) and each jump.
async function arrive(page, url) {
  const source = `(() => {
    window.__screens = []; window.__jumps = [];
    setInterval(() => {
      if (!document.body) return;
      const text = document.body.innerText;
      const blocks = [...document.body.querySelectorAll("*")].filter((e) => !e.children.length && !e.textContent.trim() && e.offsetHeight > 4 && !/, 0\\)$|transparent/.test(getComputedStyle(e).backgroundColor)).length;
      const last = window.__screens.at(-1);
      if (last?.text !== text || last?.blocks !== blocks) window.__screens.push({ at: Math.round(performance.now()), blocks, text });
    }, 50);
    new PerformanceObserver((list) => { for (const e of list.getEntries()) if (!e.hadRecentInput && e.value > 0.001) window.__jumps.push({ at: Math.round(e.startTime), score: +e.value.toFixed(3), moved: e.sources.map((s) => (s.node?.nodeType === 1 ? s.node : s.node?.parentElement)?.innerText?.slice(0, 30)) }); }).observe({ type: "layout-shift", buffered: true });
  })()`;
  const net = (latency) => page.cdp("Network.emulateNetworkConditions", { offline: false, latency, downloadThroughput: -1, uploadThroughput: -1 });
  await page.cdp("Network.enable");
  await page.cdp("Network.setCacheDisabled", { cacheDisabled: true });
  const { identifier } = await page.cdp("Page.addScriptToEvaluateOnNewDocument", { source });
  try { await net(1500); await page.goto(url); await page.waitForLoadState("networkidle").catch(() => {}); await page.waitForTimeout(2000); } // a page that polls is never idle
  finally { await net(0); await page.cdp("Network.setCacheDisabled", { cacheDisabled: false }); await page.cdp("Page.removeScriptToEvaluateOnNewDocument", { identifier }); }
  return page.evaluate(() => {
    const lines = (s) => (s?.text ?? "").split("\n").map((l) => l.trim()).filter(Boolean), less = (a, b) => lines(a).filter((l) => !lines(b).includes(l)).slice(0, 12);
    return { screens: window.__screens.map((s, i, all) => ({ at: s.at, blocks: s.blocks, came: less(s, all[i - 1]), went: less(all[i - 1], s) })), jumps: window.__jumps };
  });
}
```

## Steps

1. **Baseline.** At 390 and 1440 px wide, screenshot every screen and save `signs()` for each, with realistic data: a badge is only the normal case if most real rows wear it. Then open every dialog, and from inside it everything that opens something else, and run `signs()` again each time. Run `arrive()` once per route.

2. **Judge.** Give every row a verdict with its reason: **fix**, **leave** or **review**. Read the code first: a color or a badge that comes from data may be the only place that fact is shown, so the fact stays, as a word. The helpers only see stripe, badge, row, modal, shift and flash:
   - In `arrive()`, the screens should go from one loading state to the content. A message that came and then went, or blocks that change again before the content, is a flash. Each jump is a shift.
   - Find **text** and **copy** by reading every string on the screen.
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
   - Look at each pair of shots. The project's tests, lint and type check are green; a test that asserted deleted copy changes with it, and each is named in the report.

6. **Report.** Hand off with:
   - **Fixed**: one row per sign: count before → after, what changed and where, and the before and after shots as absolute paths.
   - **For review**: brand, flow and feature calls, each with what you would do.
   - **Left**: what you judged fine, grouped by reason.
   - **Go deeper**: only when much is left of one kind: app-words-fix for text, app-shift-fix for shifts, app-skeleton-fix for skeleton sizes.
   - **Skipped**: screens and states you did not reach, and why.
   - The branch and its next command.
