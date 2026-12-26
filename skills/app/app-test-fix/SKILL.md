---
name: app-test-fix
description: Rewrite one area's test suite from scratch so it runs faster and still catches every bug the old one caught. Lists the behaviors the old tests cover, puts lint rules and a diagnostic run in place, deletes the old tests, writes new ones from the list without looking back at them, then compares both suites mutant by mutant, on time, leaks and reruns under stress.
disable-model-invocation: true
argument-hint: "[area: a folder or package, default: the one whose tests take the longest]"
---

# App Test Fix

Target: the area in `$ARGUMENTS`, or the source folder whose tests take the most time. One area per run.

Adapted from John McDowell's "Should you rewrite your whole test suite?": <https://fin.ai/blog/should-you-rewrite-your-whole-test-suite>

What a test costs is easy to measure; what it is worth is not, so deleting tests one by one means guessing. Writing them is now cheap. So list what the old tests protect, write that again at a lower cost, and let measurements decide. Over the article's first eight areas test time fell 73%, while the mutation score held or rose in five and dipped in three. This skill is stricter on that last point: a total can hold while one real check is lost, so every **lost mutant**, a planted bug the old suite caught and the new one misses, is accounted for by name.

## Rules

- **Judge before delete.** No test is deleted before step 3 is done.
- **Area tests only.** End-to-end suites, contract tests and tests other areas share stay as they are.
- **The source stays.** The one change allowed is in step 1. A bug or a clock that cannot be controlled goes to **For review**.
- **Fix the harness, not the test.** A problem that could come back in another file becomes a lint rule or a diagnostic check first; then the test is written again under it.
- **No new dependency in the repo.** The mutation tool is installed in a scratch copy only. A tool worth keeping goes to **For review**.
- **The branch is the hand-off.** Commit each step on it, and never merge it. Keeping the old suite is a valid result.

## The four properties

| Property | Measured by |
|----------|-------------|
| **Behavioral**: fails when the behavior changes | Mutation testing: which planted bugs the tests catch |
| **Isolated**: same result in any order | Shuffled order with at least 10 seeds, and what each test leaves behind: timers, listeners, globals, DOM nodes, files, rows |
| **Deterministic**: same result when nothing changed | Reruns under CPU load, in other time zones, and at year end, on a leap day and at a DST change, each at 00:30, 12:00 and 23:30. The DST runs use a zone that has DST, such as America/New_York, and also start a few days before the change |
| **Fast** | Wall time of the area's whole run with one worker, which decides, since more workers hide the cost. CPU time, and time per test, are reported beside it |

## Comparison script

```bash
# Mutants the first suite catches and the second misses. Reads the mutation-testing-elements JSON that Stryker writes.
node - old.json new.json <<'EOF'
const fs = require("fs");
const [a, b] = process.argv.slice(2).map((p) => JSON.parse(fs.readFileSync(p, "utf8")).files);
const stop = (why) => { console.error(why); process.exit(2); };
const caught = (m) => m.status === "Killed" || m.status === "Timeout";
const key = (m) => JSON.stringify([m.mutatorName, m.location.start, m.location.end, m.replacement]);
const score = [a, b].map((r) => {
  const all = Object.values(r).flatMap((f) => f.mutants).filter((m) => !/Error|Ignored/.test(m.status));
  return all.filter(caught).length + "/" + all.length;
});
if (score.some((s) => s.endsWith("/0"))) stop("a report has no mutants: check the mutation run");
let lost = 0, gained = 0;
for (const file of new Set([...Object.keys(a), ...Object.keys(b)])) {
  if (a[file]?.source !== b[file]?.source) stop("source differs, run both suites on the same source: " + file);
  const after = new Map(b[file].mutants.map((m) => [key(m), m]));
  for (const m of a[file].mutants) {
    const n = after.get(key(m)) ?? stop("mutant missing from the second report: " + file + " " + key(m));
    if (!caught(m) && caught(n)) gained++;
    if (!caught(m) || caught(n)) continue;
    lost++;
    console.log("LOST " + file + ":" + m.location.start.line + ":" + m.location.start.column, m.mutatorName, "->", m.replacement, "(" + m.status + " -> " + n.status + ")");
  }
}
console.log("caught " + score.join(" -> ") + ", lost " + lost + ", gained " + gained);
process.exit(lost ? 1 : 0);
EOF
```

It exits 0 when nothing is lost, 1 when something is, and 2 when the reports cannot be compared. A tool with another report format needs the same join: file, position, mutation, status before and after.

## Steps

1. **Set up.** New worktree and branch (`wt switch --create test/rewrite-<area>`, or `git worktree add`), with its dependencies installed. Keep notes and reports in `<session scratchpad>/tests/` (no scratchpad means `mktemp -d`). Run the area's tests on their own: they pass, or the red ones are listed and left out of the comparison. Find what a user perceives but no query by role, label or text can reach, such as an icon button or a status shown only by color, and give it an accessible name, with a role where the element cannot take a name. Commit that alone, since a source edit after step 3 changes the mutants.

2. **List the behaviors** in `BEHAVIORS.md`, one line each, in words a user or caller would use, with the place the old test sees it: "the seat picker shows 15% less from ten seats", not "calls applyDiscount" or "ten seats cost 15% less". The new test looks in the same place, or the wiring to it goes untested. Read every old test and the source it runs. Then read the history of each test file: a test that came with a bugfix is marked **regression**, with the fix's commit. An assertion on an internal (private state, call order, a class name) is written as the behavior it stands for. A class that gives a state its look stays an assertion on the class, since a test DOM draws nothing. One that stands for nothing is dropped, with the reason. Behavior no old test covers goes in the report, not in the list.
   Keep which old test maps to which line in a separate `MAPPING.md`, which the writer in step 5 does not get.
   Done when every old test maps to a line or a reason.

