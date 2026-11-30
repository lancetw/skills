---
name: app-docker-cache-fix
description: Find what invalidates a project's Docker build cache (instruction order, a wide build context, volatile args, missing cache mounts), measure which instructions re-run after each kind of small change, reorder and narrow the safe ones so an edit rebuilds only the layers it touches with an equivalent image, and list the rest for review.
disable-model-invocation: true
argument-hint: "[Dockerfile, compose file or directory, default: current project]"
---

# App Docker Cache Fix

Target: `$ARGUMENTS`, or every Dockerfile and Containerfile in the current project minus vendored code when empty.

Adapted from @DanielLockyer: <https://x.com/DanielLockyer/status/2127105345688359231>

> Review my Dockerfile and optimise it for layer caching. Minimise invalidation so small changes don't force full rebuilds

A layer is rebuilt when its instruction, its inputs or any layer above it changed. **Invalidation** is a rebuild the change did not need: a README edit that reinstalls dependencies because `COPY . .` sits above the install, a build-date `ARG` that busts every layer under it. The fix is ordering and narrowing, never a different image: the image after the change holds the same files, metadata and behavior as before.

## Rules

- **The judge is which instructions re-ran, not seconds.** Time is noisy; the rebuilt list is not. Name an instruction by what it does (`RUN npm ci`), since step numbers shift when you reorder. Work is what counts: `RUN` and `ADD <url>` re-runs; an extra `COPY` that splitting adds is cheap.
- **Baseline and result are the same measurement**: same builder, same base image digest, same scenarios, same context copy.
- **Local only.** Never push an image, write to a registry cache, or prune the user's build cache. Measure on a builder this skill creates (`docker buildx create --name <unique> --driver docker-container`) and remove it at the end (`docker buildx rm <name>`).
- **Scenario edits go in a copy of the build context** made with `cp -R`, not a git checkout: untracked files enter the context today and change the build.
- A secret that reaches the context or a layer (`.env`, keys, an `ARG` or `ENV` holding a token): report file and instruction, never the value, and flag it for rotation.
- No Docker daemon or BuildKit: change nothing and list every candidate under **For review**.

## 1. Sweep for signals

Each hit is a lead, not a finding. Search every category:

- **Order**: a wide `COPY . .` or `ADD` above a dependency install; system packages installed after the app copy; instructions that change rarely sitting below ones that change often.
- **Context**: no `.dockerignore`, or one missing `.git`, `node_modules`, build output, test reports, logs, local env files; a context root wider than the build needs.
- **Volatile inputs**: `ARG`/`ENV` for build date, git SHA or version declared early; `ADD <url>`; `RUN` that fetches the network without a pinned version; files the build tool regenerates every run.
- **Install shape**: manifests and lockfiles not copied alone before the install; no BuildKit cache mount (`RUN --mount=type=cache`) for the package manager; `apt-get update` in its own `RUN`; installs without a lockfile.
- **Stages**: one stage holding build tools, tests and runtime; stages that copy the whole context when they need one directory; `COPY --from` of a whole stage.
- **How the build runs**: compose `build:` blocks, bake files, Makefile and CI build commands, their `--build-arg`, `--no-cache`, `--cache-from`/`--cache-to` and target. They decide what invalidates as much as the Dockerfile does.
- **Already good**: ordering, ignores and cache mounts done right. Record them as the baseline the project already has.

Done when every category has been searched for every Dockerfile in scope and every hit is a candidate or dismissed with a reason.

## 2. Measure the baseline

Per Dockerfile and build target, as the project's own build command runs it (its args, target and context):

1. **Scenarios**: write the small changes a developer makes daily: one line in an app source file; a file the image does not need (README, docs, tests when the image skips them); one dependency bump in the lockfile; a change to the last stage only. Add the ones this project's history shows (`git log --stat` on the paths that change most).
2. **Run**: build cold once on the dedicated builder, then per scenario: apply the edit to the context copy, build with `--progress=plain`, record the rebuilt list, restore the copy. An instruction re-ran when its `#N [stage n/m] <instruction>` header has no `#N CACHED` line; skip `FROM` and `[internal]` steps. Record wall time beside it as information.
3. **Noise floor**: build the untouched Dockerfile cold twice (`--no-cache`) and compare the two images: every filesystem entry's path, mode, owner and sha256 (`docker create` + `docker export` into a lister), plus `docker image inspect` Config. Paths that differ here (package-manager logs, timestamps baked into files) are the only ones the equivalence check may ignore.

Done when each scenario has a rebuilt list, the noise floor is written down, and at least one scenario shows an invalidation it did not need (otherwise report that the cache is already tight and stop).

## 3. Fix, one Dockerfile at a time

Pick the fix that improves all three axes and makes none worse:

- **Build**: a scenario rebuilds only the instructions its edit touches.
- **DX**: a one-line source edit rebuilds in seconds locally and in CI.
- **AX**: an agent's edit, build and test loop pays only for the layer it touched, and `.dockerignore` plus the instruction order read as the list of what enters the image.

Prefer the smallest shape: reordering (manifests and lockfile copied alone, install, then source; volatile `ARG` moved to the last stage that reads it), then a cache mount for the package manager, then splitting stages. A `.dockerignore` entry is safe only for a path no `COPY` brings into the image; under `COPY . .` every entry removes a file from the image, so it goes to **For review**. For each Dockerfile:

1. **Red check**: in a scratch copy, drop one file from the image or change one file's mode, and confirm the equivalence check from step 2 reports it. A check that stays green is fixed before going on.
2. **Change** the Dockerfile or `.dockerignore` and every compose, bake, CI or script line that depends on a stage name or path you touched.
3. **Hold**: rerun every scenario on the same builder; no `RUN` or `ADD <url>` re-runs in a scenario where the baseline had it cached, and at least one scenario loses one. Build the result cold and compare it with a cold build of the old Dockerfile using the step 2 lister: every difference is in the noise floor, or is the Dockerfile or `.dockerignore` itself copied in by `COPY . .`. Config is identical. Run the project's container smoke test or its test suite inside the image when it has one.
4. **Commit** one Dockerfile per commit in a git repo, otherwise note the diff beside its record. A change that fails the hold is reverted and moves to **For review**.

These go to **For review** instead of being changed: anything the equivalence check shows changes image content (dropping a secret or test file from the image included), base image tag or digest changes, CI or registry cache settings, installs without a lockfile, and moving secrets to `--mount=type=secret`.

Done when every candidate is fixed with its hold passed, or listed for review with its reason.

## 4. Report

Per Dockerfile: an ASCII stack of its layers marking which scenarios invalidate each, before and after. Then hand off with:

- **Fixed**: one line per Dockerfile: shape chosen, each scenario's rebuilt list before → after with the wall time, and the equivalence check that held.
- **For review**: worst invalidation first, each with the scenario that shows it and the decision needed.
- **Secrets**: location only, each flagged for rotation.
- **Skipped**: Dockerfiles, targets or build paths not measured, and why.

Close with the count of Dockerfiles measured and fixed, instructions no longer rebuilt per scenario, and items left for review. Confirm the dedicated builder was removed.
