---
name: app-words-fix
description: Cut taglines, helper text and secondary labels from every screen of an app, and fix the layout of any screen that needed them to make sense. Counts words per screen before and after, and keeps errors, units, consequences and accessible names.
disable-model-invocation: true
argument-hint: "[URL, routes or component, default: every screen]"
---

# App Words Fix

Target: `$ARGUMENTS`, or every screen of the running app when empty, starting the project's dev script if nothing is running.

Adapted from @Voxyz_ai: <https://x.com/Voxyz_ai/status/2113254050170843418>, as collected in <https://aiforui.dev/prompts>

> Cut taglines, helper text and secondary labels. If a screen needs them to make sense, fix the layout.

## Setup

- **Output dir**: `<session scratchpad>/words/` (no scratchpad means `mktemp -d`), outside the repo.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.

```js
// `data` is a selector for elements holding user data, whose words are not the app's.
const count = (page, data = "") => page.evaluate((data) => {
  const seg = new Intl.Segmenter(undefined, { granularity: "word" }), texts = [];
  const tree = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = tree.nextNode()); ) {
    const e = n.parentElement, text = n.data.trim();
    if (!text || (data && e.closest(data)) || e.closest("script,style,noscript,template") || !e.checkVisibility({ visibilityProperty: true, opacityProperty: true })) continue;
    texts.push({ in: e.tagName.toLowerCase(), words: [...seg.segment(text)].filter((s) => s.isWordLike).length, text });
  }
  return { words: texts.reduce((n, t) => n + t.words, 0), texts };
}, data)
```

## Steps

1. **Baseline.** Screenshot every screen at 390 and 1440 px wide, including empty, error and open-dialog states, and save `count()` for each with the same data and the same `data` selector you will use at the end.

2. **Test each text by hiding it.** Ask what the user loses:
   - **Nothing** → cut. Usual cases: a tagline, a subtitle that repeats the title, helper text that describes the control beside it, a label on something that names itself, "Welcome back", a section intro.
   - **A value, a unit or the next action** → keep.
   - **The meaning, because the layout does not carry it** → cut, and fix the layout: group related things, put them in the order they are used, make the main action look like it, put a heading where the group starts.

   Always kept: error messages, units, what a destructive action will destroy, prices and terms, legal and consent text, form field labels, and every accessible name. Text moved into a tooltip, an info icon or smaller grey type is hidden, not cut.
   Done when every text in every baseline has a verdict.

3. **Cut**, one screen or shared component per commit. Delete the element, its wrapper and spacing, and its translation key in every locale once `rg -F` finds no other use. An icon button that loses its visible label keeps it as `aria-label`.

4. **Judge.** Screenshot and count again with the same data. Look at each pair: the screen's purpose and its next action are clear without the words. If not, fix the layout again; restore the text only when no layout carries it. Every control from the baseline is still there with an accessible name, except a duplicate you cut and name in the report. Run the project's tests, lint and type check; a test that asserted deleted copy changes with it, and each is named in the report.

5. **Report.** Hand off with:
   - **Cut**: one row per screen: words before → after, what went, the layout change that replaced it, and the before and after shots as absolute paths.
   - **For review**: text whose removal is a product, legal or brand call.
   - **Skipped**: screens and states you did not reach, and why.
