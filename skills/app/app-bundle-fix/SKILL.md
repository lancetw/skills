---
name: app-bundle-fix
description: Do a production build, record the gzipped initial JS and LCP per route, find the biggest dependencies and routes, lazy-load what first paint does not need and prefetch it on hover, verify nothing breaks, and show a before/after table.
disable-model-invocation: true
argument-hint: "[routes, default: every route of the production build]"
---

# App Bundle Fix

Target: the routes in `$ARGUMENTS`, or every route when empty (one example per dynamic route).

Adapted from @pontusab: <https://x.com/pontusab/status/2128231120923967979>, as collected in <https://aiforui.dev/prompts>

> Do a production build and record the gzipped initial JS and LCP. Find the biggest dependencies and routes, then lazy-load anything not needed on first paint and prefetch it on hover. Verify nothing breaks, then show a before/after table.

## Setup

- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.

```js
// Gzipped bytes of every script the page loads before it goes idle, and LCP. Run with no interaction.
async function firstLoad(page, url, runs = 5) {
  const { gzipSync } = await import("node:zlib"), lcp = []; let urls = [];
  await page.cdp("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
  await page.cdp("Emulation.setCPUThrottlingRate", { rate: 4 });
  await page.cdp("Network.enable");
  await page.cdp("Network.setCacheDisabled", { cacheDisabled: true });
  await page.cdp("Network.emulateNetworkConditions", { offline: false, latency: 150, downloadThroughput: 204800, uploadThroughput: 93750 });
  for (let i = 0; i < runs; i++) {
    await page.goto(url);
    await page.waitForLoadState("networkidle");
    const r = await page.evaluate(() => new Promise((done) => new PerformanceObserver((l) => done({ lcp: l.getEntries().at(-1).startTime,
      urls: performance.getEntriesByType("resource").filter((e) => /\.m?js(\?|$)/.test(e.name) || e.initiatorType === "script").map((e) => e.name) })).observe({ type: "largest-contentful-paint", buffered: true })));
    lcp.push(Math.round(r.lcp)); urls = [...new Set(r.urls)];
  }
  await page.cdp("Emulation.setCPUThrottlingRate", { rate: 1 });
  await page.cdp("Network.emulateNetworkConditions", { offline: false, latency: 0, downloadThroughput: -1, uploadThroughput: -1 });
  const files = await Promise.all(urls.map(async (u) => ({ url: u, gzip: gzipSync(Buffer.from(await (await fetch(u)).arrayBuffer())).length })));
  lcp.sort((a, b) => a - b);
  return { gzip: files.reduce((n, f) => n + f.gzip, 0), files: files.sort((a, b) => b.gzip - a.gzip), lcpMedian: lcp[runs >> 1], lcp };
}
```

It gzips each file itself, so the number is the same whether the local server compresses or not. The profile is a chosen one: 4x CPU slowdown, 150 ms latency, 1.6 Mbps down. Keep it fixed for the whole run.

## Steps

1. **Baseline.** Make the production build with the project's own command, serve it locally, and run `firstLoad()` on every route. Save the results and the build's commit. A dev server's numbers mean nothing here.

2. **Find the weight.** Run the bundler's own analyzer, or `source-map-explorer` on a build with source maps (`--no-border-checks` when it rejects the map), and list the largest dependencies and the largest routes, with the import that pulls each one in. For each ask what first paint uses it for:
   - **Nothing, and nobody else uses it** → remove it.
   - **A little** → import the part, or use what the platform has.
   - **Nothing yet** → lazy-load: dialogs, editors, charts, maps, command palettes, content below the fold, code for other routes, locales not in use.
   - **Needed** → keep.

   Also look for one package in two versions, a barrel file that drags in its neighbors, server-only code in the client, and polyfills for browsers the project does not support.

3. **Lazy-load** with the framework's own tool (`import()`, `React.lazy`, `next/dynamic`, route splitting), largest first, one commit each:
   - **Prefetch on hover**: call the same `import()` on `pointerenter` and on `focus` of the control that opens it, so keyboard users get it too. Touch has no hover, so prefetch on `pointerdown`.
   - The placeholder has the size of what it stands in for, measured on the loaded feature at each width.
   - A failed chunk load shows an error with a retry, not a blank screen.
   - What paints the largest element stays in the initial load.

4. **Judge** each change: rebuild and run `firstLoad()`. Keep it when the route's gzipped JS fell and no route's median LCP rose above the slowest baseline run. Otherwise revert and note why.

5. **Verify nothing breaks.** Run the project's tests, lint and type check. Then open every lazy feature in the browser on the production build: hover requests the chunk, Tab focus requests it, the click works, and it works with no hover first. Move the mouse away before testing hover, use a real `Tab` press for focus, and `element.click()` in `page.evaluate` for no hover, since `page.click()` hovers on its way. Check the page errors.

6. **Report.** Hand off with:

   | Route | Initial JS, gzip: before → after | LCP median: before → after |
   |-------|----------------------------------|-----------------------------|

   - **Changed**: one line per commit: what moved out of the first load, its size, and when it loads now.
   - **For review**: replacing a dependency, dropping a feature or browser, and what the server could do.
   - **Skipped**: routes not measured, and why. LCP here is a lab number from this machine, not what users see.
