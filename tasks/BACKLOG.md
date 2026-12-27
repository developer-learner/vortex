# BACKLOG.md — triaged work

## Canonical pending-work register

- [x] **Clean answers and clear failures (v76–v79).** See DECISIONS.md. Not
  covered: thinking inside streamed answers, a model that stalls mid-answer.
- [x] **Exact-model streaming error-body read (found in v74 review; fixed v76).** In
  `src/vortex/app.py`'s exact-model streaming path (`POST /v1/chat/completions`
  with `stream=True`), `await upstream.aread()` on a non-200 upstream status
  runs outside `try/except/finally`: if the upstream drops or times out while
  sending the error body, `upstream` and `client` leak and an unhandled
  `httpx.RequestError`/`ReadTimeout` escapes as a 500.
- [x] **Automatic model selection (`model: "auto"`, v72–v75).** Random routing
  across loaded, verified models without active ops and not dropped in memory
  (`residency.view(...) is not False`), `503 no_model_loaded`, failover on
  connection errors and non-200 replies (returning the last HTTP error if all
  fail, `502` if all transport errors), `504` without retry on read timeouts,
  `X-Vortex-Model` header + non-streaming JSON `"model"` rewrite, and full
  client/response cleanup. Capability-based routing (images, long text, speed)
  remains deferred pending owner decision.

- [ ] **Context limits, known gaps (v67).** vMLX enforces a memory-based prompt
  cap it does not publish, so its estimate can be too high; an estimate for
  llama.cpp ignores `--parallel`; testchat reads `ctx_size` only and shows an
  estimate unmarked (`ctx_source` is there for it to use).
- [x] **Client model identity, Vortex portion (v53).** Discovery metadata
  and optional identity precondition on chat, including streaming. Client
  adoption remains separate work in Testchat and SW Dev Blueprint. Keep
  original selections across refresh, pause on mismatch and require an
  explicit choice to switch. Model slots and startup isolation remain separate.

> Reconciled by **Codex (GPT-5), 2026-08-23** against the current Blueprint,
> Vortex, and Testchat trees; refreshed after Testchat's final adoption proof.
> This is the deduplicated current list. All
> agent-authored entries below remain untouched as historical source notes;
> where a historical note conflicts with current repository state, this
> section controls status.
>
> **Current execution checklist:** `tasks/TODO.md` is the concise, ordered
> projection of the unchecked work below, with cost, blockers, dependencies,
> and completion conditions. This file remains the detailed status/history
> authority.

## Status summary — through v35 + D-186 (2026-09-23)

> **2026-09-23 refresh:** frozen spec **v35** on `origin/main`; 144 tests,
> CI + swbp-guard green at `2f46a09`. Shipped since v26: v27–v29 Stop Vortex,
> v30 anneal-probe model id, v31 RAM display parity, dashboard endpoint column,
> nemotron + Splash/mtplx catalog entries, v32–v35 discovered-models, and the
> D-186 migration (Vortex is now builder-targeted; no control plane). Item **4**
> is superseded by TODO **R1** (first real milestone under `swbp orchestrate`).
> `tasks/TODO.md` has the prioritized table (criticality / cost / kind).

## Status summary — through v26 (2026-09-01)

> The SOLID/async audit remediation is complete and on `origin/main` at **v26**
> (`06adaa9`), green through the local suite (115), the push release-gate (538
> control-plane selftests), and GitHub CI (lint / type / tests / coverage).
> Items are numbered per the canonical register below.

**Done — SOLID/async audit remediation (shipped across v22–v26):**

- [x] Proxy **alias remap** — a client's `public_id` reaches the runtime as its
  `upstream_alias`, on both the streaming and non-streaming paths.
- [x] **Readiness truthful for adoption** — an identified-but-unhealthy adopted
  process is never advertised ready; verification is a load/adopt-time anneal,
  not a per-read probe (guarded so steady-state reads issue zero probes).
- [x] **Identified-runtime admission accounting** — an identified,
  RAM-consuming but unverified runtime still counts for eviction/admission.
  Uncertain/unidentified occupancy is a separate pending policy below.
- [x] **Failed-startup cleanup** — a failed spawn terminates its own process and
  drops its sidecar, so a retry cannot adopt the corpse.
- [x] **Streaming upstream-status preservation** — an upstream 4xx/5xx on a
  streaming request no longer surfaces as a 200 event-stream.
