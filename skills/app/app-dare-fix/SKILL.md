---
name: app-dare-fix
description: Run the five-line "delusional" /goal on a codebase (100x faster, half the code deleted, every edge case and logic bug found, the whole technical solution re-derived as if time were unlimited, top-tier engineering standard) as one ordered run in which each goal has a judge committed before its first change, and every earlier judge stays green. Reports measured results against the baseline, never a target it did not reach.
disable-model-invocation: true
argument-hint: "[path, default: current project] [max steps, default 30]"
---

# App Dare Fix

Target: the path in `$ARGUMENTS`, or the current project root. Budget: the number in `$ARGUMENTS`, or 30 steps for the whole run.

Adapted from @noah_z_zhang, who credits @poteto: <https://x.com/noah_z_zhang/status/2128602340743909548>

> /goal
> 1. Improve the performance of this code by 100x
> 2. Delete half of the code while keeping all functionality
> 3. Find all potential edge cases and logic bugs
> 4. Assume you have unlimited time and re-evaluate the entire technical solution
> 5. Refine this project to the standard of a top-tier engineer

An absurd target forces a different method; a tame one gets tuning. Stacked in one prompt, the five goals fight: speed adds code that deletion removes, deletion drops the code a bug hunt needs. So they run as phases in an order where each one's tests guard the next, and a goal counts as met only by its judge.

## Phases

| # | Phase (goal) | Metric and dared target | Judge | Cheat it blocks |
|---|--------------|-------------------------|-------|-----------------|
| 0 | Judge | — | characterization tests of the documented surface; a fixed input corpus with its outputs snapshotted; a benchmark that exits non-zero when its output differs from the snapshot | — |
| 1 | Rethink (4) | the solution you would build today from the requirements alone | none of its own: written down, then each move it proposes is judged in its phase | a rewrite with no measured gain |
| 2 | Hunt (3) | findings with a replay test; every edge case and logic bug | each finding is a test red on HEAD, replayable from one command | listing cases no test exercises |
| 3 | Subtraction (2) | product lines, dependencies or steps; half gone | full suite and benchmark green; `git diff --shortstat <judge commit> -- <product paths>` (tests and bench excluded) | deleting or weakening tests; a diff that adds more than it removes |
| 4 | Magnitude (1) | one named metric; 100x | the benchmark, A/B against the judge commit | caching the benchmark input; dropping work the output needs |
| 5 | Refine (5) | failing checks and dead code; zero | the repo's own lint, type check and test commands, green with no new suppression | "cleanup" no check asks for |

Why this order: Hunt's tests guard deletion; deletion leaves less to speed up; Refine runs last on the final shape. Goal 5 has no judge of its own, so it means the union of every judge above plus the repo's checks; anything only a reviewer could judge (naming, intent) goes to the report, not into code.

**Documented surface**: what the README, docs, CLI help or routes promise users, plus a declared export list (`__all__`, `exports` in `package.json`, a public index file). A name that is merely importable is not on it. Phase 0 characterizes it on inputs the docs cover; everything behind it is free to delete or rewrite, and inputs the docs leave open belong to Hunt. Removing or renaming a name on the surface is a pending decision, never a step; so is deleting code an existing test pins, since that test goes with it.

## Setup

1. **Isolate.** `wt list` first: an existing `dare-fix` branch is a run to resume. Otherwise `wt switch --create dare-fix --no-cd -y` (no `wt` → `git worktree add`) and work in the path it prints. Reproduce the setup the worktree lacks instead of working in the main tree.
2. **State file.** `mkdir -p "$(git rev-parse --path-format=absolute --git-common-dir)/dare-fix"` and keep `PROGRESS.md` there: outside the commits, shared by every worktree, survives a new session. Its first line is `phase: <n> <name>`; below it the baseline and judge command of every phase, the rethink list, the step log and the pending decisions. A run that finds it resumes at that phase.
3. **Phase 0, judge first.** Name the Magnitude metric: the hot command a user waits on. Write the characterization tests, corpus snapshot and benchmark, passing the repo's lint, and run them on the unchanged code. Record the baseline with that benchmark (median and interquartile range of at least 11 runs), process startup measured alone as a candidate floor, product line and dependency counts, and other walls the baseline shows (a network round trip, an I/O bound). Commit the judge alone before any other change. Then break a copy in a temporary directory (one mutated line the judge should catch), watch the judge go red, and trash the copy. A judge that stays green is circular: fix it before phase 1.
   Done when the judge commit exists, passes on the unchanged code and went red on the broken copy.
