---
name: app-typography-fix
description: Set an app's text so it reads well and shows its structure - space around headings, line length, line height and tracking by size, line breaks, inline code, and mixed Chinese and Latin text. Measures every text block at 1440 and 390, fixes the shared styles, and proves that no word changed.
disable-model-invocation: true
argument-hint: "[URL, routes or component, default: every page]"
---

# App Typography Fix

Target: `$ARGUMENTS`, or every page of the running app when empty, starting the project's dev script if nothing is running.

The rules are adapted from cuvii's notes on typography: <https://cuvii.dev/notes/zh/typography/>. The thresholds in the helper are this skill's own.

Spacing carries the hierarchy first: what belongs together sits close, what doesn't sits apart. Size, weight and color come after it, and one of them is usually enough.

Keep the fonts, text sizes, weights, colors and wording the app has. Three neighbors own the rest: `app-scale-fix` the type and spacing scales, `app-font-fix` font files, `app-shift-fix` text that jumps when a font arrives.

## Setup

- **Branch**: work on a new one (`wt switch --create fix/typography`, or `git worktree add`), and run the app from it. The branch is the hand-off; don't merge it.
- **Output dir**: `<session scratchpad>/typography/` (no scratchpad means `mktemp -d`), outside the repo.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once step 4 holds. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.