- [x] **CLI bounded/normalized failures** — poll deadline, controlled exit codes
  (no tracebacks), real `--wait`/`--no-wait`.
- [x] **Dashboard failure-visibility** — empty `catch` handlers replaced with a
  visible `#uierror` surface; and (v26) routine polls no longer clear an error
  the operator needs to see — only a user action or a completed operation does.
- [x] **Dashboard per-model endpoint column** — loaded models show
  `localhost:<port>` in an Endpoint column; clicking copies the full
  `/v1/chat/completions` URL for pointing external clients at the runtime.
  Reads the existing catalog `port`/`chat_endpoint` fields; UI-only. Increment
  toward roadmap milestone 2 (UI).
- [x] **Catalog construction invariants** (unique non-null ports) + **operation
  store** atomic snapshot + bounded retention (prerequisites).
- [x] **Async-202 unified single-slot worker (v24/v25)** — one Manager-owned
  slot, prompt `202`+operation; `BusyError`→`409` on a conflicting concurrent
  mutation (never silently queued); exact duplicate → the existing operation;
  every background exception drives the operation to terminal `error`. The
  dual-path `load_async`/`unload_async` is removed. Blind-authored concurrency
  oracle is in the frozen suite.

**Done — earlier register items:** 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 14,
15; the three v14 tooling gaps (model-id stamp, coder archive, `fault_role`);
the v14 engine-wrapper-inventory milestone; and the continuous-readiness
decision (session-latched behavior accepted without code on 2026-09-01).

**Pending:**

- [ ] **Fail-safe admission under uncertain occupancy** *(P1 product decision)*
  — Manager admission is serialized for Vortex mutations, but a non-target
  catalog entry with `SCAN_UNKNOWN` and no prior status, or an unidentified
  occupant with a missing/invalid sidecar, is excluded from `all_ready()` and
  can undercount catalog-associated RAM. Choose: refuse, conservatively count
  its catalog estimate, add actual host-available memory as a bound, or a
  documented combination. See `tasks/TODO.md` T1. Decision note prepared at
  `tasks/T1-admission-decision.md` (recommendation: conservatively count the
  catalog estimate for uncertain non-target entries); awaiting the policy choice.
- [x] **4** — ~~Vortex D-168 live-fire~~ — superseded 2026-09-23 by D-186 (no
  in-app plane). Successor: TODO **R1**, one real milestone via `swbp orchestrate`.
- [ ] **R1** — first real milestone under `swbp orchestrate` (P0; gates
  Blueprint stage F).
- [ ] **13** — model-specific Git provenance (CEO decision).
- [ ] **16** — `LLM_ENDPOINT` cutover to `:9000/v1/chat/completions` (phase 4).
- [ ] **17** — provisioning/tuning v2 + vmlx live exercise (memory-blocked;
  needs the CEO to free RAM and drive from outside the session).
- [ ] **18** — CEO-approved mature OSS adoption subject #2.
- [ ] **19** — `vortex ctx-tune <model>` build / no-build decision.
- [ ] **Starlette TestClient deprecation warning** (P3 cosmetic) — suite is
  green; one dependency-migration warning remains. Investigated 2026-09-01: it
  is a `StarletteDeprecationWarning` (httpx → httpx2) from `fastapi/testclient.py`
  (third-party); the proper fix is a dependency migration (httpx2 2.12.0) → a
  maintenance milestone (CEO approval), not ad hoc.

### P0 closure — release repaired; one strict live-fire proof remains

1. [x] **Blueprint — repair and prove the D-168 release.** The original 47
   failures and the child-only defects subsequently exposed by Vortex and
   Testchat are repaired. Blueprint's exact full suite is green at **490/490**
   on published ref `3d5a5e6`; the copied-child whole-entrypoint, child-cwd,
   child sandbox-mount, current one-file brief, and per-task mypy boundaries
   all have regressions.
2. [x] **Blueprint — prevent another unverified publication.** The pre-push
   release gate checks the exact commit being published in an isolated copy,
   fails closed for an unavailable SHA, and has dogfooded every corrected
   Blueprint publication.
3. [x] **Blueprint → Vortex — publish and adopt the corrected successor.**
   Vortex advanced through `2a32945`, then adopted the final published
   Blueprint `3d5a5e6` in `8f8984e`; both manifest checks are green. Its
   inherited **490/490** suite was green at `5d4969c`; the final adoption adds
   the copied-child regression that Testchat subsequently proved.
