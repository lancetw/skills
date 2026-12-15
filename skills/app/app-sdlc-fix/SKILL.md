---
name: app-sdlc-fix
description: Redesign how a repo builds software so coding agents can ship in it without someone watching every attempt. Audits the code agents copy from, how they can see their change run, where property tests or formal methods pay off, which agent rules earn their place, and one feedback loop, then ranks the 3 to 5 tasks to do first. Waits for approval by default; can also stop at the audit or do the quick wins.
disable-model-invocation: true
argument-hint: "[audit|plan|quick-wins, default: plan] [path, default: current project] [recent agent mistakes or painful subsystems, in words]"
---

# App SDLC Fix

Arguments: `$ARGUMENTS`

- **Mode**: the first word, only when it is exactly `audit`, `plan` or `quick-wins`. Anything else → `plan`.
- **Target**: a path that exists, or the current project.
- **Known trouble**: every other word. Agent mistakes, recurring review comments or painful subsystems to start from, never an order to edit. None given → infer them from the repo.

Adapted from @ericzakariasson: <https://x.com/ericzakariasson/status/2132605256504955043>

> You are helping reinvent this repository's software development lifecycle (SDLC) so coding agents can reliably ship high-quality software at scale without requiring a human to babysit every attempt.

Treat the repo like a commercial kitchen, where good judgment is built into the room. The codebase is the memory the next agent inherits. Verification tools are its hands and eyes. A mechanical check beats a repeated review comment.

## Mode

| Mode | Does |
|------|------|
| `audit` | Part 1, then the report. Changes nothing. |
| `plan` (default) | Part 1, then the report with a plan per task. Asks which task to start on and waits. Part 2 runs on the approved ones. |
| `quick-wins` | Part 1, then Part 2 at once on the quick wins. The rest is listed for review. |

## The pyramid

Put every recurring piece of guidance as high as it can go:

1. **Architecture and APIs.** The right way is natural, the wrong way is hard or impossible to write.
2. **Types, linters, static analysis, CI gates.** A precisely defined mistake is rejected by a machine.
3. **Agent rules and skills** (`AGENTS.md`, `CLAUDE.md`, `.cursor/rules`). Only for real judgment calls. Agents can ignore prose, and it goes stale.
4. **Human review comments.** Gone after the merge. A correction made twice never stays here.

## Part 1: audit

Read the code, git history, CI and lint config, dev and test setup, and agent instructions before recommending anything. Every finding names a file, a count or a commit. Advice that would fit any repo is cut.

### 1. The code agents inherit

- **Patterns that spread.** Count lint, compiler and type suppressions by rule and folder (`eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `#[allow(...)]`, `# noqa`, `# type: ignore`), plus legacy workarounds and error-prone APIs an agent would copy.
- **Where mistakes came from.** Take the known trouble, recent reverts and fixup commits, and review comments where `gh` or `glab` works. For each, read the neighboring files the agent would have read and find the example or API that led it astray. That example is the target, before any new instruction.
- **Foundational cleanups.** Name the top 3 to 5 old patterns a senior engineer with a free week would delete, replace with a cleaner API, or ban with a lint or CI rule.

### 2. Hands and eyes

- **Where agents work blind.** Try it: launch the software, reach a recently changed behavior and observe the result, using only what the repo tells you. Read each script first, and run nothing that deploys, sends, charges or touches real data. Record each step that stopped you.
- **One verification path.** Pick one high-churn feature (`git log --since="90 days ago" --name-only --format= | sort | uniq -c | sort -rn`). Specify how an agent new to the repo runs the app, goes straight to that feature and captures evidence a reviewer can check. Prefer a small CLI that drives the app and a short map of features to entry points over pages of instructions.
- **Evidence that fits the domain.** Say what counts as proof here: screenshots, a recording or a performance trace for UI; golden input and output for compilers and pipelines; telemetry and queries after deploy for distributed services. "Unit tests passed" is not enough.

### 3. Property tests and formal verification

- Look for state-heavy flows (sync, notifications, billing, auth, distributed workflows) and intricate core algorithms, where subtle bugs get past unit tests.
- Skip simple CRUD and UI code, where lints, unit tests and runtime checks are cheaper. Say that you skipped it.
- For the best 1 to 2 candidates, propose layers that fit the stack: property-based tests first; TLA+, Alloy or P for state machines and async flows; Kani or Verus for Rust, CBMC for C, Dafny, Lean, Rocq or Isabelle for core algorithms. Note where a statechart drawn from the user's point of view would make the behavior easy to review. No candidate is a valid answer.

### 4. Agent rules and skills

- Read every instruction file the repo tracks. User-global files are out of scope.
- Flag each rule that is stale, contradicts another, names deleted code, or repeats what a type or linter already enforces.
- Split the rest: rules that move up the pyramid, each with the API, lint or CI check that replaces it, and rules that need prose.
- Pick 1 to 3 costly or doubtful rules and design an ablation test for each: the tasks to run with and without it, and the result that would delete it. A rule guarding against something irreversible, destructive or security-related is never a candidate.

### 5. One feedback loop

Design one small loop from end to end, in one of two shapes:

- **Triage to evidence.** A bug report comes in, an agent reproduces it through the path from section 2, proposes a fix with evidence, and checks the signals after release.
- **A narrow lane of its own.** Agents carry work through release on one low-risk internal tool or bounded subsystem.

Name its trigger, its stop condition and what a human still sees. Then add the loop around it: how a repeated agent failure turns into a deleted bad example, a tighter API or CI check, or a better verification tool.

Done when all five sections hold findings with their evidence, or say what you searched and that nothing was there.

## Report

Short, with file references, sections 1 to 5 in order. End with the **shortlist**: the top 3 to 5 tasks, ordered by leverage against effort.

| # | Task | Pyramid level, from → to | Evidence that will prove it | Effort |
|---|------|--------------------------|-----------------------------|--------|

`plan` adds the first reviewable slice of each task and closes with one question: which one to start on.

## Part 2: execute

A **quick win** is on the shortlist, fits in one small commit series that can be reverted alone, and leaves product behavior, public APIs, stored data and dependencies as they are. In `quick-wins` mode only quick wins run. Work on a new branch or worktree, and leave merging and pushing to the user.

1. **Evidence before the fix.** Before editing, name the exact artifact that will prove the change worked. Produce it and show it when done.
2. **Remove the pattern completely.** A new lint or static check comes with every existing violation cleaned up and the rule enforced in CI. Leave no suppression for the next agent to copy. Break the rule once in a scratch copy and see the check fail.
3. **No prose where a check works.** Write a new agent rule only when no API, type, lint or script can enforce it. Delete the rule a check replaced.
4. **Cold-start every new tool.** Run a new CLI, script or feature map from a fresh clone, following only what the repo says, in a fresh agent context where there is one. Confirm it reaches the changed behavior and not something next to it.
5. **Small slices.** One reviewable change at a time, the highest leverage first, with the project's tests, lint and type check green after each.

Close with **Done** (each task, its commit and its artifact), **For review** (what is left and the decision each needs), **Skipped** (areas not read, and why), and the branch with its next command.

## Going deeper

Other skills take one part further. Name the one that fits beside its task, for the user to run: app-hindsight-fix for mistakes traced to design decisions, repo-verify-skill for the verification path, app-state-fix for implicit state machines, app-delusional-fix in `proof` mode for invariants, app-ablation-fix to run the ablation.