```js
// Text that breaks a rule of step 2, with the numbers behind it. Each row is a candidate, not a verdict.
const typeset = (page) => page.evaluate(() => {
  const HAN = /[\p{sc=Han}\p{sc=Hiragana}\p{sc=Katakana}]/u, UNIT = /\d+ (?:[KMGT]?i?B|px|[kcm]?m|[km]?g|[kMG]?Hz|m?s|min|h|°[CF]|%|AM|PM)(?!\w)/;
  const rows = [], blocks = new Map(), ctx = document.createElement("canvas").getContext("2d");
  const seen = (e) => e.checkVisibility({ visibilityProperty: true, opacityProperty: true });
  const label = (e) => e.tagName.toLowerCase() + (e.id ? "#" + e.id : "") + [...e.classList].slice(0, 2).map((c) => "." + c).join("");
  const ink = (s, text, lang) => { if ("lang" in ctx) ctx.lang = lang || "inherit"; ctx.font = [s.fontStyle, s.fontWeight, s.fontSize, s.fontFamily].join(" "); return ctx.measureText(text); };
  const wraps = (rects) => rects.length > 1 && rects.at(-1).top > (rects[0].top + rects[0].bottom) / 2; // one line can give several boxes
  const tree = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = tree.nextNode()); ) {
    let e = n.parentElement;
    if (e.closest("script,style,noscript,template,svg,pre,textarea,select") || !seen(e)) continue;
    while (/^(inline|contents)$/.test(getComputedStyle(e).display)) e = e.parentElement;
    blocks.set(e, [...(blocks.get(e) ?? []), n]);
  }
  const all = [...blocks].map(([e, nodes]) => {
    const lang = e.closest("[lang]")?.lang.replace("_", "-") || undefined, lines = [], split = [];
    const words = new Intl.Segmenter(lang, { granularity: "word" }), range = document.createRange(), full = nodes.map((n) => n.data).join("");
    const at = (i, end) => { for (const n of nodes) { if (i < n.length + (end ? 1 : 0)) return [n, i]; i -= n.length; } }; // a word can span several nodes
    for (const w of words.segment(full)) {
      range.setStart(...at(w.index)); range.setEnd(...at(w.index + w.segment.length, true));
      const rects = w.segment.trim() ? [...range.getClientRects()].filter((r) => r.width) : [];
      rects.forEach((r, i) => {
        let line = lines.at(-1);
        if (!line || (r.top + r.bottom) / 2 > line.bottom) lines.push((line = { top: r.top, bottom: r.bottom, left: r.left, right: r.right, words: 0, text: "" }));
        line.left = Math.min(line.left, r.left); line.right = Math.max(line.right, r.right);
        if (!i) { line.text += w.segment; line.words += w.isWordLike ? 1 : 0; }
      });
      if (HAN.test(w.segment) && wraps(rects) && !range.cloneContents().querySelector("br")) split.push(w.segment);
      if (!w.segment.trim() && lines.length) lines.at(-1).text += " ";
    }
    const text = full.replace(/[ \t\r\n]+/g, " ").trim(), s = getComputedStyle(e);
    return { e, s, lang, text, lines, split, size: parseFloat(s.fontSize), han: [...text].filter((c) => HAN.test(c)).length > text.length / 3, head: !!e.closest("h1,h2,h3,h4,h5,h6,[role=heading]") };
  }).filter((b) => b.lines.length && Math.abs(b.e.getBoundingClientRect().width / (b.e.offsetWidth || 1) - 1) < 0.02); // a scaled demo has no real sizes
  // The nearest thing beside a heading: its text, or its box when it is an image or a code block.
  const beside = (e, dir) => { for (; e && e !== document.body; e = e.parentElement) for (let x = e[dir]; x; x = x[dir]) {
    const inside = all.filter((b) => x.contains(b.e)), r = x.getBoundingClientRect();
    if (inside.length) return { top: Math.min(...inside.map((b) => b.lines[0].top)), bottom: Math.max(...inside.map((b) => b.lines.at(-1).bottom)), head: inside.at(-1).head };
    if (r.height > 2 && seen(x)) return r;
  } };
  all.forEach(({ e, s, lang, text, lines, split, size, han, head }) => {
    const add = (rule, detail) => rows.push({ rule, el: label(e), text: text.slice(0, 40), detail });
    const n = lines.length, first = lines[0], last = lines.at(-1), widest = Math.max(...lines.map((l) => l.right - l.left)), track = parseFloat(s.letterSpacing) || 0;
    const longest = han ? Math.round(widest / size) : Math.max(...lines.map((l) => l.text.trim().length)), lead = n > 1 ? (last.top - first.top) / (n - 1) / size : 0;
    const up = head && !e.closest("h1") && beside(e, "previousElementSibling"), down = up && !up.head && beside(e, "nextElementSibling");
    const above = down ? first.top - up.bottom : 0, below = down ? down.top - last.bottom : 0;
    if (above > 0 && below > 0 && above < below * 1.5) add("heading gap", Math.round(above) + " px above, " + Math.round(below) + " px below");
    if (n > 2 && longest > (han ? 45 : 90)) add("measure", longest + " characters in a line");
    if (n > 1 && size >= 28 && lead > 1.35) add("loose heading", "line height " + lead.toFixed(2));
    if (n > 2 && size < 24 && lead < (han ? 1.49 : 1.39)) add("tight text", "line height " + lead.toFixed(2));
    if (!han && size >= 32 && track >= 0 && /[A-Za-z]{2}/.test(text)) add("tracking", size + " px at " + track + " px");
    if (size < 20 && track <= 0 && !HAN.test(text) && /[A-Za-z]{4}/.test(text) && (s.textTransform === "uppercase" || text === text.toUpperCase())) add("caps", "no added tracking");
    if (n > 1 && last.right - last.left < widest / 3 && (han ? last.text.trim().length < 3 : last.words === 1)) add("runt", "last line: " + last.text.trim());
    if (split.length && (head || s.textAlign === "center")) add("split word", split.join(", "));
    if (UNIT.test(text) && !/nowrap/.test(s.whiteSpace)) add("loose unit", text.match(UNIT)[0]);
    if (s.textAutospace !== "normal" && (/[\p{sc=Han}\p{sc=Hiragana}\p{sc=Katakana}][A-Za-z0-9]|[A-Za-z0-9][\p{sc=Han}\p{sc=Hiragana}\p{sc=Katakana}]/u).test(text)) add("han-latin gap", "no space and no text-autospace");
    if (s.textAlign === "center" && /[。，、．]$/.test(text)) {
      const m = ink(s, text.at(-1), lang), r = e.getBoundingClientRect(), off = ((r.left + r.right) / 2 - (last.left + last.right - m.width + m.actualBoundingBoxRight) / 2) / size;
      if (off > 0.25) add("centered stop", "line looks " + off.toFixed(2) + " em left of center");
    }
    if (e.matches("td,td *") && /^[\d\s.,:%$€£¥+−-]*\d[\d\s.,:%$€£¥+−-]*$/.test(text) && !/tabular/.test(s.fontVariantNumeric) && !/tnum/.test(s.fontFeatureSettings) && Math.abs(ink(s, "1111").width - ink(s, "0000").width) > 0.5) add("digits", "proportional in a column");
    for (const c of e.querySelectorAll("code,kbd,samp")) {
      if (!seen(c) || getComputedStyle(c).display !== "inline" || !blocks.get(e).some((t) => !c.contains(t))) continue;
      if (wraps([...c.getClientRects()]) && c.textContent.length < 20) add("split word", c.textContent);
      const a = getComputedStyle(c), b = getComputedStyle(c.parentElement), az = "abcdefghijklmnopqrstuvwxyz";
      const ratio = Math.sqrt((ink(a, "x").actualBoundingBoxAscent / ink(b, "x").actualBoundingBoxAscent) * (ink(a, az).width / ink(b, az).width));
      if (ratio > 1.03) add("inline code", c.textContent.slice(0, 20) + " looks " + ratio.toFixed(2) + "x the text");
    }
    let box = e; while (box && !/hidden|clip/.test(getComputedStyle(box).overflowY)) box = box.parentElement;
    if (box && box !== document.body && box !== document.documentElement) for (const l of lines) {
      const m = ink(s, l.text), cut = l.bottom - m.fontBoundingBoxDescent + m.actualBoundingBoxDescent - box.getBoundingClientRect().bottom + parseFloat(getComputedStyle(box).borderBottomWidth);
      if (cut > 0.5 && cut < size * 0.4) { add("clipped", cut.toFixed(1) + " px of descender"); break; }
    }
  });
  for (const e of document.body.querySelectorAll("*")) {
    const s = getComputedStyle(e), line = (d) => parseFloat(s["border" + d + "Width"]) > 0;
    if (seen(e) && !e.closest("table,svg,input,a") && s.display !== "inline" && (e.tagName === "HR" || (line("Top") !== line("Bottom") && !line("Left") && !line("Right")))) rows.push({ rule: "divider", el: label(e), text: e.textContent.trim().slice(0, 40), detail: "check whether spacing can do it" });
  }
  return rows;
});

// Everything a reader can read, without the spaces: the same before and after.
const letters = (page) => page.evaluate(() => document.body.innerText.replace(/[\s\u{200B}\u{2060}]/gu, ""));
```

