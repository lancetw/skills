---
name: app-verifiable-fix
description: Make one change fully verifiable, before or after it is written. Turns the change into claims, gives each claim an instrument that can see it, builds whatever is missing, watches every check fail without the change and pass with it, then uses the result the way its user would.
disable-model-invocation: true
argument-hint: "[the change: a plan, branch, PR or commit; default: the current diff]"
---

# App Verifiable Fix

Target: the change in `$ARGUMENTS`: a description of work not started, a branch, a PR or a commit. Empty → the uncommitted diff, else the branch against its base, else the change this conversation is about. Best run before the first edit.

Adapted from @mattpocockuk: <https://x.com/mattpocockuk/status/2118313863917564136>, as collected in <https://aiforui.dev/prompts>

> How do we make this change fully verifiable?

Answer the question by doing it. The output is checks that ran, not a plan for testing. For a repo's standing smoke test, use the repo-verify-skill skill instead.

## Steps

1. **List the claims.** Write down everything that must be true once the change is in, each as something a person could observe:
   - what is new, for each kind of user it reaches
   - what happens on empty, wrong, repeated, slow and unauthorized input
   - what must stay the same: the callers, stored data and screens the change touches
   - what the change promises in numbers, such as speed, size or cost

   Read the request, the diff and every caller for them.
   Done when each line of the diff, or of the plan, serves a claim or has a reason not to.

2. **Give each claim an instrument** that can see it fail, as close to the user as the claim is: a click in the browser for a screen, a real request for an API, the written file for an export, a type or a test for a rule. A mock proves only the code around it, so at least one check per outside service uses the real thing in its test mode.

3. **Remove what blocks a check.** A claim called unverifiable usually lacks one of these, so build the smallest one:
   - a seed script or fixture for the state it needs
   - a test account or a local login
   - data that can tell right from wrong: when every row has the same date, no date filter can fail
   - control over the clock, time zone, randomness or the network
   - a visible result: a log line, a status, an exit code

   Ask before anything that costs money, creates an account with an outside service, or reaches a real person. Never use production data.

4. **See red, then green.** Run each check without the change: on the parent commit in a separate worktree, or before writing it. It fails, for the reason the claim names. A check that passes there tests something else; fix it. It compares the exact result, not a word in it, since a crash can print the word you look for. For "stays the same" claims, break the behavior once in a scratch copy and see the check fail. Then run all of them with the change: write it now if it did not exist yet. With it in place, break each new behavior once the same way: failing without the feature does not prove a check sees a wrong version of it. A check that shows a bug gets the bug fixed, not the check loosened.

5. **Use it.** Walk the change from start to finish as its user would, in the running app, service or CLI, with the evidence saved outside the repo: shots, responses, output. Look for what no claim covered, and add a claim for it.

6. **Keep the checks** that belong in the repo, in its own test runner, and run the full suite, lint and type check. Throwaway ones stay out.

7. **Report.** Hand off with:

   | Claim | Check | Without the change | With it | Evidence |
   |-------|-------|--------------------|---------|----------|

   - **Fixed**: bugs the checks found.
   - **Not verified**: each claim left, what blocks it, and what it would take. "Fully" is claimed only when this list is empty.
   - **How to rerun**: the commands, and what was added to make them possible.
