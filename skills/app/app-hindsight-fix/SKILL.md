---
name: app-hindsight-fix
description: Read the last week of bugfixes and work out which architecture decisions or feature adjustments would make those bugs impossible if the project started over. Tests each answer against every bug, adds the guards that are safe today, and lists the rest for review.
disable-model-invocation: true
argument-hint: "[path, default: current project] [days, default 7]"
---

# App Hindsight Fix

Target: the path in `$ARGUMENTS`, or the current project. Window: the number of days in `$ARGUMENTS`, or 7.

Adapted from @steveruizok: <https://x.com/steveruizok/status/2124233664326467953>, as collected in <https://aiforui.dev/prompts>

> Look at the last week of bugfixes. If we were to start this project over from scratch, what architecture decisions or feature adjustments would totally obviate those problems?

A bugfix repairs one case. This asks which decision keeps producing that kind of bug, and answers from the fixes themselves, not from general advice on architecture.

## Steps

1. **Collect.** `git log --since="<days> days ago" --no-merges -p`. Leave data, lock and generated files out of it (`-- . ':(exclude)<path>'`). Read every commit's diff and keep the ones that correct wrong behavior; subjects mislabel both ways. Where `gh` or `glab` works, read the linked issue or PR for the symptom. Fewer than five fixes, counted as fixes and not commits: widen to 14, then 28, then 60 days, and state the window used.
   Done when every commit in the window is a fix or dismissed.

2. **Trace each fix** to its root:
   - **Symptom**: what the user saw.
   - **Wrong state**: what the code allowed that should not exist.
   - **Origin**: the commit that introduced it (`git log -S`, `git blame` on the fix's parent).
   - **Decision**: the choice that let it be written: a data shape, an owner, a boundary, a dependency, a feature's scope. "Someone forgot" is not a decision; ask what made forgetting possible.

3. **Start over, on paper.** Group the fixes by decision. For each group, write what you would decide on day one with what these bugs taught: an **architecture decision** (one owner for this state, parse at the edge, derive instead of store) or a **feature adjustment** (drop the option, merge the two modes, make the action undoable).

4. **Test every answer against every bug.** Fill the table, one row per fix and one column per decision:
   - **impossible**: the bug cannot be written. Name the type, constraint or missing code that stops it.
   - **caught**: it can be written or arrive, but a check stops it: a test before release, or an input refused out loud.
   - **still there**: no effect.

   "Totally obviate" means **impossible**. Drop a decision that makes no bug impossible, and one that only fits a single bug unless it is nearly free. Name the new kind of bug each decision invites. A fix no decision covers stays listed as a one-off.

5. **Fix what is safe today.** For each surviving decision, take the smallest step that stops its kind of bug in the current code without changing behavior: a stricter type, a schema at the edge, a lint rule, a test of the rule rather than the one case. Prove it: in a scratch copy, put only the wrong line back, keep the fix's own test out of it, and see the guard fail. Pin what the bug depended on, such as the time zone, or it passes on another machine; on the current code it passes with the project's tests, lint and type check. One commit per guard.
   Moving the architecture, changing a feature, a public API or stored data goes to **For review**.

6. **Report.** Hand off with:
   - **The answer**: the decisions, ranked by bugs made impossible against the cost of getting there from today's code, each with the fixes it covers.
   - **The table** from step 4.
   - **Fixed**: each guard, the commit, and the old bug that made it fail.
   - **For review**: each larger move with its first step, what it costs and the decision needed.
   - **One-offs**, the window used, and commits you could not judge.
