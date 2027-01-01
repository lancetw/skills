# lancetw/skills

Taiwan Traditional Chinese (繁體中文) skills for AI coding agents.

## Skills

Skills live under `skills/<category>/<skill-name>/`. `npx skills` finds them recursively, so `-s <skill-name>` works whatever the category.

```
skills/
├── bible/          # Bible study: interpretation, devotionals, fact-check, web reader
├── knowledge/      # zh-TW learning docs, requirements docs, writing, planning unknowns, working to a professional standard
├── productivity/   # Daily tools: Markdown to HTML, translation, weather, preview links, verify skills
├── app/            # app-*-fix sweeps: find, fix what is proven safe, list the rest
├── 3d/             # 3D work: make a scene, game or video; model an anime character; pose one from words or a picture; animate a walk and jog; add chest physics; plant a scene; fix a mesh against reference video or pictures
└── matt/           # Workflows built on Matt Pocock's skills
```

### Bible &nbsp;·&nbsp; `skills/bible/`

| Skill | Description |
|-------|-------------|
| [bible-buddy](skills/bible/bible-buddy/SKILL.md) | First-century Hebrew scripture interpretation from Yeshua's Jewish perspective |
| [bible-fact-check](skills/bible/bible-fact-check/SKILL.md) | 10-point quality checklist for biblical content review |
| [bible-bread](skills/bible/bible-bread/SKILL.md) | Daily devotional / QT guide with first-century Jewish pedagogy for mainstream Christians (requires bible-buddy) |
| [bible-buddy-web](skills/bible/bible-buddy-web/SKILL.md) | Prototype local web reader — passage on screen, ELI5 notes on the words, agent verification (requires bible-buddy) |

### Knowledge &nbsp;·&nbsp; `skills/knowledge/`

| Skill | Description |
|-------|-------------|
| [learn-tw](skills/knowledge/learn-tw/SKILL.md) | Generate personalized learning docs in Taiwan Traditional Chinese |
| [prd-tw](skills/knowledge/prd-tw/SKILL.md) | Help non-technical stakeholders write clear requirements documents in Taiwan Traditional Chinese |
| [humanizer-zh-tw](skills/knowledge/humanizer-zh-tw/SKILL.md) | Remove AI-generated traces from Chinese text |
| [know-your-unknowns](skills/knowledge/know-your-unknowns/SKILL.md) | Surface unknowns as interactive HTML artifacts — 11 techniques for before, during, and after implementation |
| [aim](skills/knowledge/aim/SKILL.md) | Rewrite a task prompt to aim higher in altitude, depth and range — returns the prompt, does not run it |
| [judgment-calls](skills/knowledge/judgment-calls/SKILL.md) | Build a task while logging every judgment call (the taste and design decisions the prompt left open), then list each with the options passed over and why |
| [showpiece](skills/knowledge/showpiece/SKILL.md) | Make a web page, voice-over, video, deck or anything else people see, hear or use in one long unattended run: references first, a rough version end to end, then rounds of checking it the way its audience will and fixing the worst, with a fresh critic before the last pass |
| [unasked-rules](skills/knowledge/unasked-rules/SKILL.md) | Search local agent session history, read-only, for every time a model put its own morals, rules or mission into the work unasked, with the quote, exact model, date, session and whether it is still live in a repo |

### Productivity &nbsp;·&nbsp; `skills/productivity/`

| Skill | Description |
|-------|-------------|
| [markdown-to-html](skills/productivity/markdown-to-html/SKILL.md) | Convert any Markdown file into a styled, readable HTML page for long-form Traditional Chinese reading |
| [babel](skills/productivity/babel/SKILL.md) | Translate Claude's previous response via an external CLI model (codex / agy / claude) in a forked context |
| [share-preview](skills/productivity/share-preview/SKILL.md) | Hand over a checked link to a page served on this computer: a Tailscale `*.ts.net` link for your own devices, or a Cloudflare Quick Tunnel link only listed emails can open |
| [weather-hint-tw](skills/productivity/weather-hint-tw/SKILL.md) | Friendly weather reminders with outfit advice, auto IP detection |
| [repo-verify-skill](skills/productivity/repo-verify-skill/SKILL.md) | Build, tune or take stock of a repo's verify skill: the smoke test an agent runs to prove a change works end to end, done only once it passes on the current commit and fails on a deliberately broken copy |
| [repo-design-guard](skills/productivity/repo-design-guard/SKILL.md) | Make agents follow a repo's design system: a `DESIGN.md` with the token roles, machine checks that fail on misuse, and a review skill that scores a screen against the rules |

