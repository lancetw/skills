---
name: app-shift-fix
description: Load every page on a slow connection with the cache off, at mobile and desktop widths, and record every layout shift on load and after interaction; fix the cause of each one, prove it with a before and after video, and list the rest for review.
disable-model-invocation: true
argument-hint: "[URL or routes, default: every route of the running app]"
---

# App Shift Fix

Target: `$ARGUMENTS`, or every route of the app when empty. Serve the production build locally if the project has one: a dev server injects styles late and shows shifts users never get. Otherwise use the dev server.

Adapted from @emilkowalski: <https://x.com/emilkowalski/status/2127799873571336547>, as collected in <https://aiforui.dev/prompts>. Some of the checks and causes below follow his Fix Layout Shift skill: <https://aiforui.dev/skills/fix-layout-shift>

> Load every page in my app with a slow connection and cache disabled, at mobile and desktop widths.
>
> Record every layout shift: content that jumps when fonts, images, or data arrive, buttons that move right before you click them, text that changes width when a number updates.
>
> Then click through the main flows and check for shifts after interaction too, not just on load. Fix the cause of each one, not the symptom. Reserve space, set dimensions, use tabular numbers, and keep skeletons the same size as the content they stand in for.
>
> Record a before and after video of every fix so I can see the jump is gone, and send me a list of what you changed and why.

A **shift** is content that moves when nothing the user did explains it. Movement the user asked for, right as they ask (opening an accordion, adding a row), is not one.

## Setup

- **Output dir**: `<session scratchpad>/shift/` (no scratchpad means `mktemp -d`), outside the repo. Needs `ffmpeg` for the videos; without it, keep the frames and say so.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.
- **Sizes**: mobile 390 × 844 with touch, desktop 1440 × 900.
- **Map**: list every route from the router, and the main flows through them (create, edit, search, filter, paginate, submit, open a dialog). Note which need a login or seed data.

```js
const OBSERVER = `(() => {
  const name = (n) => { const e = n?.nodeType === 1 ? n : n?.parentElement; return e ? e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + [...e.classList].slice(0, 2).map((c) => "." + c).join("") : "?"; };
  window.__shifts = [];
  new PerformanceObserver((list) => {
    for (const e of list.getEntries()) window.__shifts.push({
      at: Math.round(e.startTime), score: +e.value.toFixed(4), afterInput: e.hadRecentInput,
      moved: e.sources.map(({ node, previousRect: a, currentRect: b }) => ({ node: name(node), // rects are clipped to the viewport and empty outside it
        move: !b.height ? "left the view" : !a.height ? "entered the view" : Math.round(b.x - a.x) + ", " + Math.round(b.y - a.y) + " px" })),
    });
  }).observe({ type: "layout-shift", buffered: true });
})()`;

async function slowLoad(page, url, { width, height, touch }) {
  await page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: touch });
  await page.cdp("Emulation.setTouchEmulationEnabled", touch ? { enabled: true, maxTouchPoints: 5 } : { enabled: false });
  await page.cdp("Network.enable");
  await page.cdp("Network.setCacheDisabled", { cacheDisabled: true });
  await page.cdp("Network.emulateNetworkConditions", { offline: false, latency: 400, downloadThroughput: 51200, uploadThroughput: 51200 });
  const { identifier } = await page.cdp("Page.addScriptToEvaluateOnNewDocument", { source: OBSERVER });
  await page.goto(url);
  await page.waitForLoadState("networkidle");
  await page.waitForTimeout(3000); // late banners and web fonts land here
  await page.cdp("Page.removeScriptToEvaluateOnNewDocument", { identifier });
}

// Films the page while `action` runs and writes an mp4 (needs ffmpeg).
async function film(page, mp4, action) {
  const fs = await import("node:fs/promises"), { execFileSync } = await import("node:child_process");
  const dir = mp4.replace(/\.mp4$/, "-frames"); await fs.mkdir(dir, { recursive: true });
  const frames = []; let done = false;
  const camera = (async () => { while (!done) {
    const at = Date.now();
    // Fails while a page commits or an alert is open; that frame is skipped.
    const shot = await page.cdp("Page.captureScreenshot", { format: "jpeg", quality: 70 }).catch(() => null);
    if (!shot) { await new Promise((r) => setTimeout(r, 100)); continue; }
    const file = `${dir}/${String(frames.length).padStart(5, "0")}.jpg`;
    await fs.writeFile(file, Buffer.from(shot.data, "base64")); frames.push({ file, at });
    await new Promise((r) => setTimeout(r, 40));
  } })();
  try { await action(); } finally { done = true; await camera; }
  await fs.writeFile(dir + "/list.txt", frames.map((f, i) => `file '${f.file}'\nduration ${(((frames[i + 1]?.at ?? f.at + 500) - f.at) / 1000).toFixed(3)}`).join("\n"));
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", dir + "/list.txt", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2,fps=30", "-pix_fmt", "yuv420p", mp4]);
  return { frames: frames.length, longestGap: Math.max(...frames.slice(1).map((f, i) => f.at - frames[i].at)) };
}

// await page.goto("about:blank");  // so the film does not open on the previous page
// await film(page, "/abs/shift/before/home-mobile.mp4", () => slowLoad(page, url, { width: 390, height: 844, touch: true }));
// console.log(await page.evaluate(() => window.__shifts));
```

