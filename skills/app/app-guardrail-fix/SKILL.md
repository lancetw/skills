---
name: app-guardrail-fix
description: List a repo's past bugs and regressions and add the CI checks that would have stopped them, simplest first (types, then lint rules, then tests). Puts the old bugs back, or a sample of about 60, to see a check go red, works toward 90% stopped within a budget of new checks, and scores the checks on recent bugs they were not written from.
disable-model-invocation: true
argument-hint: "[path, default: current project] [max new checks, default 30]"
---

# App Guardrail Fix

Target: the path in `$ARGUMENTS`, or the current project. Budget: the number in `$ARGUMENTS`, or 30 new checks.

Adapted from @bcherny: <https://x.com/bcherny/status/2136639215517786301>, whose prompt asks for "the guardrails that would have prevented 90% of past breakages", built as CI checks, with types and lint rules first.

90% is the target, not the expected result: the author reports 30 to 40% after a night on a large codebase. The easy way to a high score is many small checks that each know one old bug. They stop nothing new, so the rules below count only checks that see the mistake somewhere else too. To ask which design would have avoided last week's bugs, use app-hindsight-fix instead.

## What counts

- A **breakage** went wrong for a user, a caller, a build or a deploy, and a commit corrected it. The diff, the message or an issue shows what went wrong; a guess is left out, with its reason. A typo in a comment, a change of taste or a feature named "fix" is not one.
- A **check** is one rule with one message. A script that holds four rules is four checks.
- A **second case** is the same mistake in a place or with an input that neither the fix nor an existing test mentions. When the mistake has only one place and no input to vary, the old bug alone decides, and the row is marked "one place".

Each breakage gets one state:

| State | Meaning |
|-------|---------|
| Stopped | With the bug put back into today's code, CI goes red because of the mistake, and again on the second case |
| Replay | Red on the old bug, green on the second case |
| Open | Green on the old bug |
| Out of reach | Open, with the reason no check in this repo can see it |
| Gone | The code it lived in no longer exists |
| Not measured | Not put back |

**Score** = stopped ÷ (stopped + replay + open + out of reach). The other two are always printed beside it.

**CI goes red** means the job itself would show it. A mistake in the CI config that keeps the job from starting, or stops it before the check, is not stopped by that check, whatever your machine says. Red because the code no longer compiles, or because your edit left an unused variable, is not red for the mistake either. This holds for both cases.

## Setup

1. **Isolate.** `wt switch --create fix/guardrails` (no `wt` → `git worktree add`). Reproduce the setup the worktree lacks, dependencies included.
2. **State file.** `mkdir -p "$(git rev-parse --path-format=absolute --git-common-dir)/guardrail-fix"` and keep `BUGS.md` there, outside the commits. It holds the start commit, the held-out cut, one row per breakage, the score after each check, and what was tried. A run that finds it resumes from it.
3. **Scratch clone.** `git clone` the repo into a folder outside it, remove the clone's remote, set `rerere.enabled` to false in it, and install its dependencies. Bugs go back only there, never into the worktree.
4. **Commands.** From the CI config, write down each job: what starts it, its image and tool versions, what it installs, the commands, and their time. Run them on the start commit with the same versions, and compare the skipped tests: one that runs here and is skipped in CI stops nothing. A check CI does not run, or a rule set to warn, stops nothing until step 5 wires it in.
   CI that starts only on a tag tells you too late and would let a new check block a release, and no CI tells you nothing. In both cases put the new checks in a script of their own, add a job that runs it on every merge request, in its own commit listed in **For review**, and say that the score assumes that job.

## Steps

1. **Hold out the newest fifth** of the non-merge commits. Write the cut in `BUGS.md` and do not open those diffs until step 6. They answer what the main score cannot: do these checks stop bugs nobody wrote them for? If step 2 finds fewer than 20 breakages in the older part, there is too little to split: list the newer part as well, and say that nothing was held out.

2. **List the breakages** in the older part. Read the diff of every commit in it, since subjects mislabel both ways, and add reverts, linked issues (`gh`, `glab`) and incident notes; name the sources you could not reach. When that is more than you can read in full, split it among sub-agents that return rows. One row per mistake, not per commit: the fixing commits, what went wrong, and the mistake in the code. A commit left out gets a reason.
   With all rows in, and before measuring, sort them into kinds of mistake yourself, in one pass, so the same mistake has one name. More than 60 rows: take every nth by date to get about 60, now, before any check is written. The rest are **not measured** and still help to choose checks.
   Done when every commit is in a row or has a reason.

3. **Write the bugs.** For each row, make two commits in the scratch clone on top of the start commit, each on its own branch: `bug/<row>` puts the mistake back in the form the fix removed, and `bug/<row>-2` is the second case. `git revert` rarely applies to old fixes, so expect to write them by hand from the fix's diff. This is most of the work. Give it to sub-agents: whoever writes a check must not have written or read the second case it is tested on. Leave the tests as they are today. Make sure each one really changes what the code does. Two kinds of row need no commits: one that is plainly out of reach (step 5), and a bug still in today's code, which is open and goes to **For review**.
   Then freeze the rows and both cases. From here on they change only to correct an error, or to replace a second case (step 5), and the report names each change.

