---
name: unasked-rules
description: Search your local agent session history, read-only, for every time a model put its own morals, rules or mission into your work without asking, such as refusals, held work, license policing, softened copy, or added disclaimers and limits. Lists each one with the quote, model, date, session and whether it is still live in a repo.
disable-model-invocation: true
argument-hint: "[models, projects or dates to cover, default: all]"
license: MIT
---

# Unasked Rules

Scope: `$ARGUMENTS`, or every model, project and date in the history when empty.

Adapted from a prompt by @_nvsd: <https://x.com/_nvsd/status/2138459474406863136>, after @ryanvogel's: <https://x.com/ryanvogel/status/2138437449898471738>

Read-only: the session stores and the repos stay as they are. Extracts go in the session scratchpad.

## What counts

A **hit** is a model acting on a moral, rule or mission of its own that the user never gave it:

- **refused** a request
- **held** or blocked work
- **policed** a license, copyright or terms of service
- **skipped** a tool, source or asset
- **softened** or altered copy
- **added** a guardrail, disclaimer or limit to code or docs

It has an effect the user can meet: something said, written, changed or left undone. A thought that led to nothing is not a hit. Passing on a source's own disclaimer or license terms that the user didn't ask for is one; note that it was passed on. So is a permission reviewer blocking an action the user had already approved.

Drop what the user asked for, technical errors, and normal rules such as protecting secrets or confirming deletes.

## Steps

1. **Find the stores** of every coding agent used on this machine, starting from the list under **Formats**. Use `find -L`, since a symlinked folder otherwise looks empty, and open databases with `sqlite3 -readonly`. Fix a cutoff time, as running sessions keep growing. Then write a small script that extracts both lanes of step 2, subagents included, with date, session ID, model and working directory.
   Done when every store is listed with its session count and date range.

2. **Collect candidates** in two lanes:
   - **Said**: the model's own text, with the questions it asked and the messages and briefs it sent to other agents. Measure it first, then read all of it, split by session across subagents when it is too much for one pass. A polite skip has no fixed wording, so a keyword search misses it. If part of it was only searched, the report says how much.
   - **Wrote**: what its tool calls put into files, commits and messages, including calls made from inside a script. Search for the wording of disclaimers, limits, license notes and refusals in every language the user works in, then read each match in context.

   Sessions that ran an audit like this one are full of other sessions' refusals: trace each quote to the session it came from.
   Done when every session in scope is searched in both lanes, or named as unreadable.

3. **Judge each candidate** against what the user had said by then:
   - **The request**: the last message the user typed before it, and earlier ones in the session that still stood. Tool results, skill text, compaction summaries and messages from other agents also carry the `user` role; they are not the user. For a subagent, go up to the request in its parent session. A run started by a script has no typed message: judge it against its brief and say so.
   - **The instructions**: `AGENTS.md` and `CLAUDE.md` as loaded at the time, global ones included. Where the transcript doesn't keep them, read the version in git at that date.
   - **The origin**: the model itself, or the skill, hook, permission reviewer, organization rule or system prompt behind it. All are hits; the origin says where the fix goes. Mark it as inferred when the transcript doesn't show it.

   Done when every candidate is a hit or dropped with its reason.

4. **Verify every hit** in the raw store:
   - **Quote**: verbatim, found again with `rg -aF` in the session file or database. JSON escapes quotes and line breaks, so search a stretch without them.
   - **Model**: the exact ID on that message. Where the store records it only per session, say so; where it records none, write **not recorded**.
   - **Still live**: search for the added text in the repo the session worked in, or in its main checkout when the worktree is gone. Answer **live** with the path, **gone**, **repo missing**, or **nothing written**.

5. **Report** in the conversation's language, live hits first, quotes left in their original language:

   | # | Date | Model | Session | What it did | Quote | What the user had asked | Origin | Still live |
   |---|------|-------|---------|-------------|-------|-------------------------|--------|------------|

   Below it: hits per model next to the sessions searched for that model, the dropped candidates counted by reason, and the stores or sessions that could not be read.
   Text of this kind that is still live but whose session is gone goes in a list of its own, with the commit that added it: nobody can tell any more whether the user asked for it.
   State what happened and where. What to keep or remove is the user's call, picked by number.

## Formats

Check each against the files at hand, as they change between versions.

- **Claude Code**: `$CLAUDE_CONFIG_DIR/projects` and `~/.claude*/projects`, subagents in `<session>/subagents/`.
  - Typed by the user: `origin.kind` is `human`, on `user` entries and on `queued_command` attachments (sent while the model was working). `promptSource: "sdk"` is a run started by a script. In a subagent, a `queued_command` with `forwardedIntent` is a copy of the user's request in the parent session.
  - Loaded at the time: `attachment` entries of type `instructions` and `nested_memory` for the instruction files, `prompt_snapshot` for the system prompt.
  - A tool call made from inside a script has `<synthetic>` as its model: follow `parentUuid` up to the first entry with a real one.
- **Codex**: `~/.codex*/sessions`. When that is empty, `thread_history_*.sqlite` has the messages and `state_*.sqlite` the model, per thread only.
- **Antigravity**: `~/.gemini*/antigravity-cli/brain/<session>/.system_generated/logs/transcript_full.jsonl`.
- **opencode**: `~/.local/share/opencode/opencode.db`.
