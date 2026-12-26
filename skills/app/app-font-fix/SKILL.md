---
name: app-font-fix
description: Make a site's web fonts load faster without changing how anything looks. Measures font bytes per file and per page, cuts each font to the characters, weights, axis ranges and OpenType features in use, splits it into a preloaded core and an extended file behind unicode-range, and proves it with pixel diffs.
disable-model-invocation: true
argument-hint: "[URL or routes, default: the whole site]"
---

# App Font Fix

Target: `$ARGUMENTS`, or every page of the site when empty, served locally from a production build.

Adapted from @shuding: <https://x.com/shuding/status/2115855028737200211>. Quoted as condensed in <https://aiforui.dev/prompts>; the license, character and font-tool rules below come from the full prompt in that post.

> Make this site's web fonts load faster without changing how anything looks. Don't touch font-display or the fallback fonts.
>
> Measure first: the size of each font file and the font bytes each page loads. Then find out what the site actually uses, which characters, weights, axis ranges and OpenType features, and cut each font down to that.
>
> Split each font into two files: a small core that gets preloaded, and an extended file behind unicode-range that only downloads when a page needs it.
>
> Pixel-diff the pages before and after and explain every visible difference. When you're done, tell me the bytes before and after, per font and per page.

A visible change is a regression unless the user approves it: a glyph, weight, width or position that differs. When a cut would cause one, report what it saves and what it changes, and leave it out. Sub-pixel rounding at glyph edges is not one, but it is named in the report.

## Setup

- **Output dir**: `<session scratchpad>/fonts/` (no scratchpad means `mktemp -d`), outside the repo.
- **Browser**: use ego-browser. Run `ego-browser skill` first and follow its guide. Use one TaskSpace for the whole run: name it with `createTaskSpace("<name>")` in the first script, reopen it with `useTaskSpace("<name>")` in the next ones, and call `await task.finish({ keep: [] })` once, in the last script. Each `ego-browser nodejs` run is a fresh process, so paste the helpers a script uses at its top. Every path in a script is a literal absolute path.
- **Pages**: in a new TaskSpace, `await page.goto("about:blank")` first, or the new-tab page's own requests count as the app's. Set a width with `page.cdp("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile })`, `mobile` being true below 800 px. Let the data and any late banner land before you measure or shoot. Shoot with `fullPage: true`, and retry a timed-out shot once.
- **Tools**: `uv`. The commands below fetch `fonttools` and `pillow` without installing them in the project.
- **License**: read each font's license before changing the file. Commercial ones often forbid subsetting; such a font goes to **For review** untouched. An OFL font with a Reserved Font Name must be renamed inside the file (name IDs 1, 3, 4, 6 and 16) once it is subset; the CSS family name can stay.

```bash
# Size, glyphs, axes, features, hinting and real character coverage of each file.
uvx --from 'fonttools[woff]' python - FONT... <<'EOF'
import os, sys
from fontTools.ttLib import TTFont
for path in sys.argv[1:]:
    f = TTFont(path)
    feats = sorted({r.FeatureTag for t in ("GSUB", "GPOS") if t in f and f[t].table.FeatureList for r in f[t].table.FeatureList.FeatureRecord})
    axes = {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes} if "fvar" in f else {}
    license = f["name"].getDebugName(13) or ""
    print(path, os.path.getsize(path), "bytes", f["maxp"].numGlyphs, "glyphs", "axes", axes, "features", feats, "hinted" if "fpgm" in f or "cvt " in f else "unhinted", "| reserved name" if "Reserved Font Name" in (f["name"].getDebugName(0) or "") + license else "")
    runs = []
    for c in sorted(f.getBestCmap()):
        if runs and c == runs[-1][1] + 1: runs[-1][1] = c
        else: runs.append([c, c])
    print("unicode-range:", ",".join(f"U+{a:X}" + (f"-{b:X}" if b > a else "") for a, b in runs))
EOF
```

