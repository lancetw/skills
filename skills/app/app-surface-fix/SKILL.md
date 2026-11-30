---
name: app-surface-fix
description: Find every implicit attack surface in a codebase (entry points, sinks and trust decisions that exist by convention, default or side effect rather than by declaration), declare them in one inventory guarded by a test without changing behavior, and list each exposure for review with a local repro and the access decision needed.
disable-model-invocation: true
argument-hint: "[path or feature, default: current project]"
---

# App Surface Fix

Target: `$ARGUMENTS`, or the current project root minus vendored and generated code when empty.

Adapted from @theabdlmjd: <https://x.com/theabdlmjd/status/2126124415062524407>

> "scan this codebase for any implicit attack surfaces and make them explicit" will be an insanely good prompt to run on any codebase

An **attack surface** is any place where something outside a trust boundary reaches the code: sends input, triggers work, reads data or gains a capability. It is **implicit** when it exists by convention, default or side effect rather than by declaration: a framework mounting every file under `routes/`, a debug endpoint an env var switches on, a `message` listener with no origin check, a URL fetched from request input. Nobody listed it, so nobody reviews its guards, and the next change widens it unnoticed. **Explicit** means named in one greppable place with who can reach it, what input it trusts, and what guards it.

The goal is the inventory and the test that keeps it whole. Exposures found on the way are proven locally and reported, never fixed silently.

## Rules

- Prove reachability only against the local checkout: tests, or a local instance on localhost. Never send a request to a deployed, staging or third-party host.
- A secret in the code, config or history: report file and symbol, never the value, and flag it for rotation.

## 1. Sweep for signals

Each hit is a lead, not a finding. Search every category:

- **Entry points by convention**: file-system routing, controllers or handlers registered by decorator, glob or reflection, catch-all routes, server actions, resolvers a schema exposes, RPC methods exposed by name.
- **Listeners**: `postMessage` and `message` handlers, WebSocket and SSE, IPC (Electron `ipcMain`, Tauri commands), deep links and URL schemes, webhooks, queue consumers, jobs fed by external data, CLI arguments and env vars read at runtime.
- **Switches**: debug, admin or test behavior turned on by an env var, header, query flag, cookie or hostname; feature flags that skip a check; default credentials; dev-only middleware that can ship.
- **Sinks fed from outside**: shell or exec, `eval`, templates rendered from input, SQL built from strings, file paths from input (traversal, upload, archive extraction), outbound fetch to a URL from input, open redirects, deserialization (`pickle`, `yaml.load`, native object streams), regex from input, raw HTML (`innerHTML`, `dangerouslySetInnerHTML`, `v-html`).
- **Ambient trust**: auth that depends on middleware order or a parent router rather than the handler; trust in `X-Forwarded-*` or `Host`; checks only on the client; CORS wildcard or reflected origin; cookies without `HttpOnly`, `Secure` or `SameSite`; object access by ID with no ownership check.
- **Exposure by side effect**: static serving wider than meant (`.env`, `.git`, source maps), stack traces in responses, secrets or personal data in logs, listeners bound to `0.0.0.0`, a dependency's default endpoints (metrics, health with details, admin panels, profilers).
- **Build and CI**: install scripts, `curl | sh`, CI actions not pinned to a commit, CI steps that run untrusted pull-request input with secrets in reach.
- **Explicit surfaces**: route tables, OpenAPI specs, policy maps, CSP, allowlists. Record them as the baseline the codebase already has.

Done when every category has been searched in scope and every hit is a candidate or dismissed with a reason. A non-trivial app with only a handful of candidates usually means a category was skimmed, so re-run that category before moving on.

## 2. Record each surface

Group candidates by the entry they share; one surface may span router, middleware and handler. For each record:

- **Entry**: route, event or command name, and the convention or side effect that registers it, by symbol.
- **Reach**: who can get to it (anonymous network, signed-in user, admin, same-origin page, local process, CI), read from config and code, not assumed.
- **Trusts**: the input it accepts and each sink that input flows to.
- **Guards**: authentication, authorization, validation, origin check, rate limit, each citing the symbol that applies it, or "none".
- **Exposure**: a guard the reach calls for and the code lacks, with a verdict: "reachable" with the local repro path, "unreachable" with the reason, or "unknown" with where you looked.
- **Fix shape**: one line, with what it improves on each axis below.

Pick the fix shape that improves all three axes and makes none worse:

- **Security**: a reviewer sees each surface's reach and guards without tracing middleware or conventions.
- **DX**: one place lists every surface, and a surface added without an entry fails a test.
- **AX**: an agent can list every surface from one greppable definition, so its next edit cannot open one unnoticed.

Prefer the smallest shape: declare the surface in the inventory, then move its guard to the handler where it reads (a decorator or a schema at the boundary instead of middleware order), then replace the implicit registration with an explicit list. The inventory reuses what the codebase already has (route table, OpenAPI spec, policy map); only when it has none, add one beside the code it lists.

Order by risk: reachable exposures with anonymous reach first, then ones that touch persisted data or secrets, then local-only ones.

Done when every candidate is a surface record or merged into one, and every exposure carries a reachability verdict.

## 3. Make surfaces explicit

One surface group per change, in risk order: one commit per group in a git repo, otherwise note the diff beside its record.

1. **Pin**: test what each surface in the group does now, through its public interface with the repo's own runner: who gets in, who gets rejected, what input passes. See the tests pass on the current code. No runner in the repo: change nothing and list every surface under **For review**, since adding a runner is the user's call.
2. **Guard**: add the inventory entries and a test that lists the surfaces the app actually registers (router or registry introspection where the framework offers it, otherwise the registration patterns from step 1) and fails on any not in the inventory. In a scratch copy, register one unlisted surface and watch the test go red; a guard that stays green is fixed before going on.
3. **Convert**: make registration and guards explicit without changing who gets in, and update every caller. Re-run the pinned tests unchanged plus the type check; both stay green. A conversion that turns anything red is reverted and moves to **For review**.
4. **Exposures**: closing or narrowing access (adding auth, dropping a debug route, tightening CORS, rejecting input that used to pass) changes behavior for someone, so it waits for the user. Write a test that drives the exposure on the local code, kept in the framework's expected-failure form (`pytest.mark.xfail(strict=True)`, `test.fails`) so the suite stays green, and list the decision: who should reach it, and what it should reject. Once decided, fix it with steps 1 to 3, that test turned into a normal one.

Done when every surface in scope is in the inventory, the guard test is green and went red on the scratch copy, every conversion holds its pinned tests and type check, and each exposure is fixed on the user's decision or listed open with its test.

## 4. Report

Start with an ASCII map: trust boundaries, the entries crossing each, and the sinks they reach. Then hand off with:

- **For review**: every open exposure, worst first, each with reach, the missing guard, its expected-failure test, and the decision needed; then surfaces left implicit and why.
- **Fixed**: one line per surface group: entry, the shape chosen, and the pinned tests plus guard test that prove it.
- **Secrets**: location only, each flagged for rotation.
- **Skipped**: areas or categories not swept, and why.

Close with the count of implicit surfaces found, declared, and left, open exposures, and the explicit surfaces already there.