4. [ ] **Vortex — collect the remaining D-168 live-fire evidence.** The
   mechanism, non-dry-run, child-tree, and VM proofs are complete. Blueprint
   was advanced from `6f8b6e8` to `9d431cd` during the real v4 run and the run
   remained pinned to `6f8b6e8`, but that run later halted on unrelated
   planning/product defects. The strict proof still owed is one successful
   real multi-task run that crosses a mid-run Blueprint advancement and records
   the unchanged starting plane SHA in both its success commit and metrics.

### P1/P2 — product and control-plane hardening

5. [x] **Vortex — fix the dashboard conflict card.** Spec v10 success
   `5f32f10` includes the real model-load `409` detail path, clears the card on
   success, and removes the dead `GET /api/status` `s.conflict` read. The
   complete frozen suite is green at **36/36** and whole-source mypy is green.
6. [x] **Vortex — close M1 review and reconcile status docs.** Conductor
   browser QA and status-document reconciliation are complete. CEO live
   acceptance followed on 2026-08-23: dashboard load/unload was exercised and
   reported working, closing the D-44 human acceptance boundary.
7. [x] **Blueprint — execute D-161's report-only oracle-strength measurement.**
   Completed in `492b8f0`; report and raw mutant results are under
   `docs/research/` and the runner is regression-tested.
8. [x] **Blueprint — A/B the denser EM diagnosis brief** against archived
   diagnosis transcripts. Completed in `2eb2809`; the dense wording was not
   shipped because both variants exposed the same missing transient verdict.
   The follow-up taxonomy is also complete: D-169 shipped at Blueprint
   `5d4969c` with positive-evidence-only classification and a hard
   operator-review halt—no automatic retry, re-probe, plan change, or TPM
   escalation. Vortex adopted that exact ref in `2a32945`; its inherited
   control-plane suite is green at 490/490.
9. [x] **Blueprint — validate the first organic two-strike ladder climb.**
   CLOSED 2026-09-03 by CEO acceptance of the uninterrupted Testchat v115 run:
   T1/T3 each struck twice, produced schema-valid `brief_wrong` diagnoses and
   materially revised briefs, reached caps-exhausted TPM bundles, halted, and
   subsequently completed through v116/v119 within the D-69 budget.
10. [x] **Blueprint — finish the pending D-44/Rule-5 acceptance wording.**
    Reconciled in `3225106`; D-44 remains a human acceptance gate, not a test
    claim.
11. [x] **Blueprint — live-probe D-47's OpenCode permission behavior** for
    glob-versus-compound-command matching. Completed in `f3a2ba1`; evidence is
    recorded in `docs/research/2026-08-22-d47-permission-probe.md`.
12. [x] **Blueprint docs — close stale Linux-VM acceptance bookkeeping.**
    Completed in `3380371` using the unattended Vortex milestone evidence.
13. [ ] **Blueprint → Vortex — decide model-specific Git provenance.** If
    approved, use a trusted commit broker, author/committer separation,
    provenance trailers, prompt/reply hashes, and pipeline attestation; an
    author label alone is not reliable attribution.

20. [ ] **Vortex — declare the `mtplx quickstart` CLI as a D-56 external.**
    v49/v50 rely on `--model`, `--host`, `--port`, `--model-id` (checked live
    2026-12-04, mtplx 2.13.3) with no frozen capture. Add
    `external:mtplx-quickstart-cli` (probe `mtplx quickstart --help`) at the
    next behavioral freeze that touches MTPLX.
21. [ ] **Blueprint — `validate-plan.py --repair-closures/--repair-contracts`
    crash on a non-object plan.** Vortex run 3 (2026-12-04): an EM reply that
    was a bare JSON list raised `AttributeError: 'list' object has no attribute
    'get'` before the gate's correct "plan must be a JSON object" rejection.
    Fail with the gate message instead of a traceback.

### P3 — roadmap and CEO-gated work

14. [x] **Testchat — adopt the current control plane first.** Testchat adopted
    published Blueprint `3d5a5e6` in `e831315`; both manifest checks and the
    complete inherited suite are green at **490/490**. Adoption evidence is
    recorded in `bb8f7cd`, published on Testchat `main`.
15. [x] **Vortex/Testchat — roadmap phase 3:** recut Testchat onto Vortex's
    universal surface. DONE 2026-09-02: the v115 build, v116 brief-only
    refreeze, and v119 success (`aa3deea`) completed the migration contract.
