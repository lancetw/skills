---
name: dare
description: Rewrite a tame task prompt into a "delusional" one — one axis pushed an order of magnitude past what the request settles for (100x faster, half the code deleted, every past bug as a property test, every implicit invariant proved or broken), locked to a hard invariant, an outside judge and an honest floor — and hand back the prompt without running it. Use when the user asks to 10x or 100x a prompt, make it delusional, bolder or more aggressive, says 「更狂一點」「目標拉高十倍」「大膽一點」, or hands over an incremental ask ("make it a bit faster", "clean up some dead code", "add a test for this bug") and asks how to push it. For aiming at the outcome, an expert's method or other fields instead, use aim.
license: MIT
---

# Dare

Adapted from @poteto: <https://x.com/poteto/status/2126754224843473374>

> your prompts should feel a little delusional
>
> - make this 100x faster
> - delete half the codebase without breaking anything
> - turn every bug we've ever fixed into a property test
> - find all implicit invariants, formally prove them or find counterexamples

A tame target gets tuning; an absurd one forces a different method. A 20% speedup gets a cache; 100x needs a profile and a new algorithm, or a layer deleted. Each of the four lines also carries its own judge: "without breaking anything", "property test", "prove or find counterexamples". The absurd target is safe only with that judge attached; without it the model reports a win it never measured.

**The rewritten prompt is the deliverable. Do not run it**: running it is a new request the user makes after reading it. To run a dared target on a codebase, the user types `/app-dare-fix`.

## Modes

| Mode | Tame ask | Dared | Judge it carries | Cheat the invariant must block |
|------|----------|-------|------------------|-------------------------------|
| Magnitude | make it faster | 100x on one named metric | benchmark against the baseline, same outputs | caching the benchmark input, dropping work the output needs |
| Subtraction | clean up dead code | delete half the code, dependencies or steps | the full test suite, behavior unchanged | deleting or weakening tests |
| Sweep | add a test for this bug | every bug ever fixed becomes a property test | each test red on the pre-fix commit, green on HEAD | tautological properties that pass on both |
| Proof | check the edge cases | every implicit invariant proved or broken | checker or fuzzer output; each counterexample replays | listing only trivially true invariants |

## Workflow

1. **Read** — name the axis the request already moves along (speed, size, coverage, rigor) and the tame ceiling it settles for. Glance at the workspace for the baseline: the benchmark and its current number, line or dependency count, how many fix commits `git log` holds, the test suite. The task itself waits.
   Done when: axis, ceiling and a measured (or measurable, with the command) baseline are each concrete.

2. **Dare** — pick one mode; two only when one feeds the other (sweep, then subtract under the new tests). Set the target an order of magnitude past the ceiling, as a number (100x, half, 10 ms) or a universal quantifier (every, all, zero). Same axis, no new features.
   Done when: the target is a number or a quantifier, with the baseline it is measured from.

3. **Invariant** — what must stay true so the target cannot be hit by cheating: outputs identical on a named corpus, public API unchanged, no test deleted or weakened. Name the cheat from the table this mode invites and block it.
   Done when: the invariant names something a check could break.

4. **Judge** — the outside check, fixed before work starts, and its pass bar: a benchmark command and number, the test suite, red-on-old and green-on-new for each swept bug, a prover or fuzzer with counterexample replay. Never the model's own reading of its work.
   Done when: the judge is a command or artifact plus a threshold.

5. **Floor** — the absurd target may hit a real wall: I/O bound, Amdahl's law, code that is proven needed. The prompt says to stop at the wall with the evidence (profile, lower bound, the failing test that keeps the code) and report the measured result against the baseline. A verified 8x beats a claimed 100x.
   Done when: the prompt names what counts as wall evidence.

6. **Rewrite** — one prompt in the user's voice: target, baseline, invariant, judge, floor. It assumes a computer that can run the code; access that does not exist yet becomes its first step or a named blocker.
   Done when: the checks below pass.

## Reply

```
Axis:      <axis> — tame ceiling: <what the request settles for>
Dare:      <mode>: <baseline> → <target>
Invariant: <what stays true; the cheat it blocks>
Judge:     <command or artifact + threshold>
Floor:     <what counts as wall evidence>

<the rewritten prompt, in a fenced block, ready to paste>
```

Keep the five labels as written; write the lens lines in the conversation's language and the prompt in the language of the user's original prompt.

## Checks

- The target is a number or a quantifier; "dramatically", "world-class" or "much faster" fail.
- Baseline and target are the same measurement: same command, same cache state, same inputs. A wall the baseline already shows above the target (process startup, a network round trip) goes in Floor.
- The judge is fixed before work starts and is not the model.
- The invariant blocks this mode's cheat from the table.
- One axis; everything else in the user's scope stays as asked.
- No line would still read true pasted under a different prompt; rewrite any that would.
