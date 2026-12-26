---
name: app-geometry-fix
description: Find where an app's drawing disagrees with its own numbers - list columns, chart curves, nested corners, map framing, card rows, time axes, ring gaps, portrait crops, QR margins and spin centers. Measures each, sets the value the arithmetic gives, and proves it with the same measurement.
disable-model-invocation: true
argument-hint: "[URL, routes or component, default: every screen]"
---

# App Geometry Fix

Target: `$ARGUMENTS`, or every screen of the running app when empty, starting the project's dev script if nothing is running.

The ten rules are adapted from a post by @jaimintf: <https://x.com/jaimintf/status/2136486360114659450>. The thresholds and the helper are this skill's own.

Much of what reads as taste is arithmetic: a default drew something the data or the layout never asked for. So find the number, compute what it should be, and set that. Nudging until it looks right breaks at the next size.

Data, wording, colors, fonts and the spacing scale stay as they are. `app-scale-fix` owns the scales and `app-typography-fix` how text is set.

## Setup

- **Branch**: work on a new one (`wt switch --create fix/geometry`, or `git worktree add`), and run the app from it. The branch is the hand-off; don't merge it.
- **Output dir**: `<session scratchpad>/geometry/` (no scratchpad means `mktemp -d`), outside the repo.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once you have looked at every shot of step 4. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once. For a shot of one element, scroll it into view first: a `clip` outside the viewport comes back blank. Pause animations, so the pairs compare.