16. [ ] **Vortex/Testchat — roadmap phase 4:** cut `LLM_ENDPOINT` over to
    `http://127.0.0.1:9000/v1/chat/completions`.
17. [ ] **Vortex — roadmap phase 5:** provisioning and tuning v2, including a
    real vmlx load → ready → proxy → unload exercise.
    Status 2026-08-26: the vmlx path is live-verified up to the memory gate —
    `POST /api/models/vmlx-dsv4-configi-mlx/load` → 409 `required_gb: 100.8`,
    `eviction_candidates: [mlx-community--Qwen3.8-27B-4bit]`, pre-spawn (port
    8104 never bound, no vmlx process). The full exercise is memory-blocked in
    a sharper sense than "a slot is free": the sole eviction candidate is the
    4-bit model serving the working session (unloading it kills the session),
    and physical RAM (≈62 GB baseline + 100.8 GB ≈ 163 GB > 128 GB) would swap
    even after eviction. Needs the CEO to free ~35 GB+ of app memory and drive
    the exercise from OUTSIDE the session (or switch the session's model first).
18. [ ] **Vortex — choose and run CEO-approved mature OSS adoption subject #2.**
19. [ ] **Vortex — decide whether to build `vortex ctx-tune <model>`.**

22. [ ] **Vortex — "consistent model labels" milestone (CEO, 2026-12-04).**
    MTPLX entries added by v50 show the folder name as display name, no quant
    label, a `<owner>--` public-id prefix and no publisher. First ratify the
    existing labeling policy (how LM Studio / added entries get display name,
    quant and publisher) into the PRD so the TPM can see it (D-63), then apply
    it to MTPLX packs. Pack facts captured 2026-12-04: Inkling is NVFP4 with
    `mtplx-pack.json` display name; Qwen3.6/3.8 Quality 8-bit; Qwen3.8 Speed
    4-bit with 74 layers at 8-bit; only Inkling ships `mtplx-pack.json`.
    **Extended 2026-12-04 (Qwen4 onboarding):** add the LM Studio GGUF case.
    Fixture: Add on `unsloth/Qwen4-35B-A3B-GGUF` (UD-Q8_K_XL) produced public
    id `ud`, `publisher: null` and a folder-derived display name. The spec
    must state the expected public id, publisher (`unsloth`), display name
    and quant (`UD-Q8_K_XL`) for that listing.
23. [ ] **Vortex — v49 deferrals.** The Status screen's mtplx wrapper version
    (still resolves the MTPLX.app 2.11.3 copy first); repointing the shipped
    Qwen MTPLX config entry at `/opt/homebrew/bin/mtplx` (config edit);
    extra MTPLX model folders (`mtplx folders`).

Items 24–29 come from Qwen4-35B-A3B onboarding (2026-12-04). Repo behavior was
checked against the code. The outage length, interrupted runs, engine
responses and throughput are operator-reported observations from that session,
not reproduced here. Delivery order: **#24 → #27 → #26**; decide #25 in
parallel; #26 and #28 may share a milestone but keep separate acceptance tests,
so Splash work can't delay a working llama.cpp entry.

24. [x] **P1 · Vortex — stay available when a local catalog entry is invalid.** DONE v56 (2026-12-13), `63f2e67`.
    `load_catalog` validates the whole merged catalog at once, so one bad row
    in `config/catalog.local.json` stops startup. Observed: a hand-added entry
    reused port 8001 (already `mtplx-qwen38-27b-optimized-quality`), and Vortex
    exited with `merged catalog invalid: duplicate port 8001` until the row
    was fixed. Add already picks an unused port and `Catalog.add` rejects
    duplicates; the gap is **startup**. Spec: define which entry wins a
    collision, serve the healthy entries, show the rejected row and its reason
    on the dashboard, and keep the rejected row on disk when later edits are
    saved.
25. [ ] **Decision first · Vortex — protect active workloads during restart.**
    The dashboard already warns that Restart unloads all models, but
    `POST /api/restart` terminates ready models and returns their ids only
    afterwards. Observed: restarts unloaded `Qwen3.8-27B-MLX-8bit` twice on
    2026-12-04 (once mid–test run). Decide whether API callers must see the
    affected ids and confirm before termination. Record restart continuity
    (re-adopting running servers; see the retired sidecar-reconcile item) as a
    separate design decision. The `409` while an unload is in progress is an
    intentional guard, not a bug. P1 applies to the workload-interruption risk
    only.
26. [x] **P1 (Qwen4 onboarding) · Vortex — generate a working llama.cpp launch
    configuration.** DONE v61 (2026-12-13), `c24cabd`. Add uses `RUNTIME_BINARIES["gguf"]`
    (`/opt/homebrew/bin/llama-server`) and generates only `-m`, host and port.
    Observed: Homebrew llama.cpp 1.1.0 fails on Qwen4
    (`unknown pre-tokenizer type: 'qwen4'`); a source build
    (`~/src/llama.cpp`, 1.1.1-dev `8b42ea7`) works. Spec: an operator-configurable
    binary; a smoke test that loads the first shard of a split GGUF and serves
    one request. Specify vision (`--mmproj`), MTP (`--spec-type draft-mtp`) and
    context separately, so basic load success is distinguishable from feature
    support. Reference launcher:
    `~/.lmstudio/models/unsloth/Qwen4-35B-A3B-GGUF/start-qwen4.sh`.
27. [x] **P2, do next · Vortex — resolve and verify the actual GGUF file before
    Add.** DONE v58 (2026-12-13), `20fc923`. The LM Studio index joins `models_root` to the path LM Studio reports
    (`discovery.lmstudio_model_paths`); it doesn't strip a publisher
    explicitly, yet the Qwen4 entry pointed at
    `~/.lmstudio/models/Qwen4-35B-A3B-GGUF/…` while the files are under
    `~/.lmstudio/models/unsloth/Qwen4-35B-A3B-GGUF/…`. Spec: capture the failing
    `lms` listing as a regression fixture; resolve it to the existing first
    shard; Add and Add New must both report a missing or ambiguous file before
    persisting an entry.
28. [ ] **P2 · Vortex — Add can create a Splash entry alongside a llama.cpp
    entry for the same model.** Coexistence is an acceptance criterion, because
    duplicate detection currently considers source paths. Captured working
    config (hand entry `qwen4-35b-a3b-splash`, port 8301, Splash 1.7.6):
    `splash serve --model local/qwen4-35b-a3b --model-dir <UD-Q8_K_XL dir>
    --mmproj <mmproj-F16.gguf> --draft-model
    ~/.lmstudio/models/RadixArk/Qwen4-35B-A3B-Dflash2 --port 8301
    --max-context 128K`; upstream alias `local/qwen4-35b-a3b`. With local files
    Splash doesn't fetch the draft itself, so `--draft-model` is required.
    OpenCode stalled when the default `owner/repo:VARIANT` id was used and
    worked with `local/qwen4-35b-a3b`. Local observation, benchmark conditions
    not yet recorded: about 2× llama.cpp decode on the same Q8 files.
29. [ ] **P3 · Vortex — normalize the thinking-off request for verified
    runtimes.** Observed: Splash 1.7.6 rejects `reasoning_effort: "off"`
    (`invalid reasoning_effort`) and accepts `"none"`; llama.cpp `8b42ea7`
    accepts `"off"`. Spec: capture one accepted and one rejected request per
    installed engine version; define one client-facing value; translate it only
    for the affected runtime; pass omitted and unrelated values through
    unchanged.

## Parallel worktree execution map

> Item numbers refer to the canonical register above. A bucket is the merge
> unit: work inside one bucket stays together because it shares files or one
> evidence chain. Buckets in the same wave may run concurrently in separate
> worktrees. The stated ownership boundaries prevent avoidable merge conflicts.

### Wave A — four independent buckets can start now

| Bucket | Suggested worktree branch | Items | Exclusive ownership / completion boundary |
|---|---|---:|---|
| **A1 — D-168 core repair** | Blueprint `fix/d168-suite` | 1 | `scripts/orchestrate.sh`, extracted harnesses, affected selftests, and the D-168 correction-log row. Complete only at **469/469 green** (or the current collected total if it legitimately changes). |
| **A2 — publication enforcement** | Blueprint `fix/release-verification-gate` | 2 | CI/release/pre-push enforcement plus its own focused tests. It may be developed while A1 is red, but cannot be enabled or called proven until rebased onto A1 and the exact full suite is green. |
| **A3 — evidence and doctrine** | Blueprint `chore/open-evidence` | 7, 8, 10, 11, 12 | D-161 report, EM-diagnosis A/B, D-44 wording, D-47 live probe, and stale Linux-VM bookkeeping. Own research outputs and doctrine/docs; do not edit D-168 runtime or harness files. |
| **A4 — Vortex M1 close-out** | Vortex `docs/m1-closeout` | 6 | CEO browser findings and status-document reconciliation. Do not edit `tasks/BACKLOG.md`; the canonical/history register stays integration-owned. |

Item 9 is not a worktree job: it remains an **observation trigger** until a
real run organically reaches the second-strike consult path.

### Wave B — one serialized Blueprint integration lane

1. Merge/rebase **A1** into a clean Blueprint integration worktree.
2. Rebase and merge **A2** onto it.
3. Run the exact full selftest suite from that combined tree.
4. Publish one corrected successor only after the combined tree is green.

**A3** may merge before or after this lane if its ownership boundary remained
clean; it does not gate publication. **A4** is entirely independent.

### Wave C — adoption fan-out after the corrected Blueprint is published

| Bucket | Suggested worktree branch | Items | Dependency |
|---|---|---:|---|
| **C1 — Vortex adoption** | Vortex `chore/adopt-d168-closure` | 3 | Corrected Blueprint ref from Wave B. Regenerate and verify both manifests. |
| **C2 — Testchat adoption** | Testchat `chore/adopt-current-plane` | 14 | Same corrected Blueprint ref. A separate worktree avoids Testchat's current dirty `main` file. |

C1 and C2 are independent and can run at the same time because they are in
different repositories. Neither should adopt the known-red `042a74e` as the
final closure ref.

### Wave D — two product milestones can run in parallel after adoption

| Bucket | Suggested worktree branch | Items | Dependency / evidence reuse |
|---|---|---:|---|
| **D1 — Vortex conflict milestone + live proof** | Vortex `milestone/conflict-card` | 4, 5 | C1. Use the conflict-card milestone as the real multi-task D-168 live-fire run; advance Blueprint mid-run and capture the plane SHA instead of scheduling a second proof run. |
| **D2 — Testchat universal-surface recut** | Testchat `milestone/vortex-recut` | 15 | C2. Keep endpoint cutover out of this worktree so the recut remains independently testable. |

### Wave E — intentionally serialized or decision-gated

- **Item 16 — Testchat endpoint cutover:** follows D2; it is not independent
  of the recut.
- **Item 17 — provisioning/tuning v2 plus vmlx live exercise:** run after D1
  and outside other live-model exercises. A Git worktree does not isolate
  RAM, the Lima VM, runtime processes, or ports.
- **Item 13 — model-specific Git provenance:** create a post-P0 Blueprint
  worktree only if the CEO approves the design direction.
- **Item 18 — OSS adoption #2:** waits for the CEO to choose the subject.
- **Item 19 — `ctx-tune`:** waits for the CEO build/no-build decision.

### Verified as not currently pending

- **Merge `experiment/symlink-control-plane` into `main`:** no such local
  branch currently exists; Vortex is already on `main` at `f7257c7` with the
  adoption history. Retained below only as a historical agent note.
- **UI awaiting initial sign-off:** superseded by the shipped M1 dashboard,
  completed browser/document reconciliation, and CEO live acceptance in item 6.

## P0 — control-plane release blocker

- **Close D-168 immutable-plane rollout before the next milestone** *(filed
  by Codex (GPT-5), 2026-08-22)*. Blueprint `042a74e` fixes the initial
  launch-order and dry-run fallthrough defects, and Vortex now pins that ref,
  but the exact CI command still reports **422 passed / 47 failed**. The
  extracted plan, consult, runtime, coder, B6a, completion, and mypy harnesses
  do not initialize the new `PLANE_DIR` dependency; a few source-shape tests
  still assert pre-D-168 helper paths. Closure requires: restore the complete
  blueprint selftest suite to green; add a whole-entrypoint dry-run test (not
  only an extracted guard test); record the incident and false-green claim in
  the correction log; publish the corrected blueprint ref; adopt that ref here
  through `update-template`; then run a Linux-VM Vortex acceptance proving pin
  authority, immutable helper execution across blueprint movement, same-SHA
  resume, and durable plane-SHA success/measurement evidence.

## P1 — first milestone candidate

- **UI (router phase 2)** — model menu w/ load/unload, RAM meter.
  Concept drafted (`docs/UI-CONCEPT.md`, form factor A recommended:
  server-rendered page on `:9000/`) — awaiting CEO sign-off.
- **D-168 live-fire integration proof** *(filed by ox-alpha, 2026-08-22)*.
  The plane-snapshot mechanism (authority pin, immutable materialization,
  mid-run drift telemetry, adoption stop) is pinned at mechanism level by
  `selftest_plane_snapshot.py` (15 checks) plus a VM dry-launch proof
  (snapshot SHA == declared ref). Still unproven: a real multi-task run
  under live LLMs that crosses a blueprint advancement mid-flight. Rides
  the next milestone automatically — its `[success] spec vN (plane <sha>)`
  subject self-documents the evidence. No separate work item unless the
  subject is missing or mismatched, which would be a defect.

## Completed milestones

- [x] **v22–v26 — SOLID/async audit remediation** *(2026-08-31 → 2026-09-01)*.
  Alias remap; truthful readiness + admission accounting + failed-startup
  cleanup; streaming upstream-status preservation; CLI failure bounding;
  dashboard failure-visibility; catalog construction invariants + operation-store
  atomicity/retention; the async-202 unified single-slot worker (`BusyError`,
  duplicate→existing op, background-exception→error) superseding v23's rejected
  dual-path; and (v26) dashboard operation errors that persist until acted on.
  All freeze-first with blind-authored oracles where the implementation was
  non-trivial. `origin/main` at `06adaa9` (v26): local 115, release-gate 538,
  GitHub CI green (lint/type/tests/coverage). See the Status summary at the top.
- [x] **v14 (spec v20) — engine-wrapper inventory** *(2026-08-30)*. Added 4
  new wrapper specs (mlx-serve, mlx-lm-server, ds4-server, mlx-dspark), split
  mlx-lm server component into its own spec, updated all tests. Dashboard
  shows 11 of 12 wrappers (vllm not installed on this Mac). 7 orchestrate
  runs, 3 EM calls (2 wasted on contract-claim rejections), 1 success.
  Correction log rows and DECISIONS.md entries written retroactively after
  the maintenance-contract reminder was added to orchestrate.sh.

## P2 — prototype hardening (post-milestone-1)

- **Dashboard conflict card — wire to the real 409 source** *(filed by
  Claude Code, 2026-08-22)*. The M1 dashboard's conflict card reads
  `s.conflict` from `GET /api/status`, which never carries it, so the card
  is permanently dormant. Real load refusals arrive as a `409` on
  `POST /api/models/{id}/load` with detail
  `{message, required_gb, eviction_candidates}` (see `src/vortex/app.py`
  load handler). Fix: the load click handler should catch the 409 and drive
  the existing `#conflict` / `#conflictbody` card from that detail; drop the
  dead `s.conflict` read. Small, one-file (`src/vortex/ui.py`) behavioral
  delta — same shape as the v2/v3 field-contract fixes. Eviction stays
  operator-driven (never automatic), per PRD M1 scope. Deferred out of the
  v2 dashboard fix to keep that cycle small; the display + action-feedback
  contract (v2/v3) is shipped and verified.
- **Model-specific Git commit provenance** *(filed by Codex (GPT-5),
  2026-08-22; CEO decision pending)*. Commits currently share the Arc Elixir
  Git/GitHub identity, so old changes can be correlated to sessions only by
  inference, not reliably attributed to the producing LLM. Implement upstream
  in the blueprint and adopt here: the trusted orchestrator—not the model—owns
  commits; model/role/session-specific author identity, Arc as committer, and
  trailers record provider, observed model, session/run/task ids, plane SHA,
  and prompt/reply hashes. A pipeline-owned signature or attestation is the
  strong-evidence layer; an author label alone remains spoofable. Do not use
  `Co-authored-by` as execution provenance.

### Tooling gaps (discovered during v14 milestone audit, 2026-08-30)

- [x] **Blueprint — stamp model ID into EM archive meta.txt.** *(done 2026-08-31,
  blueprint `09aec03`)* `.em-archive/*/meta.txt` now carries `em_model=` —
  stamped by `archive_em` from `SWBP_EM_MODEL` (the D-105 runtime contract;
  `em_model=unset` when absent), so archived failures can be correlated with
  model versions post-hoc. Selftest: functional archive_em meta check
  (model set + unset).
- [x] **Blueprint — archive coder calls alongside EM calls.** *(stale entry —
  already implemented; closed 2026-08-31)* The parallel `.coder-archive/`
  shipped with the P3-1 coder-evidence work: `orchestrate.sh` captures every
  coder attempt there (same self-ignoring pattern as `.em-archive/`,
  survives the success teardown). Nothing to build; entry retired.
- [x] **Blueprint — add fault_role field to measurement data.** *(done
  2026-08-31, blueprint `09aec03`)* The terminal measurement row now carries
  `fault_role=` — set at each terminal halt site: `none` (success), `coder`
  (fail-fast task halt), `em` (plan/diagnosis schema-invalid after budget),
  `tpm` (batch halt at the escalation rung), `environment` (D-169 transient
  verdict), `pipeline` (budget/gate/crash default). Post-hoc attribution is
  now mechanical; the first in-the-wild row is the live validation.

## P3 — roadmap phases (post-cutover)

- **M1 close-out and status-document reconciliation** *(filed by Codex
  (GPT-5), 2026-08-22)*. Complete the CEO browser eyeball recorded in
  `tasks/CURRENT.md`, then retire stale statements that the UI awaits sign-off,
  milestone launch is memory-blocked, Lima/model wiring is pending, the v1
  legacy-test choice is unresolved, and the UI route/slicing decision remains
  open. Preserve the completed v1/v2/v3 evidence; this is documentation/status
  cleanup, not a new product milestone.
- ~~testchat recut (phase 3) — swap `SCRIPT_MODELS` + per-model routing for
  the universal surface; oracle-heavy; refreeze mode question reopens.~~
  DONE 2026-09-02 as v119.
- Cutover (phase 4) — `LLM_ENDPOINT` → `http://127.0.0.1:9000/v1/chat/completions`.
- Provisioning + tuning v2 (phase 5) — `mtplx tune` / `vmlx bench`, winners
  → catalog.
- Adoption run #2: mature OSS subject (CEO-approved profile; see D-1).
- **Merge `experiment/symlink-control-plane` → `main`** *(filed by
  ox-alpha, 2026-08-22; CEO sequencing call)*. The working branch carries
  the entire control-plane experiment history (adoption, freeze v1–v3,
  D-168 adoption, all session commits); `main` is far behind. Big diff,
  zero code risk beyond review bandwidth — the tree is gate-verified on
  every commit. Schedule after the next clean milestone for a tidy
  evidence trail.
- **vmlx runtime live exercise** *(filed by ox-alpha, 2026-08-22)*. The
  vmlx catalog entry has never been driven against real workloads (load
  → ready → proxy → unload), unlike mtplx/ds4 which have live evidence.
  Same shape as the ds4 exercise retired below. Pairs naturally with
  Provisioning + tuning v2 above.
- **testchat plane adoption** *(filed by ox-alpha, 2026-08-22)*. Cross-
  project note filed here for visibility; execution belongs to testchat's
  own repo/backlog. One-command flip (`update-template.sh --stamp` +
  manifest re-pin) brings D-167, the staging-exclusion gate, and D-168
  snapshot execution to testchat. CEO-gated per the vortex precedent.

## Retired / superseded

- **Live-demo eviction** — done 2026-08-21: real 409 driven live
  (`required_gb: 30.4`, candidates `[Flash_IQ3XXS]`, pre-spawn refusal,
  port 8001 never bound). Evidence in `tasks/CURRENT.md` session notes.
- **Live-demo adoption across a daemon restart (sidecar reconcile)** —
  done 2026-08-21: mtplx runtime spawned by vortex survived a daemon
  restart; new daemon re-adopted via sidecar at first poll, model process
  unchanged, completions served post-restart. Evidence in session notes.
- **Exercise the ds4/mtplx catalog entry live (mtplx half)** — done
  2026-08-21: full lifecycle through vortex (spawn → ready → proxy →
  adoption across restart → unload). Evidence in session notes.
- **Exercise the ds4 catalog entry live** — done 2026-08-21: spawn →
  ready ~13s → real completion via :9000 → clean unload. Evidence in
  session notes.
- **CLI polish: daemon-less `vortex` UX when `:9000` is down** — done
  2026-08-17 (`2cf8484`).
- **Ready-probe fix (D-174)** — done 2026-08-16 (`859bfb2`): anneal-load
  readiness (port ownership + `/v1/models` 200 + real 1-token
  completion); verified live 2026-08-17, pinned by two regression tests.