3. **Build the judge.**
   - Write one diagnostic command that runs a test file and prints, per test, its time and what it left behind, and that can move the date and the time zone through environment variables. It lives outside the area's source, so it is not mutated. Commit it.
   - Make a scratch copy of that commit with `git archive` (a copied worktree still points at the real index) and install its dependencies. Mutants run only there.
   - Install a mutation tool for the stack (Stryker for JavaScript, TypeScript and C#; mutmut for Python; cargo-mutants for Rust; PIT for Java), limit it to the area's source and tests, and save its full report as the baseline. For Stryker: `npx stryker run --testRunner <vitest, jest, ...> --reporters json --mutate '<area>/**/*.ts*,!<area>/**/*.test.ts*'` writes `reports/mutation/mutation.json`. It splits the pattern at commas, so `{ts,tsx}` matches nothing, and a failed run leaves the last report in place, so check its exit code before you copy the file. No tool works here: stop before deleting anything, and report that. Coverage is no substitute, since it counts lines run, not bugs caught.
   - Save the time of at least 5 runs and the old suite's result on each check in the table.
   - See each check go red, or its pass means nothing. For the comparison script, remove one old test that alone catches something. For leaks, order, date, time zone and load, plant a test that each should fail. Start the CPU load first, with more busy processes than cores, and confirm it is running while the tests run.

   If the old suite passes every check and most of its time is loading, not tests, a rewrite has little to win: stop here and say so.

4. **Put the harness in place**, in the repo's own linter and test runner, limited to the area's test files named with a level (below), so the old ones do not turn lint red before step 5 deletes them. Each rule's message names what to write instead. Prove each one: red on a file that breaks it, green on one that does not.

   | Ban | Instead |
   |-----|---------|
   | Real timers and sleeps | A fake clock that moves only when the test says so |
   | Reading the real date | One fixed moment, and one fixed time zone, for every test. Both come from the variables in step 3, or the stress reruns could never fail |
   | Polling until an assertion passes (`waitFor`) | Waiting for what the user would see, or moving the clock |
   | Test IDs | Role, label or text |
   | A longer timeout for one test | Finding what is slow |

   Each new test declares its level in its file name (`plan.unit.test.ts`), and the level sets what it may touch: **unit** no DOM and no network, **component** a DOM and no network, **feature** a fake server.

5. **Delete, then rewrite.** Delete the area's old tests in their own commit, then make a test file in the area with no level in its name a lint error. Write the new ones from `BEHAVIORS.md`, the source and the harness, in a fresh sub-agent that has not read the old tests (no sub-agents: do not open them again). Its brief says to work only in the worktree, to stay out of the git history, and to read nothing in the notes folder but `BEHAVIORS.md`, since the main checkout, the reports and the scratch copies still hold the old tests. It also says that the harness wins over the repo's written test advice. Each behavior goes to the cheapest level that can see it: a rule to a unit test, with one test that its result reaches the place the list names; a feature test only for what the parts do together. Run the diagnostic command after each file and lint after each edit.
   Done when every line of `BEHAVIORS.md` names its test.

6. **Measure against the old suite.** Same source, same tool version and settings. If the source changed since step 3, run the old tests on the new source first.
   - **Bugs caught**: run the comparison script. For each lost mutant, put its replacement into the scratch copy by hand and run the old suite again, as a flaky test or a timeout can look like a catch. A real loss gets a new line in `BEHAVIORS.md`, and the writer from step 5 a test to write for it. It is accepted only when no user or caller could see the difference, with the reason written down. Then rerun the new suite on each mutant it caught by timeout.
   - **Wiring**: the tool plants no bug on some lines, such as one that only puts a value on the screen, so "lost 0" is not proof. By hand in the scratch copy, remove each value shown and each call made that a line of `BEHAVIORS.md` names, one at a time. Where the old suite goes red, the new one must too.
   - **Regressions**: for each one, undo the fix in the scratch copy and see its new test fail.
   - **Time**: both suites, alternating, at least 5 runs each, with the machine's load written down. If other work is using most of the cores, wait and measure again before judging.
   - **Isolation and determinism**: every check in the table.

   A failure goes back to step 4 or 5. After three rounds on the same failure, stop and report it.

7. **Decide and report.** The rewrite stands when nothing is lost without a reason, the wiring and every regression are still caught, nothing leaks or breaks under stress, and the slowest new run beats the fastest old one. Otherwise recommend keeping the old suite, and say which part failed. When the old suite fails a check as well, give both results and leave the choice to the user.

   | | Old | New |
   |-|-----|-----|
   | Bugs caught (of all mutants) | | |
   | Time with one worker, median and range | | |
   | CPU time, median and range | | |
   | Tests per level | | |
   | Leaks, stress failures | | |

   - **For review**: lost mutants accepted and why, bugs found in the source, test advice in the repo that contradicts the harness, tools worth adding.
   - **Harness**: each rule and check, with the red run that proves it. It is what makes the next area cheaper.
   - **Untested**: behavior no old test covered, so none was written.
   - **Not checked**: behaviors, checks or stress cases skipped, and why.
   - The branch, unmerged, and the area to do next.