## Steps

1. **Baseline.** At 1440 and 390 px wide, open every page with its dialogs, empty and error states, and in every language it ships. After `document.fonts.ready`, save a screenshot, `typeset()` and `letters()` for each, and note which pages scroll sideways.

2. **Judge every row** against its rule, looking at the shot: **fix**, **review**, or **leave** with a reason. A threshold marks where to look, not the value to aim for.

   | Row | Aim for |
   |-----|---------|
   | `heading gap` | clearly more space above a heading than below it, about 2 to 4 times; a small label above a heading is part of it and sits close |
   | `measure` | `max-width` near `65ch` for Latin text, `40ic` for Chinese and Japanese, on the text and not on the tables, code and images beside it |
   | `tight text` | a unitless line height of 1.5 to 1.6 for running text, more when the lines are long |
   | `loose heading` | 1.1 to 1.25 for large headings, a little more for Chinese |
   | `tracking` | `letter-spacing` around `-0.02em` to `-0.03em` on large Latin headings; leave a display font that is already tight |
   | `caps` | small all-caps labels opened up by `0.05em` to `0.09em` |
   | `runt` | `text-wrap: balance` on headings, `pretty` on paragraphs |
   | `split word` | `white-space: nowrap` around the word or the short code, in fixed copy only; the browser guesses where Chinese words start, so read the line before believing it |
   | `loose unit` | a no-break space between a number and its unit |
   | `han-latin gap` | `text-autospace: normal` on the root; it adds nothing where the copy already has a space, so leave the copy alone |
   | `centered stop` | the last line centered without its full stop, by a negative end margin on the mark; Traditional Chinese fonts center the mark in its box and rarely need it |
   | `inline code` | a size in `em` that makes the code look as large as the text around it, often `0.875em` |
   | `digits` | `font-variant-numeric: tabular-nums` where numbers are compared down a column |
   | `clipped` | a taller line or bottom padding, so g, y and p keep their tails |
   | `divider` | space instead of a line, when the line only separates groups |

   Then look for what the helper can't see: a heading that is a styled `div`, a setting closer to the next setting's title than to its own description, a landing page headline broken in the middle of a phrase (break it by sense, even if the lines come out uneven), several kinds of emphasis in one block, text inside a scaled element.
   Done when every row and every shot has a verdict.

3. **Fix** in the shared place: the base styles, the type token, the prose or heading component. One commit per rule.
   - Check `lang` first, on the page and on passages in another language. Glyph shapes, line breaks and `text-autospace` depend on it.
   - Take values from the project's own scale when it has them.
   - Do line breaks last (`runt`, `split word`), since every other fix moves them. `balance` can break a phrase it did not break before: then break by sense instead.
   - `nowrap` belongs in copy that never changes. Work through the widths from the first line down and measure again after each one, since it moves every break after it. User text and lists keep the browser's breaks.
   - A line height or measure that changes a component's height can break a fixed-height box: look at every place that uses it.

   These go to **For review**, not into the code: removing a divider, another font, weight, color or text size (inline code aside), and any change of wording.

4. **Prove it.** Take the same shots with the cache off and run both helpers again at both widths.
   - `letters()` is identical on every page. A difference is a changed word: undo it.
   - Every row marked **fix** is gone and its value meets the aim in step 2, not just the threshold. No new row appeared without a verdict.
   - No page scrolls sideways at 390 that did not before.
   - Look at each pair of shots: the structure is clearer when you squint, and nothing is cut off or pushed out of place.
   - The project's tests, lint and type check are green.

5. **Report.** Hand off with:
   - **Fixed**: one row per rule: rows before → after, the value now and where it lives. Then the before and after shots of each page as absolute paths.
   - **For review**: design calls, each with its shot and what you would do.
   - **Left**: rows you judged fine, grouped by reason.
   - **Skipped**: pages, states and languages you did not reach, and why.
   - The branch and its next command.
