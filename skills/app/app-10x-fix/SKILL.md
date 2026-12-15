---
name: app-10x-fix
description: Look for the 10x runtime improvement everyone else missed. Takes the claim that it exists as true, measures the whole path against what the work should cost, keeps every change that a benchmark with identical output proves faster, and reports the ratio reached, 10x or not.
disable-model-invocation: true
argument-hint: "[path or the workload that is slow, default: current project] [max attempts, default 20]"
---

# App 10x Fix

Target: the path or workload in `$ARGUMENTS`, or the current project. Budget: the number in `$ARGUMENTS`, or 20 attempts.

Adapted from @tobi, told by @davidsenra: <https://x.com/davidsenra/status/2132138897333243911>, as collected in <https://aiforui.dev/prompts>

> Hey my really cracked engineering friend had a look at what we're doing here and told me there was like a 10x improvement in runtime speed and I just can't find it. Can you help?

Believing a 10x is there changes where you look: past the tuning, to work that should not happen at all. Search as if the friend is right. Report as a skeptic: 6x measured is 6x, and "I could not find it" is an honest end.

## Setup

1. **Isolate.** `wt switch --create perf/10x` (no `wt` → `git worktree add`). Reproduce the setup the worktree lacks.
2. **Workload.** Pick what a user waits on, or the job that costs the most, at the size production sees. A 10x on something nobody waits for does not count. Say which you picked and why.
3. **Judge.** Write a benchmark that runs the workload on fixed input and exits non-zero when its output differs from a saved copy of today's. Run it as production does, with no debug flags and no wrapper such as `npm run`, at least 11 times, and record the median and the spread. Commit it alone. Break one output in a scratch copy and see it fail.

## Find it

1. **Account for all the time**, wall clock, from request to result: CPU, I/O, waiting, locks, startup, serialization. A CPU profile alone hides the waiting. Unexplained time is the first lead.
2. **Work out what it should cost.** From the input size, estimate the least work the job needs: bytes read, rows touched, round trips, operations. Where the real cost is far above that, the 10x is likely in the gap.
3. **Walk the list**, writing for each line what you measured, not what you assume:
   - Work whose result nobody uses, or that is done again for the same input.
   - One call per item where one call for all would do; a loop inside a loop over the same data.
   - A missing index, a full scan, fetching everything to use a little.
   - Debug mode, a missing compiler flag, verbose logging, validation on every step, a sleep or poll interval.
   - Things waiting in line that could run together; a lock held across I/O.
   - The wrong data structure; copying, parsing and allocating in the hot loop.
   - A different algorithm, or a layer, library or process that could go.

   Done when every line has a measurement or a reason it cannot apply.

## Attempts

Take the lead with the largest measured share first, one change per attempt:

1. Predict the gain from the measurements, then make the change.
2. Run the benchmark against the parent commit, alternating runs, at least 11 of each. Keep it when the output is identical, the project's tests are green, and the slow quarter of the new runs beats the fast quarter of the old. A real gain smaller than the noise needs more runs or a quieter machine, not a looser rule. Otherwise revert and note why.
3. A gain far from the prediction means the model of the system is wrong. Find out why before going on.
4. Commit the kept change and account for the time again; the next bottleneck is rarely the one you listed.

Caching the benchmark's input, shrinking the workload or skipping work the output needs is not a gain. A change to behavior, precision, freshness, durability, stored data or a public API goes to **For review** with its measured gain.

Stop at 10x, at the attempt budget, or at a floor you can show: the time left is work the job needs. Running out of tuning is not a floor. Before stopping short, take the part that still costs the most and ask what it would take to not do it at all.

## Report

- **Result**: the ratio against the code before any change, with both medians, the spread and the command that reproduces it. Below 10x, say so first.
- **What it was**: each kept change with its commit and its own gain.
- **For review**: gains that need a decision, largest first.
- **Tried and reverted**, and the floor's evidence if you stopped at one.
- The branch, unmerged, and its next command.