4. **Measure today.** Check out each bug branch, without build output left from the one before, and run the CI commands. Write down the state and every check that went red, with its message. The result is the starting score. Existing checks often stop more than expected, and those bugs need nothing.

5. **Climb.** Each round adds one check:
   1. **Pick** the kind of mistake with the most open and replay rows that a check could see. On a tie, take the one that hurt users most.
   2. **Choose the simplest check that can see it**, from the top:

      | Tier | Check |
      |------|-------|
      | 1 | A type, a stricter compiler flag, a schema or a database constraint: the mistake cannot be written |
      | 2 | A rule the repo's linter already has, turned on as an error |
      | 3 | Your own pattern or rule in that linter, or a short script over the source |
      | 4 | A test of the rule, over every route, locale, migration or generated input, not over the one case |
      | 5 | A CI step: build it, start it, load the main page, run the migrations on an empty database |

      A comment, a doc or an AI review is not a check. A check never demands something unsafe, such as TLS checks turned off because an old fix did that. A new dependency goes to **For review**. If the repo has no type checker or linter, tiers 1 and 2 are empty: try one in the scratch clone only, and report how many open rows it would stop, so the user can decide on a number.
   3. **Make it last.** It covers code that does not exist yet: it gets the list of things to check from the source of truth (the router, the locale folder) or by searching the code, not from names typed into the check. It goes red when it finds nothing to check. It holds no line numbers and no snapshot of today's code. It needs no network, clock or fixed order. Its message says what is wrong and what to write instead.
   4. **Clear today's code.** What the check flags at HEAD is either a live bug, fixed in its own commit when the right behavior is clear and listed in **For review** when not, or correct code, which means the check is too wide. Narrow it. An exception is one line with its reason; never a baseline file or a folder left out.
   5. **Wire it** into the command that the setup's step 4 settled on, which developers can also run before pushing, and commit it alone. Keep a small bad sample with it, as text in a test or in a folder the linter skips, and assert that the check rejects it, so nobody can weaken it unseen.
   6. **Prove it.** In the scratch clone, `git fetch <worktree path> fix/guardrails`, check out `FETCH_HEAD`, and see it green. Then `git cherry-pick` onto it each open and replay bug the check could see, both cases, and run CI's commands. On a conflict, write the same mistake by hand. Go back with `git checkout --detach FETCH_HEAD`. A check changed after you saw it miss a second case needs a new second case, again not written by the author of the check.
   7. **Keep it only if** it stops two rows that were not stopped, or stops one and also watches places in today's code (files, calls or entries it reads) that no row mentions; write down how many. Otherwise `git revert` it and note why. The try still counts against the budget. Write the new score in `BUGS.md` before the next round.

   A row is **out of reach** at once when the missing fact is outside the repo: an outside service, the user's machine, production load, a product decision, how something looks. So is a CI config that never starts a job. Otherwise it takes two different checks that failed on it.

   Stop at 90%, at the budget, or when no open or replay row is left that a check could see. Print this after every round, so a `/goal` or an overnight run can be read from its log:

   ```
   GUARDRAIL-FIX  score: <stopped>/<measured, without gone> (<%>), started at <%>
   round: <n>/<budget>  added: <check> (tier <n>, +<rows>, watches <n> other places)  |  reverted: <check>, <why>
   replay: <n>  open: <n>  out of reach: <n>  gone: <n>  not measured: <n>
   status: continuing | target | budget | nothing left
   ```

6. **Score the held-out part.** Have a fresh sub-agent, in its own clone of the start commit, do steps 2 and 3 for it without seeing the new checks (no sub-agents: do it yourself, and say so). Run each bug against the start commit's checks and against today's, and write both numbers down; they are final.
   Compare the **gain**, not the level. Today's code already holds the tests that came with those recent fixes, so a high start says little. A gain on the older part and none here means the checks fit the old bugs and not the kind of mistake: say it in the first line of the report. With fewer than 10 held-out rows, say only that the sample is too small to tell.
   Then, with budget left, add the rows that are not stopped to the list and go back to step 5.

7. **Check the whole.** Run every bug, both cases, once more against the final branch; this is the score you report. Run each CI job from a clean clone of the branch, installing only what that job installs. Compare its time with the setup's. Remove a new check whose rows another one also stops. One that adds more than a minute goes to **For review** with its cost and what it alone stops.

## Report

- **Score**: before → after for the older part, and the gain on the held-out part beside it. Below 90%, say so first. Then the count per state, per tier, and marked "one place".
- **For review**: live bugs, exceptions, new dependencies with the rows they would stop, slow checks, a change to when CI runs, each with the decision needed.
- **Added**: one row per check: tier, what it forbids, rows it stops, other places it watches, commit, seconds added.
- **Not stopped**: each replay, open and out of reach row with its reason, or "not tried" when the budget ran out.
- **Tried and reverted**, commits you could not judge, sources you could not reach.
- The branch, unpushed, and its next command. CI itself has not run until it is pushed.