```js
// Places where the drawing and the numbers disagree. Each row is a candidate, not a verdict. `lists` selects what holds stacked rows.
const geometry = (page, lists = "nav,aside,[role=navigation],[role=menu],[role=tree],[role=list],ul") => page.evaluate((lists) => {
  const rows = [], box = (e) => e.getBoundingClientRect(), css = (e) => getComputedStyle(e);
  const name = (e) => (e.ownerSVGElement ? name(e.ownerSVGElement) + " " : "") + e.tagName.toLowerCase() + [...e.classList].slice(0, 2).map((c) => "." + c).join("");
  const add = (rule, e, detail) => rows.push({ rule, el: name(e), at: [box(e).left + scrollX, box(e).top + scrollY].map(Math.round).join(), text: e.textContent.trim().replace(/\s+/g, " ").slice(0, 30), detail });
  const seen = (e) => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && box(e).width > 0 && box(e).height > 0;
  const lines = (xs) => xs.sort((a, b) => a - b).reduce((g, x) => (g.length && x - g.at(-1) <= 1 ? g : [...g, x]), []).map(Math.round);
  // What the eye sees inside an element: pictures, and text by its own box.
  const leaves = (root) => [...root.querySelectorAll("*")].flatMap((e) => {
    if (e.parentElement.closest("svg") || !seen(e)) return [];
    if (e.matches("svg,img,canvas,video")) return [{ e, r: box(e), glyph: true }];
    const own = [...e.childNodes].filter((n) => n.nodeType === 3 && n.data.trim()); if (!own.length) return [];
    const range = document.createRange(); range.setStartBefore(own[0]); range.setEndAfter(own.at(-1));
    return [{ e, r: range.getBoundingClientRect(), glyph: [...own[0].data.trim()].length === 1 }];
  });

  for (const root of document.querySelectorAll(lists)) {
    if (root.parentElement.closest(lists) || !seen(root)) continue;
    const all = leaves(root).sort((a, b) => a.r.top + a.r.bottom - b.r.top - b.r.bottom), stack = [], mid = box(root).left + box(root).width / 2;
    for (const l of all) { const last = stack.at(-1); if (last && (l.r.top + l.r.bottom) / 2 < last[0].r.bottom) last.push(l); else stack.push([l]); }
    const slot = { icon: [], label: [], end: [] };
    for (const row of stack) {
      row.sort((a, b) => a.r.left - b.r.left);
      const text = row.findIndex((l) => !l.glyph), end = row.at(-1).r;
      if (text > 0) slot.icon.push((row[text - 1].r.left + row[text - 1].r.right) / 2);
      if (text >= 0) slot.label.push(row[text].r.left);
      if (text >= 0 && text < row.length - 1 && end.left > mid) slot.end.push(end.right);
    }
    if (stack.length > 2) for (const [k, xs] of Object.entries(slot)) { const g = lines(xs); if (g.length > 1) add("columns", root, k + " on " + g.length + " lines: x = " + g.join(", ")); }
  }

  for (const p of document.body.querySelectorAll("*")) {
    if (p.closest("svg,table") || p.children.length < 2) continue;
    const sets = Object.values(Object.groupBy([...p.children].filter(seen), (c) => name(c) + Math.round(box(c).top)));
    for (const cards of sets) if (cards.length > 1) {
      const tops = {};
      for (const c of cards) { const mine = {}; for (const l of leaves(c)) { let k = name(l.e); for (let e = l.e; e !== c; ) { e = e.parentElement; k = name(e) + " " + k; } mine[k] ??= l.r.top; } for (const k in mine) (tops[k] ??= []).push(mine[k]); }
      for (const k in tops) { const g = lines(tops[k]); if (g.length > 1) add("card rows", p, k.split(" ").at(-1) + " at " + g.length + " heights: y = " + g.join(", ")); }
    }
  }

  const paint = (e) => { const s = css(e); return e.matches("img,video,canvas") || s.backgroundImage !== "none" || s.boxShadow !== "none" || parseFloat(s.borderTopWidth) > 0 || !/^transparent$|[,/]\s*0\)$/.test(s.backgroundColor); };
  const radius = (e, c) => Math.min(parseFloat(css(e)["border" + c + "Radius"]) * (/%/.test(css(e)["border" + c + "Radius"]) ? box(e).width / 100 : 1), box(e).width / 2, box(e).height / 2);
  for (const e of document.body.querySelectorAll("*")) {
    if (e.closest("svg") || !seen(e) || !paint(e)) continue;
    let p = e.parentElement; while (p && p !== document.body && !paint(p)) p = p.parentElement;
    if (!p || p === document.body) continue;
    const a = box(p), b = box(e); if (b.width < a.width / 2 && b.height < a.height / 2) continue;
    for (const [c, x, y] of [["TopLeft", b.left - a.left, b.top - a.top], ["TopRight", a.right - b.right, b.top - a.top], ["BottomLeft", b.left - a.left, a.bottom - b.bottom], ["BottomRight", a.right - b.right, a.bottom - b.bottom]]) {
      const outer = radius(p, c), inner = radius(e, c), want = outer - x;
      if (x < 2 || Math.abs(x - y) > 1 || want <= 0 || Math.abs(inner - want) <= 1) continue;
      add("nested radius", e, c + ": outer " + Math.round(outer) + " - gap " + Math.round(x) + " = " + Math.round(want) + ", drawn " + Math.round(inner)); break;
    }
  }

  const scale = (e) => { const m = e.getScreenCTM(); return Math.hypot(m.a, m.b); };
  const strokes = [...document.querySelectorAll("svg :is(path,circle,ellipse,line,polyline)")].filter((e) => seen(e) && css(e).strokeLinecap === "round" && css(e).stroke !== "none").map((e) => {
    const s = css(e), full = e.getTotalLength(), unit = full / (e.pathLength?.baseVal || full), w = parseFloat(s.strokeWidth);
    const dash = s.strokeDasharray === "none" ? [] : s.strokeDasharray.split(/[ ,]+/).map((n) => parseFloat(n) * unit);
    const from = dash.length ? (((-parseFloat(s.strokeDashoffset) * unit) % full) + full) % full : 0, n = dash[0] ?? full;
    const at = (d) => e.getPointAtLength(d > full ? d - full : d).matrixTransform(e.getScreenCTM());
    return { e, dash, w, n, a: at(from), b: at(from + n), px: w * scale(e) };
  });
  for (const { e, dash, w } of strokes) { // one stroke, dashed
    const gap = Math.min(...(dash.length % 2 ? [...dash, ...dash] : dash).filter((_, i) => i % 2));
    if (gap > 0 && gap <= w) add("round caps", e, "gap " + gap.toFixed(1) + " - stroke " + w + " leaves " + (gap - w).toFixed(1));
  }
  for (const [svg, arcs] of Map.groupBy(strokes, (s) => s.e.ownerSVGElement)) { // one stroke per arc
    if (arcs.length < 3 || arcs.some((x) => Math.abs(x.n - arcs[0].n) > arcs[0].n * 0.02)) continue;
    const shut = arcs.filter((x, i) => Math.hypot(x.a.x - arcs.at(i - 1).b.x, x.a.y - arcs.at(i - 1).b.y) <= x.px).length;
    if (shut) add("round caps", svg, shut + " gaps between arcs closed by their caps");
  }

  for (const e of document.querySelectorAll("svg path")) {
    const cmds = [...(e.getAttribute("d") ?? "").matchAll(/([a-zA-Z])([^a-zA-Z]*)/g)].map(([, c, n]) => [c, (n.match(/-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/gi) ?? []).map(Number)]);
    let x = 0, y = 0, curves = 0, worst = 0, at = 0;
    if (!seen(e) || cmds.length < 4 || cmds[0][0] !== "M") continue;
    [x, y] = cmds[0][1];
    for (const [c, n] of cmds.slice(1)) {
      const [nx, ny] = n.slice(-2); if (!/[CL]/.test(c) || !(nx > x)) break;
      if (c === "C") { curves++; for (let t = 0.05; t < 1; t += 0.05) { const u = 1 - t, v = u * u * u * y + 3 * u * u * t * n[1] + 3 * u * t * t * n[3] + t * t * t * ny, over = Math.max(v - Math.max(y, ny), Math.min(y, ny) - v); if (over > worst) { worst = over; at = curves; } } }
      [x, y] = [nx, ny];
    }
    if (curves > 2 && worst * scale(e) > 1) add("curve", e, "leaves its data by " + (worst * scale(e)).toFixed(1) + " px in segment " + at);
  }
  return rows;
}, lists);
```

