---
name: app-keyboard-fix
description: Use a running web app with the keyboard only. Tab through every screen, open every menu, modal and form and submit each one; list every spot where focus disappears, gets trapped, skips a control or cannot be seen, and fix each with real buttons, labels and a visible focus ring.
disable-model-invocation: true
argument-hint: "[URL or routes, default: the running dev server]"
---

# App Keyboard Fix

Target: `$ARGUMENTS`, or every screen of the dev server when empty, starting the project's dev script if nothing is running. Submit forms only against local or test data: a form that charges, emails or publishes for real is walked up to its submit button and listed under **Skipped**.

Adapted from @MohakBajaj5: <https://x.com/MohakBajaj5/status/2130587888920490099>, as collected in <https://aiforui.dev/prompts>

> use this app with the keyboard only. tab through every screen, open every menu, modal and form, and submit each one without touching the mouse. list every spot where focus disappears, gets trapped, skips a control, or lands somewhere you can't see. fix each one with real buttons, labels and a visible focus ring, not tabindex hacks or click handlers on divs.

## Setup

- **Output dir**: `<session scratchpad>/keyboard/` (no scratchpad means `mktemp -d`), outside the repo.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.
- **Keyboard only** means `page.keyboard.press()` and `page.keyboard.type()`. `page.click()`, `page.fill()`, `page.focus()` and `page.press()` use the mouse or place focus themselves, so they hide the very bugs this looks for.

```js
// Presses Tab (or Shift+Tab) through the page and reports every stop, then every control Tab never reached.
async function walk(page, { key = "Tab", max = 200 } = {}) {
  await page.evaluate(() => {
    const css = (e) => { const s = getComputedStyle(e); return [s.outlineStyle === "none" ? "" : s.outlineWidth + s.outlineColor, s.boxShadow, s.borderColor, s.borderWidth, s.backgroundColor, s.textDecorationLine].join("|"); };
    const all = () => { const out = []; const dig = (n) => n.querySelectorAll("*").forEach((e) => { out.push(e); if (e.shadowRoot) dig(e.shadowRoot); }); dig(document); return out; };
    const top = [...document.querySelectorAll("dialog[open],[aria-modal=true]")].pop();
    document.activeElement?.blur?.();
    window.__kb = { css, all, scope: top ?? document.body, rest: new Map(all().map((e) => [e, css(e)])), seen: new Set() };
  });
  const stops = []; let outs = 0;
  for (let i = 0; i < max; i++) {
    await page.keyboard.press(key);
    const s = await page.evaluate(() => {
      let e = document.activeElement; while (e?.shadowRoot?.activeElement) e = e.shadowRoot.activeElement;
      const k = window.__kb;
      if (!e || e === document.body || e === document.documentElement) return { node: "(nothing)", lost: true };
      const again = k.seen.has(e); k.seen.add(e);
      const r = e.getBoundingClientRect(), hit = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
      return { again, node: e.tagName.toLowerCase() + (e.id ? "#" + e.id : ""), name: (e.getAttribute("aria-label") || e.labels?.[0]?.textContent || e.textContent || "").trim().slice(0, 40),
        ring: k.css(e) !== k.rest.get(e), onScreen: r.width > 1 && r.height > 1 && r.bottom > 0 && r.right > 0 && r.top < innerHeight && r.left < innerWidth, covered: !!hit && !e.contains(hit) && !hit.contains(e) };
    });
    if (s.again) break;
    stops.push(s);
    if (s.lost && ++outs > 1) break; // once is Tab leaving the page for the browser's own controls; it then wraps to the first stop
  }
  const missed = await page.evaluate(() => {
    const k = window.__kb, shown = (e) => e.checkVisibility?.({ visibilityProperty: true }) && e.getBoundingClientRect().width > 1;
    const control = "a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[role=tab],[role=menuitem],[contenteditable=true]";
    return k.all().filter((e) => k.scope.contains(e) && shown(e) && !e.disabled && !k.seen.has(e) && (e.matches(control) || (getComputedStyle(e).cursor === "pointer" && getComputedStyle(e.parentElement).cursor !== "pointer" && !e.closest(control + ",label"))))
      .map((e) => ({ node: e.tagName.toLowerCase() + (e.id ? "#" + e.id : ""), text: e.textContent.trim().slice(0, 40) }));
  });
  return { stops, missed };
}
```

Read its output as leads:

- `lost`: focus is on nothing. Normal where Tab leaves the page, at its end and, for `Shift+Tab`, its start. Anywhere else it is a finding.
- Order: the walk drops focus before it starts, so in an open modal the field that had it comes last.
- `ring: false`: no style changed on focus. Confirm with a screenshot, since a parent may draw the ring. `ring: true` only means something changed, so look at those once too.
- `onScreen: false` or `covered: true`: focus went where nobody can see it.
- `missed`: controls Tab never reached. Inside a tab list, menu, radio group or grid, arrow keys reach the rest, so try those first.
- A walk that ends early with many `missed` is a trap.
- Elements a browser extension injects (`com-1password-button`) are not the app's.

## Steps

1. **Walk.** On every screen, once its data is in, run `walk()` with `Tab` and with `Shift+Tab`. Reach each screen, menu, modal and form by keyboard from the one before it.
2. **Operate.** Open each menu, modal and form with Enter or Space and walk it again while it is open. Use arrow keys inside composite widgets, Escape to close, and submit each form, once with errors and once valid. Check that:
   - focus moves into a modal, stays inside it, and returns to its opener on close
   - a failed submit puts focus on the first wrong field or its message
   - focus lands somewhere sensible after the focused element is deleted or the route changes

   Done when every screen, menu, modal and form has been walked and submitted, and every finding has a number, a place, its kind (**disappears**, **trapped**, **skipped**, **unseen**) and a before shot.

3. **Fix** at the shared component, one commit per cause:

   | Finding | Fix |
   |---------|-----|
   | `div` or `span` with a click handler | `<button type="button">`, or `<a href>` when it navigates |
   | Field or icon button without a name | `<label>`, or `aria-label` when no text can show |
   | No visible ring | a `:focus-visible` outline with 3:1 contrast against its surroundings |
   | Home-made modal | native `<dialog>` with `showModal()`, or the dialog the project already has |
   | Order that jumps | reorder the markup to match the layout |
   | Hidden control still focusable | `inert`, `hidden`, or unmount it |

   Off the table: a positive `tabindex`, `tabindex="0"` plus a key handler on a `div`, and `outline: none` without a replacement. `tabindex="-1"` is fine on a target that code moves focus to, and inside a composite widget's roving focus. A fix that needs a design call goes to **For review**.

4. **Prove it.** Repeat the same walks. Each fixed spot shows a stop with a visible ring in an after shot, `missed` holds only explained entries, and every flow completes by keyboard. The pointer still works on what you changed. Where the repo has an end-to-end suite, add one keyboard-only test per main flow and see it fail on the old code. Run the project's tests, lint and type check.

5. **Report.** Hand off with:
   - **Fixed**: one row per finding: place, kind, what changed, and the before and after shots as absolute paths.
   - **For review**: each finding left, worst first, with the decision needed.
   - **Skipped**: screens, states and submits you did not reach, and why. This run tests the keyboard, not a screen reader.