### App &nbsp;·&nbsp; `skills/app/`

| Skill | Description |
|-------|-------------|
| [app-fresh-fix](skills/app/app-fresh-fix/SKILL.md) | Whole-project sweep after a new model release: fix what is proven broken, inconsistent, inefficient or unneeded; list the rest |
| [app-state-fix](skills/app/app-state-fix/SKILL.md) | Find implicit state machines, make the safe ones explicit without behavior change, list impossible states for review |
| [app-game-state-fix](skills/app/app-game-state-fix/SKILL.md) | Find implicit state machines in a game codebase, pin behavior with deterministic input replays, make the safe ones explicit without changing a frame, list glitch states for review |
| [app-device-fix](skills/app/app-device-fix/SKILL.md) | Browser sweep across widths, touch and throttled 3G; fix what breaks with before/after screenshots |
| [app-dare-fix](skills/app/app-dare-fix/SKILL.md) | Run the five-line "delusional" /goal on a codebase as ordered phases (rethink, hunt bugs, delete half, 100x faster, refine), each with its judge committed first and every earlier judge kept green |
| [app-entropy-fix](skills/app/app-entropy-fix/SKILL.md) | Long-running architecture entropy reduction: converge on the day-one shape in rounds, each migrating every caller, deleting the old code and adding a regression guard |
| [app-surface-fix](skills/app/app-surface-fix/SKILL.md) | Find implicit attack surfaces, declare them in one inventory guarded by a test without behavior change, list exposures for review with a local repro |
| [app-docker-cache-fix](skills/app/app-docker-cache-fix/SKILL.md) | Find what invalidates the Docker build cache, measure which instructions re-run per small change, reorder the safe ones with an equivalent image, list the rest for review |
| [app-ablation-fix](skills/app/app-ablation-fix/SKILL.md) | Turn agent-facing text into lints, tests and hooks that went red first, delete what restates the code, keep the rest only if a blinded ablation eval shows it helps |
| [app-test-fix](skills/app/app-test-fix/SKILL.md) | Rewrite one area's tests from a list of what they protect, on lint rules that ban slow and flaky patterns, and keep the rewrite only if it is faster and every planted bug the old tests caught is still caught or explained |
| [app-slim-fix](skills/app/app-slim-fix/SKILL.md) | Cut lines and branches 2-4x without behavior change: question every abstraction, let strict types and discriminated unions remove branches, lock it with lint rules |
| [app-unwaterfall-fix](skills/app/app-unwaterfall-fix/SKILL.md) | Make independent awaits on hot paths concurrent, pinned by tests; list unsure or ordering-sensitive ones for review |
| [app-shift-fix](skills/app/app-shift-fix/SKILL.md) | Record every layout shift on a slow, uncached load and after interaction; fix the cause, with a before/after video per fix |
| [app-skeleton-fix](skills/app/app-skeleton-fix/SKILL.md) | Measure the loaded UI in its different states, then size every skeleton to it and prove the boxes match |
| [app-keyboard-fix](skills/app/app-keyboard-fix/SKILL.md) | Walk every screen, menu, modal and form with the keyboard only; fix lost, trapped, skipped and invisible focus with real elements |
| [app-words-fix](skills/app/app-words-fix/SKILL.md) | Cut taglines, helper text and secondary labels; where a screen needed them, fix the layout instead |
| [app-ui-polish-fix](skills/app/app-ui-polish-fix/SKILL.md) | Polish an app's interface: fix the signs that make it look AI-generated, such as glows, emoji icons, stacked modals, invented numbers and a badge on every row; count each before and after |
| [app-slop-fix](skills/app/app-slop-fix/SKILL.md) | Remove the 75% of a UI that is agent slop: name each screen's job, rebuild it from what serves that job, report the measured share removed |
| [app-scale-fix](skills/app/app-scale-fix/SKILL.md) | List the 5 biggest hierarchy and density problems, then rebuild every page on one spacing scale, one type scale and max 5 color tokens |
| [app-hindsight-fix](skills/app/app-hindsight-fix/SKILL.md) | Read the last week of bugfixes, find the decisions that would make them impossible, add the guards that are safe today and list the rest |
| [app-guardrail-fix](skills/app/app-guardrail-fix/SKILL.md) | Put past bugs back, add the CI checks (types, lint rules, then tests) that go red on them, and score the checks on recent bugs they were not written from |
| [app-10x-fix](skills/app/app-10x-fix/SKILL.md) | Hunt for the 10x runtime improvement nobody can find, keep only what a benchmark with identical output proves, report the ratio reached |
| [app-bundle-fix](skills/app/app-bundle-fix/SKILL.md) | Measure gzipped initial JS and LCP on a production build, lazy-load what first paint does not need, prefetch it on hover, show a before/after table |
| [app-font-fix](skills/app/app-font-fix/SKILL.md) | Cut web fonts to what the site uses, split them into a preloaded core and an on-demand rest, and prove with pixel diffs that nothing looks different |
| [app-typography-fix](skills/app/app-typography-fix/SKILL.md) | Measure how every text block is set (heading space, line length, line height, tracking, breaks, mixed Chinese and Latin), fix the shared styles, and prove no word changed |
| [app-geometry-fix](skills/app/app-geometry-fix/SKILL.md) | Find where the drawing disagrees with its own numbers (list columns, chart peaks, nested corners, map framing, card rows, time axes, ring gaps, portraits, QR margins, spin centers) and set the value the arithmetic gives |
| [app-verifiable-fix](skills/app/app-verifiable-fix/SKILL.md) | Make one change fully verifiable: a claim list, a check per claim that went red without the change, and a run the way its user meets it |
| [app-simple-fix](skills/app/app-simple-fix/SKILL.md) | Ask "could this be simpler?" of the change just made, swap in the simplest version that keeps every requirement, repeat until nothing is left |
| [app-delusional-fix](skills/app/app-delusional-fix/SKILL.md) | Run one of four "delusional" targets (100x faster, half the code deleted, every fixed bug a property test, every implicit invariant proved or broken) with its judge committed first |
| [app-sdlc-fix](skills/app/app-sdlc-fix/SKILL.md) | Audit how ready a repo is for coding agents to ship unattended (code they copy, self-verification, formal targets, agent rules, one feedback loop), then rank the 3 to 5 tasks to do first and wait for approval |