## The ten rules

The first five are rows of `geometry()`. It reads HTML and SVG; a chart or ring drawn on a canvas, and the last five, take the check named here.

| Rule | The number | Fix |
|------|------------|-----|
| `columns` | In a sidebar or list, icons share one center line, labels one left edge, counts and actions one right edge. Section headers and their chevrons use the same three. | One grid template for every kind of row, with a fixed icon column. A row nested under another is a level of its own: it keeps an indent, and gets one if it has none. |
| `card rows` | Cards side by side have their price and button at the same height, whatever the title length. | `subgrid` rows, or room for the longest title you allow (`min-height: 3lh`). Show the whole title. |
| `nested radius` | Inner radius = outer radius - the gap between the two edges, never below 0. | Derive it: `calc(var(--outer) - var(--gap))`. |
| `curve` | A line stays between the two values it joins, so every peak is a measured one. | A monotone curve: `curveMonotoneX` in d3, `type="monotone"` in Recharts, `cubicInterpolationMode: "monotone"` in Chart.js, `smoothMonotone: "x"` in ECharts. |
| `round caps` | A round cap adds half the stroke width to each end, so a gap needs the stroke width on top of the space you want to see. | Shorten each arc by half the stroke width at both ends, and keep its center. |
| Map framing | The whole route, both ends and their markers, lies in the part of the map no panel covers. Compare the marker boxes with the panel's box. | Pass the covered sides as padding when fitting the bounds, and fit again when the panel changes height. |
| Time axis | One event is one bar. Count bars against events; an event cut at the edge counts twice. | Start the axis where the data is quiet: noon for sleep. Key each row to the day the event starts, and compute the duration from the two timestamps. |
| Portraits | In a row of faces, the eyes sit at one height and equally far apart. Draw a guide line across an enlarged shot. | Store a focal point and zoom per image, for the fixed photos the app ships. Photos that users upload go to **For review**. |
| QR margin | At least 4 modules of the light color on all four sides, in dark mode too. One module = width of the code without its margin / (17 + 4 x version). | The library's margin option, set to 4: some default to 0 (`marginSize` in qrcode.react). Then scan a screenshot with a decoder. |
| Spin center | The center of the object's base stays on one point through a turn. Stop the animation at 0, 45, 135 and 180 degrees and compare; a flat drawing has no width at 90. | Move the pivot to the center of the base: `transform-origin: 50% 100%` in CSS, with `transform-box: fill-box` on a shape inside an SVG; a parent group in 3D, a common anchor when it is a set of frames. |

## Steps

1. **Inventory.** Search the code and open the screens to see which of the ten this app has. Most apps have two to four. Give each rule its places, or **not present**; add nothing to the app to satisfy a rule.
   Done when all ten have an answer.

2. **Measure.** At 1440 and 390 px wide, save a screenshot and `geometry()` for each screen that has one, with real data that stresses it: titles of one and three lines, two equal neighboring peaks, an event across midnight, a ring at 0, one step and full. Set a state in the page when the app gives no way to reach it. A sidebar built from plain `div`s needs its selector passed as `lists`. For the other rules write down the number the table asks for.
   Give each row and number a verdict: **fix**, **review**, or **leave** with a reason. A smooth line that shows no data (a logo, a decoration) is **leave**.

3. **Fix** in the shared component, one commit per rule. Compute the value from the ones it depends on, so it follows when they change. These go to **For review**: a different crop of a person's photo that you can't check by eye, a new chart type, and any change to what the data says.

4. **Prove it.** Same screens, data and widths.
   - Every row marked **fix** is gone, and each number you took by hand now meets its rule. No new row lacks a verdict.
   - Change one input the value depends on (a longer title, a taller panel, a thicker stroke), see the rule still hold, and put the input back.
   - Look at each pair of shots: nothing else moved, and no text is cut off.
   - The project's tests, lint and type check are green.

5. **Report.** Hand off with:
   - **Fixed**: one row per place: the rule, the number before → after, where it lives now, and the before and after shots as absolute paths.
   - **For review**: each with its shot and what you would do.
   - **Left** and **not present**: one line each.
   - **Skipped**: screens you did not reach and rules you could not measure, and why.
   - The branch and its next command.
