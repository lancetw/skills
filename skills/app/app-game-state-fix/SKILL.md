---
name: app-game-state-fix
description: Find every implicit state machine in a game codebase (per-frame switches on magic numbers, entity flag clusters, frame-counter timers, animation- and coroutine-driven state, scene and quest flags), pin current behavior with deterministic input replays, make the safe machines explicit without changing a single frame, and list the rest for review with their impossible states and a replay that reaches each.
disable-model-invocation: true
argument-hint: "[path, entity or system, default: current project]"
---

# App Game State Fix

Target: `$ARGUMENTS`, or the current project root minus engine source, vendored and generated code when empty.

Adapted from @dannypostma: <https://x.com/dannypostma/status/2126101544710091187>

> Tobi's "scan this codebase for any implicit state machines and make it explicit" is an insanely good prompt to run on an old game codebase.

An **implicit state machine** in a game is a lifecycle whose legal states and transitions live only in the programmer's head: an `int state` compared to magic numbers inside `update()`, booleans on an entity (`isJumping`, `onGround`, `isAttacking`) that must agree, a countdown that flips a mode when it hits zero, an animation-finished callback that decides what the character does next. It works until two pieces drift and the game lands in an **impossible state**: jumping while grounded, attacking while dead, paused in the middle of a scene load. Players meet these as soft locks, stuck animations and glitches.

Old game codebases rarely have tests, so the pin is a **replay**: recorded input, fixed seed and fixed timestep, played headless, producing a trace of what the player would see and what gets saved. Same recording, same trace, before and after every change.

## Rules

- A frame is behavior. A transition that took effect on frame N, in a given update order, still does after the change. Enter and exit hooks often shift this by a frame; check it in the trace.
- Serialized state stays byte-identical: save files, recorded demos, replays and network messages. A machine whose representation is serialized converts only if a load-then-save round trip of existing data still matches; otherwise it goes to **For review** with the migration it needs.
- Engine assets (Unity Animator controllers, Godot scenes, Unreal blueprints, level files) are recorded, not hand-edited. Code that sets them by string, such as `animator.SetTrigger("Attack")`, is part of the machine.

## 1. Sweep for signals

Each hit is a lead, not a finding. Search every category:

- **Mode switches**: `switch (state)` or `if (mode == 3)` inside `update`, `tick`, `think` or `_process`, with states as magic numbers, `#define STATE_*`, loose ints or strings.
- **Entity flag clusters**: two or more booleans on one entity or component describing one lifecycle: `isJumping`/`isFalling`/`onGround`, `isAttacking`/`isHurt`/`invincible`, `isDead`/`respawning`.
- **Frame timers**: counters that drive transitions: `timer--; if (timer == 0) state = ...`, `invulnFrames`, `cooldown`, `stunTicks`, plus delta-time accumulators doing the same.
- **Animation-driven state**: animation-end callbacks, events on animation frames or the current animation name that decide gameplay state; Animator parameters and triggers set from code.
- **Coroutines and scripts**: `yield`/`await` sequences, cutscene and dialogue scripts, and Lua or other script tables that encode a sequence of states in control flow.
- **Global flow**: `gameState`, `paused`, `inMenu`, `loading`, `currentLevel`, `inCutscene` checked across many files; input routing by mode (menu, gameplay, dialogue, map).
- **AI behavior**: enemy and NPC `mode`, `aiState`, `target` + `alerted` + `lastSeen`, patrol, chase and flee with ad hoc transitions.
- **Persisted progress**: quest and story flags, bitfields, `hasKey`, `bossDefeated`, `chapter`, `storyStep`, and save fields that jointly encode one lifecycle.
- **Cascades**: events, messages, signals or collision callbacks that set state which triggers another in the same frame.
- **Explicit machines**: enum + exhaustive switch, state classes, an FSM or HFSM helper, behavior trees, Animator state machines. Record them as the baseline the codebase already has.

Done when every category has been searched in scope and every hit is a candidate or dismissed with a reason. Expect many: a game with only a handful of candidates usually means a category was skimmed, so re-run that category before moving on.

## 2. Reconstruct each machine

Group candidates by the lifecycle they encode; one machine may span code, scripts and assets. For each machine record:

- **Owner**: where the state lives (entity, component, singleton, save struct), by symbol name.
- **States**: the states the code intends, read from how it branches.
- **Transitions**: `event: from → to`, each citing the symbol that performs it. Events include input, collision, timer expiry, animation end, damage, scene load and script steps. Note the frame it lands on relative to the event and its place in the update order.
- **Impossible states**: every combination the representation allows but no intended state covers (n booleans allow 2^n; a timer still running in a state that ignores it counts).
- **Reachability**: for each impossible state, the input sequence or event order that produces it (two inputs on one frame, damage during an attack, pause during a transition, a timer that skips zero, death mid-cutscene), or "unreachable" with the reason, or "unknown" with where you looked.
- **Serialized**: whether the representation appears in saves, demos or network messages.
- **Fix shape**: one line, with what it improves on each axis below.

Pick the fix shape that improves all three axes and makes none worse:

- **Player**: no soft lock, stuck animation or glitch state a player can reach by accident.
- **DX**: the legal states and transitions read in one place, and the compiler or a check rejects an illegal combination.
- **AX**: an agent can list every state and transition from one greppable definition, so its next edit cannot add an illegal transition unnoticed.

Prefer the smallest shape that does it: derive the value instead of storing it, then an enum with an exhaustive switch, then a transition function every change goes through, then state classes or an FSM helper only when the machine has nested states and the codebase already uses one. Match the explicit machines recorded in step 1.

Order machines by risk: reachable impossible states that soft-lock or corrupt progress first, then persisted ones, then visual-only ones.

Done when every candidate is a machine record or merged into one, and every impossible state carries a reachability verdict.

## 3. Build the replay pin

Once per project, before the first conversion:

1. **Harness**: take the first that exists: the repo's test runner driving the game loop, the game's own demo or replay playback, a headless or server mode, the engine's test framework (Unity Test Framework play mode, Godot's headless `--script`, Unreal automation). None exists: build the smallest harness that steps the game loop with scripted input in the language's own tooling. A game that can only run inside the editor or with a display: convert nothing and list every machine under **For review** with what blocks a harness.
2. **Trace**: record per frame what the player sees and what persists, never the fields about to change: positions, velocities, the animation and frame playing, sounds and events emitted, score, and the bytes a save would write. A trace that dumps the old flags changes by construction and proves nothing.
3. **Determinism**: run the same recording twice on untouched code; the traces match byte for byte. If they differ, find the source (wall-clock delta time, unseeded RNG, hash-map iteration order, threaded physics). If fixing it needs a production change rather than a harness setting, convert nothing and list it under **For review**.
4. **Coverage**: write recordings until every transition from step 2 appears in some trace. A transition no recording can reach is noted under its machine.
5. **Red check**: in a scratch copy, break one transition (wrong target state, one frame late) and watch a trace diverge. A pin that stays green is fixed before going on.

Done when the harness runs headless, traces are deterministic, every reachable transition is covered, and the scratch break turned a trace red.

## 4. Make machines explicit

One machine per change, in risk order: one commit per machine in a git repo, otherwise note the diff beside its record. A machine with a reachable impossible state cannot be converted without changing behavior, so it waits for the user's decision in item 4. Convert the others now. For each:

1. **Convert**: replace the flags, magic numbers, or loose status with the chosen shape, route every transition through it, delete the old fields, and update every caller and every string an asset or script uses to reach it.
2. **Hold**: replay every recording; traces match the golden ones byte for byte, plus the build and type check. A serialized machine also passes its load-then-save round trip. A conversion that changes any frame is reverted and moves to **For review**.
3. **Golden traces stay fixed**: a trace is never re-recorded to make a conversion pass.
4. **Reachable impossible states**: write a recording that drives the current code into it, kept in the harness's expected-failure form so the suite stays green, and list it as a decision for the user: which legal state it should become. Some are load-bearing (speedrun tricks, a glitch players rely on, a bug a level design depends on), so don't pick silently. Once decided, convert that machine with steps 1 to 3, the new recording turned into a normal one and its trace re-recorded once, named in the hand-off.

Done when every converted machine has its old fields gone, its traces identical and its build green, and each reachable impossible state is either fixed on the user's decision or listed open with its recording.

## 5. Report

Per machine, in risk order: an ASCII state diagram and the record from step 2. Hand off with:

- **Fixed**: one line per converted machine: owner, shape chosen, and the recordings plus build that prove it.
- **For review**: every machine left implicit, worst first, each with the evidence seen and the decision needed (the reachable impossible state and its recording, the save migration it needs, the nondeterminism or harness gap that blocked it).
- **Harness**: how to run the replays, where the recordings and golden traces live, and what the trace leaves out.
- **Skipped**: areas not swept (engine source, assets that only the editor can read), and why.

Close with the count of implicit machines found, converted, and left, plus the explicit ones already there.
