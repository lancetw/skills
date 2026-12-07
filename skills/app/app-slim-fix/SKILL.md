---
name: app-slim-fix
description: Cut a codebase's lines and branches 2-4x without changing behavior. Questions every big abstraction first, then uses strict types and discriminated unions to make whole branches impossible, and locks the result with lint rules looked up for the stack. One fixed counter measures lines and branches per unit, before and after.
disable-model-invocation: true
argument-hint: "[path, default: current project]"
---

# App Slim Fix

Target: the path in `$ARGUMENTS`, or the current project root, minus vendored, generated and test code.

Adapted from @knowixbuilds, who credits @gabriel1: <https://x.com/knowixbuilds/status/2129684681549287833>

> Question every single big picture abstraction, and ruthlessly cut the number of branches and LOC by 2-4x. Have extreme simplicity, strictly typed code, discriminated unions, and look up AI linting rules.

Tidying functions one by one never reaches 2x. Only removing whole ideas does, so start from the abstractions. 2-4x is the aim; the ratio reported is the one measured.

## 1. Baseline

1. **Isolate.** `wt switch --create refactor/slim` (no `wt` → `git worktree add`). Reproduce the setup the worktree lacks.
2. **Units.** Split the target into the modules, packages or features a maintainer would name.
3. **Behavior judge.** Run the project's test, type and lint commands. In a scratch copy, break one behavior per unit and watch the tests go red. A unit that stays green gets characterization tests through its public interface, committed before any cut. No way to test it → the unit goes to **For review** uncut.
4. **Counter.** Pick one command that counts, per unit on formatted code, **lines** (not blank, not comment) and **branches**: every `if`, loop, `case`, `catch`, ternary, `&&`, `||`, `??`, `?.` and the language's equivalents. Use the project's own tool if it has one, else one that parses the code (`ast-grep` over those node kinds). It also reports the **worst function**, the one with the most branches. Prove it on a small file whose counts you know. The counter, its scope and the formatter settings stay fixed from here.

Done when every unit has a line count, a branch count and a judge that went red, or is listed for review, and the worst function's count is recorded.

**These are not cuts**, whatever the counter says:

- deleted or weakened tests
- stripped comments, joined lines, shorter names
- code moved out of scope: into a new dependency, a generated file, config or a string
- an `if` rewritten in syntax the counter misses
- removed error handling that prevents data loss, validation of outside input, security checks or accessibility

## 2. Question every abstraction

List them all before editing any: layers, services, base classes, wrappers, adapters, factories, stores, event buses, generics, flags and options. For each, find the real callers and implementations (`rg -F` across code, strings, config, routes) and give a verdict:

- **Delete**: one implementation, a pass-through, or a case no caller uses. Its useful lines move into the caller.
- **Merge**: two that do one job.
- **Retype**: its branches guard states a better type would make impossible.
- **Keep**: name the callers that would grow if it went.

Then look up the stack's current strict-type and lint rules, from the linter's and type checker's own docs rather than memory, in three families:

- **Strict types**: no untyped values, unchecked casts or unchecked indexing.
- **Dead branches**: conditions the types already decide, and matches that miss a case. In TypeScript: `@typescript-eslint/no-unnecessary-condition` and `@typescript-eslint/switch-exhaustiveness-check`.
- **Size caps**: complexity, nesting depth, function length.

Run those the installed tools support, without saving the config. Each hit is a lead for the list. Plugins sold as catching AI-written code are a source of ideas; installing one is the user's call.

Done when every abstraction has a verdict with its evidence, and the list is ordered by the lines and branches each would remove.

## 3. Cut

One abstraction per commit, largest first; one that others rest on waits for them. Reach for the first move that works:

1. **Remove the idea.** Migrate every caller, delete the old code. The two never coexist past the commit.
2. **Make the branch impossible.** Parse outside input once, at the edge, into a strict type; replace flags and optional fields that must agree with a discriminated union (or the language's sealed type or enum with data); match it exhaustively with no catch-all. Then delete the checks the type rules out. A check is ruled out only when every way in is typed: JSON, database rows, env vars, casts and untyped callers are parsed first.
3. **Use what is there**: the standard library, the platform, an installed dependency.

After each cut, run the judge and the counter. Keep it when the judge is green, one of the target's two totals fell, the other did not rise, and the worst function is no worse than at baseline. Code inlined into a caller that grows past that becomes a plain function with a name. A cut that still fails is reverted, with the reason noted.

List under **For review** instead of cutting: anything that changes observable behavior, a public API, persisted data or security, and any flag combination that should be impossible but can be reached today.

Done when every verdict is cut, reverted with a reason, or listed for review. Reaching 2x early is no reason to stop.

## 4. Lock

Turn on the rules from step 2 in the linter and type checker the project already runs. A type or dead-branch rule earns its place when it fails on the code before the cuts and passes after. A size cap is set at the worst value left or the linter's default, whichever is higher. Fix violations instead of suppressing them. No linter → list the rules for review.

## 5. Report

| Unit | Lines before → after | Branches before → after |
|------|----------------------|-------------------------|
| one row per unit | | |
| **Total** | **with ratio** | **with ratio** |
| Worst function | | one before → after |

- **For review**: largest cut first, each with its evidence and the decision needed.
- **Cut**: one line per commit: the abstraction, its verdict, what replaced it.
- **Locked**: the rules turned on.
- **Below 2x?** Name the units that hold it up and what their remaining code earns. A measured 1.3x beats a claimed 2x.
- **Skipped**: units not read, and why.

Leave the branch unmerged and unpushed: it is the hand-off.