```bash
# Pixel diff of one before/after pair. Changed pixels show white in diff.png.
uv run --no-project --with pillow python - before.png after.png diff.png <<'EOF'
import sys
from PIL import Image, ImageChops
a, b = (Image.open(p).convert("RGB") for p in sys.argv[1:3])
if a.size != b.size: sys.exit(f"size changed: {a.size} -> {b.size}")
d = ImageChops.difference(a, b).convert("L")
print("changed pixels:", sum(d.histogram()[1:]), "max delta:", d.getextrema()[1], "box:", d.getbbox())
d.point(lambda v: 255 if v else 0).save(sys.argv[3])
EOF
```

## Steps

1. **Measure first.** Run the first Setup command on every font file. Load every page with the cache off (`page.cdp("Network.setCacheDisabled", { cacheDisabled: true })` after `Network.enable`) and record which font files it downloads, their bytes, and what it preloads. Screenshot every page at 390 and 1440 px wide, after `document.fonts.ready`, as the baseline. Include pages with code, italics, accented characters, CJK, components with their own font settings, and states that open on a click. Shoot everything twice: what differs between two baselines is animation or other noise, so freeze it or set it aside.

2. **Find what the site uses**, per font file. Check stylesheets, inline styles and component code:
   - **Characters**: from the rendered text of every page and from the content source. Include what CSS adds: `content`, list markers, `text-transform`, and the U+2010 hyphen `hyphens: auto` draws.
   - **Weights and axis values**: every one that computes, with one-off overrides and bold inside italics.
   - **OpenType features**: `font-feature-settings`, `font-variant-*`, and those on by default (`kern`, `liga`, `calt`, `ccmp`, `locl`, `mark`).

   Text users type or a CMS supplies can hold any character. There, the extended file keeps everything the original covered. On a fixed site it keeps the characters in use plus Latin-1 and Latin Extended-A.

3. **Cut and split** with a script committed beside the fonts, with a comment saying when to run it again. It starts from the original files, kept in the repo or fetched by version. Per font:

   ```bash
   uvx --from 'fonttools[woff]' fonttools varLib.instancer full.woff2 wght=400:700 -o ranged.ttf
   uvx --from 'fonttools[woff]' pyftsubset ranged.ttf --unicodes="$CORE" --layout-features+=tnum --glyph-names --no-hinting --flavor=woff2 --output-file=core.woff2
   uvx --from 'fonttools[woff]' pyftsubset ranged.ttf --unicodes="$EXTENDED" --layout-features+=tnum --glyph-names --no-hinting --flavor=woff2 --output-file=extended.woff2
   ```

   - **Core**: ASCII, the punctuation most pages use (curly quotes, dashes, ellipsis), and any other character most pages use, such as é on a French site. Preload it, and only it.
   - **Extended**: the rest. Have the script subtract the core's characters, as `pyftsubset` has no exclude option.
   - Keep `--glyph-names`: without it, Chrome on macOS draws small text with different edges, for about 3% smaller files.
   - `pyftsubset` drops features such as `tnum`, `ss01` and `zero` unless named, so list every one the site turns on.
   - Limit an axis to the range in use. This rounds the outlines a little, so diff it on its own; pin it to one value only when nothing overrides it.
   - Hinting affects Windows at small sizes. If the site has Windows users and the font is hinted, keep it or ask.

4. **Wire it up.** Two `@font-face` rules with the same family, weight range and style, each with the `unicode-range` its own file really covers: run the first Setup command on the output and copy that line. Leave `font-display` and the fallback fonts as they are. Keep both files in one family: under separate names, a fallback face the framework generates can land between them and draw the extended characters first.

5. **Prove it.** Take the same screenshots from the same content and run the pixel diff from Setup on each pair. Explain every visible difference: content that changed, a regression to fix, or sub-pixel rounding. To find a cause, rebuild with one option changed at a time. Kerning between a core and an extended character is lost, since they sit in two files; when a diff shows it, move that character into the core. Then load every page with the cache off again: the extended file downloads only where a page has one of its characters.

6. **Report.** Hand off with:
   - **Bytes before → after**, per font and per page.
   - **Pixel diffs**: pages compared, and each difference with its explanation.
   - **For review**: cuts that would change rendering with what each saves, and fonts the license keeps you from touching.
   - **Deviations** from the prompt and what each cost, how to run the script again, and pages skipped.