## Steps

1. **Record the loads.** Film every route at both sizes into `before/` and save its `__shifts`. Then look at the frames: the API misses transforms, moves under 3 px, and content that grows without pushing anything. For a node that left the view, take the distance from `getBoundingClientRect()` before and after. When the jump falls inside a gap between frames, film once more; if it still does, show the frames on either side of it and say so.
   Done when every route × size has a video you looked at and a shift list.

2. **Record the interactions.** With the page settled, note `__shifts.length`, film each main flow, then read the entries after it. `afterInput` only means the shift came within 500 ms of an input, so judge each one: did the user ask for this movement? Check these on every screen that has them:
   - an error message or banner that appears above a button
   - a button whose label changes (Save → Saving…)
   - a counter, price or timer that updates
   - hover and active states that add a border or bold text
   - a dialog or menu that removes the scrollbar behind it

3. **Find the cause.** The report names what moved; the cause is usually what changed size above or beside it. Group shifts by cause, worst first: a control that moves under the finger, then visible jumps, then jitter.

   | Cause | Fix |
   |-------|-----|
   | Image, video, embed or ad without a size | `width` and `height`, or `aspect-ratio` |
   | Late data or banner | reserve its space, or place it where nothing sits below |
   | Skeleton of another size | size it to the loaded content |
   | Web font swap | a fallback `@font-face` with `size-adjust` and ascent, descent and line-gap overrides |
   | Number that updates | `font-variant-numeric: tabular-nums`, plus a width for the longest value |
   | Label that changes | a width that fits the longest label |
   | Scrollbar that disappears | `scrollbar-gutter: stable` |
   | Hover border or bold | a transparent border, `outline`, or reserved bold width |

4. **Fix each cause** in the shared component, not per page: one commit per cause. Hiding, fading or delaying content masks a shift; it is never the fix. A cause outside the repo (third-party embed, unpredictable backend count) or one that needs a design call goes to **For review**.

5. **Prove it.** Run the same helpers unchanged into `after/`. A fix counts when its shift is gone from the list and from the video, and no route gained a new one. Run the project's tests, lint and type check.

6. **Report.** Hand off with:
   - **Fixed**: one row per cause: where, what moved and by how many pixels, the cause, what changed and why, and the absolute paths of the before and after videos.
   - **For review**: each shift left, worst first, with its video and the decision needed.
   - **Skipped**: routes, flows or states you never reached, and why.
