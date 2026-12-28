---
name: judgment-calls
description: Build a task while logging every judgment call, the taste and design decisions the prompt left open, then hand over the list with the options passed over and why, so you can overrule any of them.
disable-model-invocation: true
argument-hint: "[task to build, default: the task in this conversation]"
license: MIT
---

# Judgment Calls

Task: `$ARGUMENTS`, or the implementation task in this conversation when empty.

Slop is a default nobody chose. Logging each judgment call as you make it turns the default into a decision, and shows the user where your taste stood in for theirs.

Adapted from a prompt by Thariq (@trq212): <https://x.com/trq212/status/2136923689232855137>

## What counts

A **judgment call** is a taste or design choice that the prompt, the repo's conventions and its design system all left open, and that the user would notice or have to live with: layout, hierarchy, wording, color, motion, interaction, default values, empty and error states, the shape of a public API, a feature left out.

A choice one of those sources already settles is not one, and neither is an internal detail the user would never overrule.

## Steps

1. **Open the log** at `<session scratchpad>/judgment-calls.md` (no scratchpad means `mktemp -d`), outside the repo's commits.

2. **Build, logging as you go.** At each judgment call, before writing the code that settles it, append a row: the decision, the other options, why this one won.
   - An option is something you would be willing to ship. When only one comes to mind, that is the default talking: find a second, then choose.
   - Write the decision concretely enough to picture: "three-line preview under the title", not "clean preview".
   - The why names what this user or screen gains. If it would fit any project ("cleaner", "more modern"), choose again.
   - A later change of mind updates its row.
   - A choice that would be costly to undo is a question for the user now, not a row.

3. **Sweep the result.** Go through the finished diff, and the running screen if there is one, looking for judgment calls with no row. Add each with "not weighed" as its other options: an honest gap tells the user where to look first, an invented alternative hides it.
   Done when every judgment call in the result has a row, and every row matches what was built.

4. **Hand over** the whole log at the end of your reply, in the conversation's language, the rows the user is most likely to overrule first:

   | # | Decision | Other options considered | Why |
   |---|----------|--------------------------|-----|

   The user can overrule by number. Change those rows' code, then show the updated rows.
