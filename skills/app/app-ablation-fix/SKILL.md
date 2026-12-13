---
name: app-ablation-fix
description: Audit every agent-facing instruction file in a repo (AGENTS.md, CLAUDE.md, rules, skills, docs agents are pointed at), delete claims that restate the code, turn enforceable ones into lints, tests or hooks that went red on a violating copy, then run a pre-registered, blinded ablation eval to keep only the text that measurably helps, and list the rest for review.
disable-model-invocation: true
argument-hint: "[path, default: current project] [--no-eval]"
---

# App Ablation Fix

Target: the path in `$ARGUMENTS`, or the current project root. `--no-eval` stops after step 3.

Adapted from @poteto: <https://x.com/poteto/status/2128595523787431957>

> Audit all unstructured agent-facing text in this repo (AGENTS.md, skills, cursor rules, architecture/spec markdown docs) and replace as much of it as possible with executable code, types, lints, and tests. Then prove empirically what text actually earns its context window.

**Agent-facing text** is what an agent loads or is told to read: root and nested `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules`, `.github/copilot-instructions.md`, skills with their references, and every doc those files import (`@path`) or point to. A **claim** is one instruction or stated fact in it. Text costs context on every run and can steer an agent wrong; a check costs nothing until it fires. Prose stays only where no check can catch the mistake, and only when the eval shows it helps.

## Rules

- **Repo-tracked text only.** User-global instructions and installed skill copies are out of scope: report what of them loads, never edit them.
- **Branch and commit.** Work in a new worktree; one commit per converted claim and per pruned file, so each is reverted alone. Never push or merge.
- **Guardrails are never pruned by score.** A claim that prevents an irreversible, destructive, security or outward-facing action (pushing, deleting, publishing, touching secrets or production) is never exercised by one or two eval tasks. It becomes a hook or check, or goes to **For review**.
- **A check replaces prose only after it went red** on a scratch copy that breaks the rule, and green on the current code.
- **Same runtime only.** Every eval runner and the judge run on the runtime executing this skill, as its own headless CLI or subagents; never call another agent CLI.
- A secret in any text: report file and line, never the value, and flag it for rotation.

## 1. Inventory

List every agent-facing file with its byte size and how it loads: **always** (root files, always-on rules, skill descriptions), **on demand** (skill bodies, linked docs), **unreachable** (nothing points to it). Follow imports and symlinks; count a file loaded twice once and note it. Split each file into claims and give each one class with its evidence:

- **Restates the code**: the symbol, config or script it repeats. A claim the code contradicts is stale and goes here too; the code wins.
- **Enforceable**: the tool that can check it (linter rule, compiler or type setting, test, pre-commit or CI step, agent hook) and the command an agent already runs that would surface it.
- **Judgment**: no instrument can catch the mistake (intent, naming, trade-offs, where to look first). Kept only when concise.

Done when every claim has a class and evidence, and the byte total per class is written down.

## 2. Enforce

One enforceable claim per commit, in the repo's existing tools; a new tool or dependency goes to **For review**.

1. Write the check where the agent hits it before review: the test, lint or pre-commit command it already runs, not only CI after a push.
2. **Red**: in a scratch copy outside the worktree, break the rule once and watch the check fail with a message that names the fix. **Green**: the current code passes. Current code that already breaks the rule is a finding: keep the prose, list it.
3. Delete the claim, run the repo's test, lint and type check, commit.

No test runner, linter or CI in the repo: change nothing here and list every enforceable claim under **For review**.

## 3. Prune

Delete restating and stale claims, then cut each file to the judgment calls left. Fix every pointer the cut breaks: imports, links, manifests, skill indexes. Run the repo's checks and commit per file. This is the **full** text set (A) for step 4.

Done when every remaining claim is judgment or a guardrail, and bytes per file before → after are recorded.

## 4. Ablation eval

Costs 3 conditions × 3 replicates × each task agent runs, plus grading. State the count before the first run.

1. **Pre-register** in `$(git rev-parse --git-common-dir)/ablation-fix/PLAN.md`, outside the commits, and record its sha256 in the report before any run; it is not edited after. It holds 1 to 2 real tasks from this repo's history (a merged change: its code and tests reverted on the step 3 HEAD give the start; its tests are the probes; a change that does not revert cleanly is swapped for another), the rubric, extra stress tests, the conditions, models, budgets and the prune rule. Compare neighbors, A vs B then B vs C. Default rule: drop the larger set unless its median beats the smaller one by 2 points on a 10-point rubric on at least one task and trails it by 2 on none. Run the probes on the start (red) and the start plus the change (green) first; a probe green on both sides is fixed before any run.
2. **Conditions**: one commit each on that start, differing only in text paths, so the step 2 checks are the same in all three (check with `git diff --stat`): **A** full set, **B** root file plus only the text for the task's domain, **C** minimal root file, no skills or docs.
3. **Isolate**: each replicate is a fresh agent process in a history-free copy of its condition commit (`git archive` into an empty directory, then `git init` and one commit): a worktree shares the object store, so `git log --all` would hand it the answer and the other conditions' text. Same model, effort, prompt and budget, no resumed session. Hold user-global instructions, memory, skills and MCP servers constant across conditions, empty where the runtime allows (a fresh, empty config dir of that runtime, such as `CLAUDE_CONFIG_DIR` or `CODEX_HOME`), and keep each transcript as JSONL. The leak audit confirms what actually loaded.
4. **Leak audit**: from each transcript, list the files the agent opened and the instruction text in its first request. A run that saw text outside its condition (user-global files, another copy or the original repo, the web) is discarded and re-run.
5. **Grade blind**: export each result as its diff plus built artifacts, with branch names, SHAs, commit messages, notes and paths that name the condition stripped, shuffled under random labels. Run the probes and stress tests automatically; a judge on another model of the same runtime scores the rubric; a runtime with one model gets a fresh context of it, listed under **Skipped**. Unblind only after every score is recorded.
6. **Apply** the pre-registered rule as written, one commit per text set dropped. Three replicates cannot show a small effect: a gap inside the replicate spread is no evidence, and the rule decides, not a reading after the fact. Guardrails stay whatever the score. A failure mode that recurs across replicates becomes a test or lint with the red check of step 2, never new prose.

Done when every run is graded or discarded with its reason, and every text set is kept or dropped by the rule.

## 5. Report

Start with an ASCII scorecard: task × condition, each replicate's score, probe passes, median, tokens and wall time. Then hand off with:

- **For review**: each claim left as prose that should become a check but could not, guardrails kept as prose, rules the current code already breaks, each with the decision needed.
- **Converted**: claim → check, with the red and green runs that prove it.
- **Deleted**: files and claims dropped, by class or by the prune rule, with the evidence.
- **Never opened**: on-demand files no run read; delete, or fix the pointer that should lead to them.
- **Where text hurt or helped**: the condition gaps, and the PLAN.md hash they were judged against.
- **Secrets**: location only, each flagged for rotation.
- **Skipped**: files, claims or the eval not run, and why.

Close with bytes of agent-facing text before → after (always-loaded apart), claims converted, deleted and left, and the branch with its next command.
