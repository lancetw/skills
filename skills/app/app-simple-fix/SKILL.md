---
name: app-simple-fix
description: Ask "could this be simpler?" of the work just done, and act on the answer. Re-derives the change from what it has to do, swaps in the simplest version that keeps every requirement and test, and asks again until a pass finds nothing. Saying no is a valid result.
disable-model-invocation: true
argument-hint: "[path, commit or branch, default: the change just made]"
---

# App Simple Fix

Target: `$ARGUMENTS`, or the change just made when empty: the uncommitted diff, else the branch against its base, else the last commit. A path means that file or folder as it stands. Nothing else is in scope; for a whole codebase use app-slim-fix.

Adapted from @dhh: <https://x.com/dhh/status/2118712924218773709>, as collected in <https://aiforui.dev/prompts>

> could this be simpler?

**Simpler** means a reader holds less in their head: fewer concepts, states, files, options and special cases. Fewer lines usually follow. Denser lines are not simpler.

## Steps

1. **Say what it has to do.** From the request, the tests and the callers, list the requirements in plain words, one line each. What no line needs is the first thing to go.

2. **Pin it.** Run the project's tests, lint and type check, and note the result. A requirement no test covers gets one now, green on the current version. Where behavior is easy to miss, keep the old version in a scratch copy and compare the two on generated inputs.

3. **Ask it of the whole before the parts.** Put the code aside and sketch the shortest design that meets the list. Compare. Take the first that works:
   1. Not needed: no requirement asks for it.
   2. Already there: a helper in this codebase, the standard library, the platform, an installed dependency.
   3. A better shape of data, so the special cases disappear.
   4. Fewer pieces: one function instead of a class, one place instead of three, no option with a single value.
   5. The same design, written more plainly.

4. **Swap it in** whole; old and new don't stay side by side. The tests pass unchanged. Keep it only when you can name what the reader no longer has to know. Otherwise put your previous version back.
   Staying: validation of outside input, error handling that prevents data loss, security checks and accessibility. A simpler version that drops a requirement, changes behavior or needs a newer platform is an offer, listed under **For review**.

5. **Ask again** of the result. Stop when a pass finds nothing, or after three.

6. **Report**, short:
   - **Yes** or **No** first. A no names the simplest alternative you tried and what it would have lost.
   - What went, and what replaced it. Lines before → after.
   - **For review**: what could be simpler still if a requirement were dropped, and which one.

   Leave the result as the change was: uncommitted work stays uncommitted; committed work gets one new commit.
