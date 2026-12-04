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

| # | Phase (goal) | Dared target | Judge | Cheat it blocks |
|---|--------------|--------------|-------|-----------------|
| 0 | Judge | — | characterization tests through the public interface; a fixed input corpus with its outputs snapshotted; the benchmark command | — |
| 1 | Rethink (4) | the solution you would build today from the requirements alone | none of its own: written down, then each move it proposes is judged in phases 3 and 4 | a rewrite with no measured gain |
| 2 | Hunt (3) | every edge case and logic bug found | each finding is a test red on HEAD, replayable from one command | listing cases no test exercises |
| 3 | Subtraction (2) | half the code, dependencies or steps gone | full suite and corpus outputs identical; net lines from `git diff --shortstat <baseline>` | deleting or weakening tests; a diff that adds more than it removes |
| 4 | Magnitude (1) | 100x on one named metric | the benchmark against the baseline, corpus outputs identical | caching the benchmark input; dropping work the output needs |
| 5 | Refine (5) | top-tier standard | the repo's own lint, type check and test commands, green with no new suppression | "cleanup" no check asks for |

Why this order: Hunt's tests guard deletion; deletion leaves less to speed up; Refine runs last on the final shape. Goal 5 has no judge of its own, so it means the union of every judge above plus the repo's checks; anything only a reviewer could judge (naming, intent) goes to the report, not into code.

## Setup

1. **Isolate.** `wt switch --create dare-fix` (no `wt` → `git worktree add`). Reproduce the setup the worktree lacks instead of working in the main tree.
2. **State file.** Keep `$(git rev-parse --git-common-dir)/dare-fix/PROGRESS.md`: outside the commits, shared by every worktree, survives a new session. It holds the current phase, the baseline and judge command of every phase, the step log and the pending decisions. A run that finds it resumes at its phase.
3. **Baseline.** Measure with the exact commands the judges will use: same inputs, same cache state, cold and warm reported apart. Record the metric Magnitude will chase (the hot command a user waits on; name it), line and dependency counts, and walls the baseline already shows (process startup, a network round trip, an I/O bound) as candidate floor.
4. **Phase 0, judge first.** Write the characterization tests, corpus snapshot and benchmark, run them on the unchanged code, and commit them alone before any other change. Then break a copy outside the worktree (one mutated line the judge should catch) and watch it go red. A judge that stays green is circular: fix it before phase 1.
   Done when the judge commit exists, passes on the unchanged code and went red on the broken copy.
5. **Phase 1, rethink.** Re-derive the solution from the requirements as if nothing were built: data shapes, algorithms, layers, dependencies. Write it in the state file with the gap to the current code, each gap a candidate move tagged for phase 3 or 4 with its expected effect. No code changes in this phase.

## Step

Phases 2 to 5 run in closed steps. The budget is shared; each phase gets a quarter of it, and steps a phase leaves unspent carry to the next.

1. **Evidence.** Pick the next move from an instrument or the rethink list, never a hunch. Hunt: boundaries (empty, one, maximum, malformed, unicode, duplicate), error and timeout paths, concurrency and ordering, round trips, the code paths the corpus never reaches (coverage). Subtraction: the deletion test on each module or layer, then `rg -F` every caller across code, strings, config and routes. Magnitude: the profile's top frame; a new algorithm or a deleted layer over tuning.
2. **Change** the smallest thing that moves the phase's metric. Subtraction and Magnitude keep every caller working: migrate them, never leave old and new side by side.
3. **Judge.** Run this phase's judge and every earlier phase's. Kept only when all pass and the metric moved (Hunt: one more test red before, green or expected-failure after). Otherwise revert the step and log why.
4. **Classify.** A pending decision, logged and skipped, when the move changes observable behavior, public API, persisted data or schemas, security, or needs a product call. Hunt: a bug is fixed only when a doc, a docstring or comment at the code, an existing test, or a crash on valid input states the intent; otherwise its test stays in the framework's expected-failure form (`pytest.mark.xfail(strict=True)`, `test.todo`) and it becomes a pending decision.
5. **Record** one commit per kept step, staged by path, and the step line in the state file: phase, move, metric before → after, judge result.
6. **Print** the result block, then take the next step without asking.

A phase ends at its target, its proven floor, its share of the budget, or when no safe move is left; then the next phase starts.

## Floor

Stop a phase at a wall and prove it instead of faking the target: the profile showing the rest is I/O, a lower bound (one network round trip, process startup measured alone), the test that goes red without the code that remains. A verified 8x beats a claimed 100x; a claimed speedup without its baseline command is not reported.

## Never

- Merge, push or open a PR. The branch is the hand-off.
- Edit, delete or weaken a test or judge check to make it pass.
- Add a suppression (`eslint-disable`, `@ts-ignore`, `# type: ignore`, `noqa`, a skipped test) or a branch on the test environment in production code to get green.
- Add features: every phase keeps the behavior the judge recorded.

## Result block

Print after every step and as the last lines of the run. A `/goal` evaluator sees only the transcript, so the stop signal must be printed, and only the final block carries a terminal status:

```
DARE-FIX RESULT
- phase: <n> <name> (<phase status: running|target-met|floor|budget|no-safe-work>)
- metric: baseline <value>  target <value>  now <value> (<measured ratio>)
- step: <n>/<budget>  did: <move> (<commit>)  |  reverted: <move>  |  none
- judges: <pass|fail> (phases 0..<n>)
- pending decisions: <count> (in PROGRESS.md)
- status: continuing | done
```

## Report

At the end: **pending decisions** first (each with evidence and the decision needed), then per phase **result** (baseline → now with the judge command, floor evidence where it stopped), **done** (steps with commits), **judge changes** (only added coverage, each with why), **review notes** (goal 5 items no check covers), **left** (rethink moves not tried, best first), and the branch with its next command.
