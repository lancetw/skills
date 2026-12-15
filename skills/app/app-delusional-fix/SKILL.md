---
name: app-delusional-fix
description: Run a "delusional" target on a codebase instead of only writing it down. Pushes one axis an order of magnitude past the tame ceiling (100x faster, half the code deleted, every past bug as a property test, every implicit invariant proved or broken), with the invariant and the judge committed before the first change, and keeps going until the judge passes or a measured wall stops it. Reports the measured result against the baseline, never the target it did not reach.
disable-model-invocation: true
argument-hint: "[magnitude|subtraction|sweep|proof, or a task in words] [path, default: current project] [max steps, default 20]"
---

# App Delusional Fix

Target: the path in `$ARGUMENTS`, or the current project root. Mode: the mode or task in `$ARGUMENTS`. Budget: the number in `$ARGUMENTS`, or 20 steps.

Adapted from @poteto: <https://x.com/poteto/status/2126754224843473374>, as collected in <https://aiforui.dev/prompts>

> make this 100x faster
> delete half the codebase without breaking anything
> turn every bug we've ever fixed into a property test
> find all implicit invariants, formally prove them or find counterexamples

A tame target gets tuning; an absurd one forces a different method. The absurd target is safe only with a judge attached, fixed before work starts.

## Modes

| Mode | Dared target | Judge | Cheat the invariant blocks | Method |
|------|--------------|-------|----------------------------|--------|
| Magnitude | 100x on one named metric | benchmark against the baseline, outputs identical on a fixed corpus | caching the benchmark input, dropping work the output needs | profile first; attack the largest share; a new algorithm or a deleted layer over tuning |
| Subtraction | half the code, dependencies or steps gone | the full test suite and outputs identical on a fixed corpus | deleting or weakening tests | deletion test on each module or layer; `rg -F` every caller across code, strings, config, routes, other skills |
| Sweep | every bug ever fixed has a property test | each test red on the fix commit's parent, green on HEAD | properties that pass on both sides; a property that only replays the one reported input | walk `git log` newest first and tell a fix by its diff, not its subject; reproduce each on its parent, name the rule the bug broke, then generate inputs against that rule, with the time zone, locale and clock it depends on pinned. A bug with no input to vary gets an example test, named as such in the report |
| Proof | every implicit invariant proved or broken | **proved**: the type checker, an exhaustive check over a finite domain, or a solver or model checker. **Tested, not proved**: a property or fuzz test with a fixed seed and a stated input count. Each counterexample replays from one command | listing only trivially true invariants | write the invariants down first: totality, ordering, round trips, agreement between duplicates |

## Setup

1. **Isolate.** `wt switch --create delusional-fix/<mode>` (no `wt` → `git worktree add`). Reproduce the setup the worktree lacks instead of working in the main tree.
2. **State file.** `mkdir -p "$(git rev-parse --path-format=absolute --git-common-dir)/delusional-fix"` and keep `PROGRESS.md` there: outside the commit, shared by every worktree, survives a new session. It holds the mode, baseline, target, invariant, judge command, the step log and the pending decisions. A run that finds it resumes from it.
3. **Mode.** Taken from `$ARGUMENTS`. None given → measure the cheap baseline of all four (benchmark or timing of the hot command, line and dependency count, fix-commit count against test count, invariants already tested), pick the mode whose tame ceiling sits furthest below its dared target, and write why in the state file.
4. **Baseline.** Measure with the exact command the judge will use: same inputs, same cache state, cold and warm reported apart. Record walls the baseline already shows (process startup, a network round trip, an I/O bound) as candidate floor.
   Done when the baseline is a number or a count with its command in the state file.
5. **Judge first.** Write the judge (benchmark script, corpus snapshot, replay harness, fix-commit list) and the invariant check, run them on the unchanged code, and commit them alone before any other change. No usable tests for the code in scope → this commit adds characterization tests through its public interface. From here on the judge changes only to add coverage, and each such change is named in the report.
   Then break a copy outside the worktree (one mutated line the judge should catch; Sweep: one vacuous test that passes on both sides) and watch the judge go red. A judge that stays green is circular: fix it before the first step.
   Done when the judge commit exists, passes on the unchanged code (Sweep: its harness runs and reports every fix as missing, a test name that matches nothing included; the tests come in steps), and went red on the broken copy.

## Step

Each step is one closed loop.

1. **Evidence.** Pick the next move from an instrument, not a hunch: the profile's top frame, the module the deletion test removes, the next fix commit, the next unchecked invariant.
2. **Change** the smallest thing that moves the metric. Magnitude and Subtraction keep every caller working: migrate them, never leave old and new side by side.
3. **Judge.** Run the judge and the invariant check. Kept only when both pass and the metric moved (Sweep and Proof: one more test that goes red on the old shape). Otherwise revert the step and log why.
4. **Classify.** Pending decision, logged and skipped, when the move changes observable behavior, public API, persisted data or schemas, security, or needs a product call. Sweep and Proof: a new bug or counterexample is a pending decision unless a doc, a docstring or comment at the code, or an existing test already states the invariant; keep its replay test in the framework's expected-failure form (`pytest.mark.xfail(strict=True)`, `test.failing`) so the suite stays green.
5. **Record** one commit per kept step, staged by path, and the step line in the state file: move, metric before → after, judge result.
6. **Print** the result block, then take the next step without asking.

## Floor

Stop at a wall and prove it instead of faking the target: the profile showing the rest is I/O, a lower bound (one network round trip, process startup measured alone), the test that goes red without the code that remains, the fix commit that has no assertable behavior. A fix commit that changed only docs or prose, or whose behavior no test can assert, is logged as a floor entry with its reason: not a step, and no test that reads the doc text. A verified 8x beats a claimed 100x.

## Never

- Merge, push or open a PR. The branch is the hand-off.
- Edit, delete or weaken a test or judge check to make it pass.
- Add features or widen scope: one axis.

## Stop

Stop when the target is met by the judge, the floor is proven, the step budget is spent, or no remaining move is safe.

## Result block

Print after every step and as the last lines of the run. A `/goal` evaluator sees only the transcript, so the stop signal must be printed:

```
DELUSIONAL-FIX RESULT
- mode: <mode>  baseline: <value>  target: <value>  now: <value> (<measured ratio>)
- step: <n>/<budget>  did: <move> (<commit>)  |  reverted: <move>  |  none
- judge: <pass|fail>  invariant: <pass|fail>
- pending decisions: <count> (in PROGRESS.md)
- status: continuing | target-met | floor | budget | no-safe-work
```

## Report

At stop: **pending decisions** first (each with evidence and the decision needed), then **result** (baseline → now, measured with the judge command, and the floor evidence if it stopped there), **done** (steps with commits), **judge changes** (each one and why), **left** (moves not tried, best first), and the branch with its next command.