### 3D &nbsp;·&nbsp; `skills/3d/`

| Skill | Description |
|-------|-------------|
| [3d-anime-character](skills/3d/3d-anime-character/SKILL.md) | Model an anime character in locked passes (proportions, face, hair clumps, outfit pieces), comparing the outline from fixed cameras after each one |
| [3d-anime-fit](skills/3d/3d-anime-fit/SKILL.md) | Fit a ready-made base mesh to a character sheet: face solved from points on the drawing, body by ratios, outlines corrected by hand, then outfit, hair and cel shading one checked layer at a time |
| [3d-chest-physics](skills/3d/3d-chest-physics/SKILL.md) | Give an adult 3D character believable chest movement: springs tuned per garment to a finite element study, baked or matched to an engine's spring bones, and checked on the deformed mesh |
| [3d-concept-character](skills/3d/3d-concept-character/SKILL.md) | Build a 3D character that matches its concept art: eight A-pose views, the same grid over every drawing and render, and rounds of correction until the landmarks line up in all eight |
| [3d-face-fix](skills/3d/3d-face-fix/SKILL.md) | Fix a 3D character's face against its drawings: outlines and eyes laid over each other as lines, the gap measured at even heights, and the mesh moved by those numbers in front, 3/4 and side views |
| [3d-foot-fix](skills/3d/3d-foot-fix/SKILL.md) | Repair a recorded dance or motion capture clip whose feet float or slide: find when each foot carries weight, pin the part of the sole that touches, and let the pelvis take the error both feet share |
| [3d-gouache-tree](skills/3d/3d-gouache-tree/SKILL.md) | Make a 3D tree look painted in gouache: three or four flat colors given to leaf clusters by light and depth, a shadow cast by a hidden mesh, real leaves up close and cards that lean toward the camera further away |
| [3d-head-build](skills/3d/3d-head-build/SKILL.md) | Build an anime head from one illustration: a hairless version turning 360° on video, six frames of it to match by outline and landmarks, then the same pose as the illustration to check it is still the same face |
| [3d-head-fix](skills/3d/3d-head-fix/SKILL.md) | Fix the shape of a 3D head model using a video of that head turning 360°, keeping only changes that held-out frames prove better |
| [3d-helper-bones](skills/3d/3d-helper-bones/SKILL.md) | Keep forearms, elbows, shoulders, knees and fingers thick when they twist or bend: extra bones at each joint that turn part of the way, the skin's own weights shared out among them, and every joint measured and rendered before and after |
| [3d-joint-fix](skills/3d/3d-joint-fix/SKILL.md) | Fix knees, elbows and fingers that fold like a garden hose: remove the code that keeps skin from touching, repaint the weights narrow inside the bend and wide outside, add a bone that turns half as far, and check the deformed mesh before and after export |
| [3d-leaf-light](skills/3d/3d-leaf-light/SKILL.md) | Light a 3D tree in real time so its leaves shadow each other and let sunlight through, deeper in color the more leaves the light has crossed, then add a few filters measured from reference images |
| [3d-opencv-fix](skills/3d/3d-opencv-fix/SKILL.md) | Fix any 3D model against its reference pictures with OpenCV as the ruler: solve the camera behind each picture, measure outlines, misplaced parts, symmetry and shading by script, look at one sheet per round, and keep some angles aside for the final check |
| [3d-plants](skills/3d/3d-plants/SKILL.md) | Plant a 3D scene by ecotope: map where sun and rain reach, where roots can hold and where people tread, then let each overlap decide what grows, so every plant and bare spot has a reason |
| [3d-pose](skills/3d/3d-pose/SKILL.md) | Put a rigged character into a still pose asked for in words or shown in a picture: find and adjust it on Karada Pose, a free doll with human joint limits, turn the character's own bones the same way, and check limbs, feet and sleeves by numbers and side by side |
| [3d-showpiece](skills/3d/3d-showpiece/SKILL.md) | Make a 3D game, scene or video in one long unattended run: references first, a rough version end to end, then rounds of looking at its own frames and fixing the worst, with a fresh critic before the last pass |
| [3d-sport-motion](skills/3d/3d-sport-motion/SKILL.md) | Give a rigged 3D character a sport move or repair one: write down from real sources what it must look like, build it from the contacts up, and send it through numbers, pictures and an examiner who didn't build it |
| [3d-sweater-off](skills/3d/3d-sweater-off/SKILL.md) | Animate a character taking off a sweater worn over its clothes: a cloth simulation with elastic collar, cuffs and hem, hands that grip and let go, and a check that every opening came off over the head or hand instead of through the body |
| [3d-tiptoe-fix](skills/3d/3d-tiptoe-fix/SKILL.md) | Fix the shape of bare feet on tiptoe or with pointed toes: the skin settles like elastic flesh over the bones, the difference is kept as shape keys that follow the ankle and toe angles, and every pose is measured and rendered before and after |
| [3d-walk-run](skills/3d/3d-walk-run/SKILL.md) | Give a rigged 3D character a walk, a jog and the change between them: plant the feet first, solve the pelvis and knees from them, and check every frame by joint coordinates |