4. **Phase 1, rethink.** Re-derive the solution from the requirements as if nothing were built: data shapes, algorithms, layers, dependencies. Write it in the state file with the gap to the current code, each gap a candidate move tagged with its phase (2, 3 or 4) and expected effect. No code changes in this phase.

## Step

Phases 2 to 5 run in closed steps; setup and phases 0 and 1 cost none. Each phase gets a quarter of the budget, rounded down; steps a phase leaves unspent carry to the next, and the budget is a hard cap. Every step counts, kept or reverted.

1. **Evidence.** Pick the next move from an instrument or the rethink list, never a hunch. Hunt: boundaries (empty, one, maximum, malformed, unicode, duplicate), error and timeout paths, concurrency and ordering, round trips, and the paths the corpus never reaches (the repo's coverage tool if it has one; otherwise say so and probe by hand). Subtraction: the deletion test on each module or layer, then `rg -F` every caller across code, strings, config and routes. Magnitude: the profile's top frame; a new algorithm or a deleted layer over tuning.
2. **Classify** before changing anything. A pending decision, logged and skipped, when the move changes the documented surface or observable behavior, persisted data or schemas, security, or needs a product call. Hunt fixes a bug only when a doc, a docstring or comment at the code, or an existing test states the intended result; any other finding, crashes included, keeps its test in the framework's strict expected-failure form (`pytest.mark.xfail(strict=True)`, `test.failing`) and becomes a pending decision.
3. **Change** the smallest thing that moves the phase's metric. Keep every caller working: migrate them, never leave old and new side by side; an alias kept only to spare a caller is a pending decision.
4. **Judge.** Run this phase's judge and every earlier phase's. Kept only when all pass and the metric moved: Magnitude only when, in one session with at least 11 interleaved runs of each, the step's upper quartile beats its parent's lower quartile; the reported ratio is against a checkout of the judge commit, measured the same way. Otherwise revert the step and log why.
5. **Record** one commit per kept step, staged by path, and the step line in the state file: phase, move, metric before → after, judge result.
6. **Print** the result block, then take the next step without asking.

A phase ends with one status: **target-met** (the judge shows the target), **floor** (a measured wall below which the target is impossible, see Floor), **budget** (its share spent), or **no-safe-work** (every remaining move is a pending decision, or the instrument shows none). Then the next phase starts. Refine starts by re-running the deletion test, so code the Magnitude phase left dead is deleted there.

## Floor

Prove a wall instead of faking the target: the profile showing the rest is I/O, a lower bound (one network round trip, process startup measured alone), the test that goes red without the code that remains. A verified 8x beats a claimed 100x; a speedup without its A/B command is not reported.

## Never

- Merge, push or open a PR. The branch is the hand-off.
- Edit, delete or weaken a test or judge check to make it pass. Judge changes only add coverage, each named in the report.
- Add a suppression to get green: `eslint-disable`, `@ts-ignore`, `# type: ignore`, `noqa`, a skip, a non-strict expected failure, or a branch on the test environment in production code.
- Add features: every phase keeps the behavior the judge recorded.

## Stop

After phase 5, or when the whole budget is spent: run every judge once more from a clean checkout of the branch, write the Report, then print the final result block as the run's last lines.

## Result block

Print as chat text, not only into a file or tool output, after every step from phase 2 on, at every phase change, and last. A `/goal` evaluator sees only the transcript, so the stop signal must be printed, and only the final block says `done`:

```
DARE-FIX RESULT
- phase: <n> <name> (running | target-met | floor | budget | no-safe-work)
- metric: <phase metric>  baseline <value>  target <value>  now <value> (<measured ratio>)
- step: <used>/<budget>  did: <move> (<commit>)  |  reverted: <move>  |  none
- judges: <pass|fail> (phases 0..<n>)
- pending decisions: <count> (in PROGRESS.md)
- status: continuing | done
```

## Report

**Pending decisions** first (each with evidence, its replay test and the decision needed), then per phase **result** (baseline → now with the judge command, floor evidence where it stopped), **done** (steps with commits), **judge changes** (added coverage, each with why), **review notes** (goal 5 items no check covers), **left** (rethink moves not tried, best first), and the hand-off: branch, worktree path, and `git log --oneline <base>..dare-fix` to review it.
