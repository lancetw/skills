// The signs a script can see on the screen as it is now. Scrolls while it runs, then goes back.
export const signs = (page) => page.evaluate(() => {
  const found = new Map(), seen = (e) => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 0;
  const name = (e) => e.tagName.toLowerCase() + [...e.classList].slice(0, 2).map((c) => "." + c).join("");
  const add = (sign, e, detail) => { const k = [sign, name(e), detail].join("|"); found.set(k, { sign, el: name(e), detail, count: (found.get(k)?.count ?? 0) + 1 }); };
  const words = (e) => (e.innerText ?? "").replace(/\s+/g, " ").trim(), all = [...document.body.querySelectorAll("*")].filter(seen);
  const CONTROL = "a[href],button,summary,[role=button],[role=link]", pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  const vivid = (c, min = 60) => { pen.clearRect(0, 0, 1, 1); pen.fillStyle = c; pen.fillRect(0, 0, 1, 1); const [r, g, b, a] = pen.getImageData(0, 0, 1, 1).data; return a > min && Math.max(r, g, b) - Math.min(r, g, b) > 40; };
  const own = (e) => [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.data).join(" ").replace(/\s+/g, " ").trim(); // text drawn by the element itself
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

  const VAGUE = /^(submit|ok|okay|confirm|yes|no|go|click here|learn more|read more|送出|提交|確定|確認|是|否|了解更多|點此)$/i;
  const EMOJI = /\p{Emoji_Presentation}|\p{Extended_Pictographic}\u{FE0F}/u, FIGURE = /^[$€£~<>≈]?\s?\d[\d,.]*\s?(\+|%|x|×|[km]\+?|倍|萬\+?)$/i;
  const ODD = /[§¶†‡※✦✧◆◇→↗⟶]|^[—–·•|]$|\s[—–·•|]\s|[a-z]—[a-z]|(^|\s)\/\/\s/i;
  const sizes = {};
  for (const e of all) {
    if (e.closest("svg")) continue;
    const s = getComputedStyle(e), r = e.getBoundingClientRect(), text = own(e), size = parseFloat(s.fontSize);
    for (const p of [undefined, "::before", "::after"]) {
      const q = getComputedStyle(e, p); if (p && q.content === "none") continue;
      const colors = q.backgroundImage.includes("gradient") ? q.backgroundImage.match(/\w+\([^()]*\)/g) ?? [] : [];
      if (colors.some((c) => vivid(c, 25))) add("glow", e, (q.backgroundClip === "text" ? "gradient text " : "gradient ") + (p ?? ""));
      if (parseFloat(q.filter.match(/blur\(([\d.]+)px/)?.[1] ?? 0) >= 20 && vivid(q.backgroundColor, 25)) add("glow", e, "blurred blob " + (p ?? ""));
    }
    for (const [, color, blur] of (s.boxShadow + ", " + s.textShadow).matchAll(/(\w+\([^)]*\)) -?[\d.]+px -?[\d.]+px ([\d.]+)px/g)) if (blur >= 8 && vivid(color, 25)) add("glow", e, "colored shadow " + color);
    if (r.width >= 4 && r.width <= 14 && Math.abs(r.width - r.height) <= 1 && (s.borderRadius.endsWith("%") ? parseFloat(s.borderRadius) >= 50 : parseFloat(s.borderRadius) >= r.width / 2 - 0.5) && !words(e) && vivid(s.backgroundColor) && !e.matches(CONTROL + ",input"))
      add("dot", e, s.backgroundColor + (e.parentElement.getAnimations({ subtree: true }).some((a) => a.effect.getTiming().iterations === Infinity) ? ", animated" : ""));
    if (/auto|scroll/.test(s.overflowY) && e.scrollHeight > e.clientHeight + 1 && s.scrollbarWidth === "auto" && s.scrollbarColor === "auto" && getComputedStyle(e, "::-webkit-scrollbar").width === "auto") add("scrollbar", e, "scrolls with the default scrollbar");
    if (e.matches(CONTROL + ",input[type=submit],input[type=button]")) { const label = e.getAttribute("aria-label") || words(e) || e.value || ""; if (VAGUE.test(label.trim())) add("button", e, label.trim()); }
    if (!text || e.closest("pre,code,kbd,samp,textarea")) continue;
    (sizes[size] ??= []).push(e);
    if (EMOJI.test(text)) add("emoji", e, text.slice(0, 40));
    if (ODD.test(text)) add("character", e, text.slice(0, 60));
    if (size >= 20 && FIGURE.test(text)) add("number", e, text);
  }
  if (Object.keys(sizes).length > 5) add("size", document.body, Object.entries(sizes).map(([px, es]) => px + " px on " + es.length).join(", "));
  for (const h of all.filter((e) => e.matches("h1,h2,h3"))) {
    const e = h.previousElementSibling, text = e && seen(e) ? words(e) : "", leaf = text && [e, ...e.querySelectorAll("*")].find((x) => own(x));
    if (!leaf || text.length > 40 || e.matches("h1,h2,h3,nav") || e.querySelector("h1,h2,h3") || e.matches(CONTROL) || e.querySelector(CONTROL)) continue;
    const s = getComputedStyle(leaf), pill = [leaf, e].some((x) => !clear(getComputedStyle(x).backgroundColor) || parseFloat(getComputedStyle(x).borderLeftWidth) > 0);
    if (parseFloat(s.fontSize) < parseFloat(getComputedStyle(h).fontSize) * 0.75 && (pill || parseFloat(s.letterSpacing) > 0 || s.textTransform === "uppercase" || /^[^a-z]*[A-Z]{3}[^a-z]*$/.test(text))) add("eyebrow", e, text + " / above: " + words(h).slice(0, 40));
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
export async function arrive(page, url) {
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