### Matt &nbsp;·&nbsp; `skills/matt/`

| Skill | Description |
|-------|-------------|
| [improve-loop](skills/matt/improve-loop/SKILL.md) | Autonomous-safe architecture deepening loop: one behavior-preserving change per run, test-first on a `wt` branch, never merges |

See each skill's `SKILL.md` for details.

## Installation

```bash
# Install globally (recommended)
npx skills add lancetw/skills -g

# Install a specific skill only
npx skills add lancetw/skills -g -s learn-tw

# Install to current project only
npx skills add lancetw/skills

# Browse available skills
npx skills add lancetw/skills -l
```

## Management

```bash
npx skills ls -g           # List installed skills
npx skills check           # Check for updates
npx skills update          # Update all skills
npx skills remove -g learn-tw  # Remove a skill
```

## Development

Read [docs/skill-design.md](docs/skill-design.md) before changing a skill. Once per clone:

```bash
pre-commit install   # ruff, bandit, shellcheck, conventional commits, manifest sync; tests on push
./scripts/test-skills.sh
```

`.claude-plugin/plugin.json` groups the skills under one "Lancetw Skills" heading in the `npx skills add` menu. It is generated: after adding, moving or removing a skill, run `./scripts/gen-plugin-manifest.sh` and commit the result.

### Upgrading from the flat layout

Skills moved from `<name>/` to `skills/<category>/<name>/`. If you installed before the move, `npx skills update` reports your skills as "deleted upstream" and skips them; re-add them once:

```bash
npx skills add lancetw/skills -g -s <name>
```

## License

MIT
