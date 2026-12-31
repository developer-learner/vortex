# CURRENT.md — session notes

## State

- **2026-12-22 — v68 "a dropped model does not read loaded" LIVE since 2026-12-22 23:24, NOT pushed (branch `milestone/v68-in-memory`).**
  - Feature: while the daemon runs, a background watch asks oMLX
    (`/v1/models/status`) about each ready model every 5 s; `/api/catalog` gains
    `in_memory` (true / false / null) and the list shows "dropped". `state`,
    `/v1/models` and chat forwarding are unchanged, because oMLX reloads a
    dropped model on the next message when there is room. New `residency.py`;
    edits to `app.py`, `ui.py`.
  - TPM = Claude (claude-opus-5-6); EM and coder = `local/qwen4-35b-a3b`. One
    freeze, `[success]` on the first run (23:03-23:08); T1 a2 (mypy), T2 and T3
    a1.
  - **Post-`[success]` hand-fixes: 1** (`91c007d`): the brief's tooltip had an
    apostrophe; escaped inside `UI_PAGE` (a normal Python string) it ended the
    JS string and the whole page script failed to parse, with 386 tests green.
  - Host verification: 386/386, ruff + mypy clean, coverage 92%; live oMLX
    answers False for nemochonk; the page checked in a browser with stand-in
    models (dropped, loaded, idle).
  - v69 (tests-only): the clean-up of the context and residency tests never
    matched on macOS and left about ten small servers per host run; fixed, and
    the 50 left over were stopped.
  - Live (CEO-approved restart, both models reloaded): nemochonk ready and in
    memory; `in_memory` went false 1.5 s after Qwen4 became ready, and oMLX says
    the same. The page shows "dropped" in amber with its tooltip; Qwen4 chat
    through :9000 answered 200; catalog files unchanged. A chat to the dropped
    nemochonk was not sent live (it would load about 57 GB).
  - Speed: old and new code timed alternately, three rounds, no difference
    (`/api/catalog` 0.38-0.55 s for both, depending on machine load).
  - Open: CEO look at the live page, then push + PR.
- **2026-12-22 — v62-v67 "Context limit for every model" LIVE since 2026-12-22 22:32, merged as PR #8 (`c94b147`).**
  - Feature: `/api/catalog` gives `ctx_size` plus new `ctx_source`
    (`reported` / `catalog` / `estimated` / `unknown`); Context column in the
    model list. The running server is asked once, in the background, when a
    model becomes ready and at Vortex start; the answer belongs to one pid.
    New: `context_probe.py`, `gguf_context.py`, `context_estimate.py`,
    `context_limits.py`; edits to `manager.py`, `app.py`, `ui.py`.
  - Base: T15 branch (v51-v61, never merged to `main`: PRs #4-#7 went into each
    other's branches) merged with local `main`. Going live brings v51-v61 too.
  - Per engine: omlx, mlx-dflash2 (runs on oMLX), splash report it (seen live);
    mtplx, mlx-serve, llama.cpp, mlx-dspark report it according to their
    installed code (`captures/engine-limit-sources.txt`), not seen live; vmlx
    does not report one. A stopped model shows an estimate, or unknown when
    neither launch command nor files say (Splash packs, script launchers).
  - TPM seat = Claude (claude-opus-5-6), CEO-assigned; EM and coder =
    `local/qwen4-35b-a3b` (Splash :8301).
  - Path (22:04 -> 22:25, after authoring): v62 -> T1 halted; v63, v64
    planning-only -> T1, then T2 halted; v65 -> T2, T3, then T4 halted; v66 ->
    `[success]`. v67 (behavioral: download-name lookup, config order, "1M") ->
    `[success]`. Every halt was a brief defect, see the CLAUDE.md log row.
    v63's note says T1's tests were green; v64 corrects it (3 of 18 failed).
  - Builder defect met in the VM: the "needs a diagnosis" halt leaves
    `.pipeline-state/phase=task`, so the next refreeze is refused as coder
    work. Blanked by hand as `orchestrate.sh` does on every other path.
  - **Post-`[success]` hand-fixes: 2**: unused helpers in `gguf_context.py`
    (`66e79f3`); page width 1200 -> 1400 px so the table fits.
  - Host verification: ruff + mypy clean, 374/374, coverage 92%. Read-only
    check with `ctx_size` removed from a copy of the catalog: nemochonk 1048576
    and Qwen4 131072, both `reported`; 25 estimated, 2 unknown;
    `/api/catalog` 0.43-0.44 s and `/v1/models` 0.21 s, as before.
  - Live (CEO-approved restart): both models reloaded; nemochonk 1048576 and
    Qwen4 131072 `reported` 0.9 s after ready; Qwen4 chat through :9000 answered.
  - Found live, older than this work: nemochonk and Qwen4 do not fit together.
    oMLX's memory guard evicts nemochonk (57.14 GB against a 53.75 GB ceiling)
    and answers chat with 507, while Vortex still shows it as loaded. The oMLX
    log has the same on 2026-12-21 and at 14:56 on 2026-12-22.
- **2026-12-04 — v49/v50 "MTPLX packs in Discovered models and Add" shipped (`5681b31` + hand-fix `4517c6a`).**
  - Feature: complete packs under `~/.mtplx/models/<Owner>--<Name>/` appear
    under Discovered models (fmt/source `mtplx`, after LM Studio rows); Add
    synthesizes an `mtplx quickstart --model <repo id> --host 127.0.0.1 --port
    <8200-8299> --model-id <public id>` entry on `/opt/homebrew/bin/mtplx`
    (2.13.3). New modules `mtplx_packs.py`, `mtplx_entry.py`; edits to
    `discovery.py`, `catalog_synth.py`, `app.py`. Trigger: the CEO's Inkling 2
    Mini download, hand-added to `config/catalog.local.json` (port 8207) the
    same morning; that hand entry is kept.
  - TPM seat = Claude (claude-opus-5-5), CEO-assigned (D-139); EM and coder =
    `Qwen3.8-27B-MLX-8bit` (omlx :8007).
  - Path (09:35 -> 18:18, vs a 20-45 min band): v49 freeze -> run 1 all five
    tasks green, halted on a false verdict coverage mismatch (a parametrized
    test frozen bare) -> blueprint D-223 + re-pin -> run 2 T5 failed twice
    (duplicate `model_discovery` param, then dropped import) -> VM-only v50
    (T5 brief) -> run 3 EM plan failed twice (contract over-claim, then a bare
    JSON list) because synthesis was refused every run (three unpinned
    node-ids) -> CEO review: the TPM work did not meet the blueprint -> D-223
    narrowed (first fix had loosened D-189) -> v50 as a planning-only freeze
    from `.tpm/view` (re-authored behavior-only briefs supersede v49's, three
    pins) -> run 4 `[success]` with no EM plan call. Discarded VM runs:
    `7a4e3a`, `6b89fc`, `2ffbc9`, `3abdc1`; landed `1102d2`.
  - Successful run (18:10-18:18): plan synthesized from TPM briefs; T1, T2,
    T5 pass a1; T3 a2 (D-68 bare `pass` on an unreadable folder: the brief
    named no failure handling); T4 a3 (coder twice mixed a SPEC PROBLEM line
    with the change; EM consult `brief_wrong` rewrote it: the v50 brief's
    steps 3 and 4 both described the already-in-catalog refusal).
  - **Post-`[success]` hand-fixes: 1** (`4517c6a`): unused `discover_models`
    import in app.py (ruff F401). The T5 brief made the removal conditional;
    D-74 lint is range-scoped (D-188) and the line was untouched.
  - Host verification: ruff + mypy clean, full suite 269/269, coverage 90.41%.
  - Live (CEO-approved): restart, scan -> four packs (Inkling and Qwen3.8
    Quality in catalog; Qwen3.6 Quality and Qwen3.8 Speed new); Add Qwen3.8
    Speed -> 201, port 8208, 19.3 GiB; load ready in ~10 s; chat through :9000
    answered. Unloaded after. The entry stays in `catalog.local.json`
    (backup: scratchpad `catalog.local.before-v50-test.json`).
  - TPM deviations, disclosed: v49 was authored after reading `src/` and with
    a reference implementation (INV-1 not held; v49 tests kept, judged
    spec-derived on review from `.tpm/view`); v49 briefs carried code (D-221)
    and "change nothing else" framing (Rule 8); three re-frozen node-ids left
    unpinned; the `mtplx quickstart` CLI was relied on without a D-56 capture
    (checked live: `--model`, `--host`, `--port`, `--model-id` exist); the
    PRD called the hand entry "the reference" while ACs did not pin its
    labels. The v50 briefs were authored from `.tpm/view` only, but by the
    same LLM that had read `src/`.
  - Conductor deviations: builder pin changed twice mid-milestone (CEO-approved
    fix, rule not flagged at the time); first D-223 loosened D-189 without its
    "Do not suggest" being read; v50 first written as replacement briefs in a
    behavioral freeze (they accumulate; a planning-only freeze supersedes);
    a plan dry run without `SWBP_ACTIVE_DELTA_FILES` gave a false gate
    failure; v50 attribution first set with the wrong variable (re-applied
    with `SWBP_TPM_MODEL`).
  - Nothing pushed: Vortex 12 commits (`706da98` through `4517c6a`) plus
    these notes; blueprint 4 (`7126dc1` through `9142a76`) plus its log row.

- **2026-09-30 — v39-v43 "Add to Vortex" shipped (`d566092` + hand-fixes `d65e468`).**
  - Feature: per-model Add, "Add all new", and Remove for discovery-added
    entries; MLX -> mlx-serve, GGUF -> llama-server on ports 8200-8299;
    added entries persist in gitignored `config/catalog.local.json`;
    in_catalog now also matches by `lms ls --json` path. New modules
    `catalog_synth.py`, `catalog_routes.py`.
  - Path: v39 (EM planned, no verbatim briefs) -> T3 escalated twice (v40
    imports, v41 verbatim briefs) -> v42 pin fix -> builder bug on
    parametrized families (blueprint `2693704`; halted state archived to
    `~/dev/.swbp-archive/vortex-v39-v42-halted-20260930`; adopted `535834d`
    via SWBP_REBUILD_FROM_SCRATCH) -> v43 moved routes to a new module after
    the coder kept replying to app.py edits with a Read tool call.
  - EM seat (Flash Next ddalcu) exercised for real: planned 5 files, rescued
    discovery.py and app.py with revised briefs, misdiagnosed T3 once
    ("decomposition_wrong"), overran the revised-brief cap once.
  - **Post-`[success]` hand-fixes: 4** (`d65e468`): I001 lint, stdlib
    allowlist (json), first-confirm() order, reserved `s.` variable (+ an
    "Added N" count bug). All were TPM spec omissions; see correction log.
  - Host verification: ruff + mypy clean, full suite 204/204, coverage 92.42%.

- **2026-09-29 — v38 Restart Vortex shipped (`fb9842f`); EM/coder = Qwen3.8 Flash Next.**
  - CEO ask: a Restart button beside Stop that unloads every model and brings
    Vortex back live and clean. Routed as a milestone (D-132: new behaviour +
    new route contract); TPM seat = Claude (claude-opus-5-5), CEO-assigned
    (D-139). Disclosure: this TPM had read `src/vortex/app.py`/`manager.py`
    earlier the same session while debugging, so INV-1's src read-wall did not
    hold structurally for v38; tests were authored from the frozen spec and
    the v27–v29 Stop Vortex artifacts.
  - Seat change (host + VM `models.env`, backups `*.bak-2026-09-29-*`): EM and
    coder = `Qwen3.8-Flash-Next-MLX-Serve-mixed-4-8bit` on mlx-serve :8112
    (`--mtp`), addressed direct so `--expect-model` matches (via Vortex :9000
    the reply carries the upstream alias). Smoke + coder sentinel verified in
    the VM before the run.
  - Run: refreeze v38 (`5129875`, 12 delta tests red pre-impl) → plan
    synthesized from TPM briefs, no EM call (`887618d`) → T1 restart.py pass
    a1, T3 ui.py pass a1, T2 app.py pass a2 (a1: F401 from a TPM brief defect)
    → `[success]` in 63 s of pipeline time, 4 coder calls.
  - **Post-`[success]` hand-fixes: 1** (`cef7de3`, ruff I001 import order —
    CI-only lint; see correction log 2026-09-29).
  - Host verification: ruff + mypy clean, 165 passed, coverage 90.74%.
    Live: `POST /api/restart` unloaded the loaded model, old daemon exited,
    new daemon answered in 11 s with nothing loaded; restart during a load →
    409 busy with the operation id.

- **2026-09-23 — Task files refreshed; D-186 migration landed.**
  - `main` = `2f46a09`, in sync with origin, CI + swbp-guard green, spec v35,
    144 tests. Vortex is builder-targeted: run steps via
    `~/dev/sw-dev-blueprint/scripts/swbp <cmd> --app ~/dev/vortex`.
  - `tasks/TODO.md` rewritten as a prioritized table (criticality / cost /
    milestone vs ad hoc). Top items: **R1** first real `swbp orchestrate`
    milestone (P0, gates Blueprint stage F); **T1** admission policy (P1,
    awaiting CEO) — recommended to run T1 as R1.
  - Backlog #4 (D-168 plane live-fire) superseded by R1.

- **2026-08-26 (2) — Catch-ledger hook landed + vmlx path live-verified.**
  - **Catch-ledger recording hook (combined TODO item, done):** the wiring was
    already inherited — the shared `refreeze.sh` (symlink) carries `record_catch`
    at all 8 hard-gate die sites (best-effort, never masks the verdict). The
    real gap was hygiene: `.catch-ledger.json` (CWD-relative runtime witness)
    was unignored here, so a caught refreeze would dirty the tree and could ride
    `git add -A` into a freeze commit. Now gitignored (mirrored upstream in the
    Blueprint template for future children). Live-fire in a throwaway clone:
    capsule-altering staged PRD → `check-prd-additive` catch recorded (spec v14)
    → proper die; ledger in child root, tree clean.
  - **vmlx path live-verified up to the memory gate:**
    `POST /api/models/vmlx-dsv4-configi-mlx/load` → **409** `required_gb: 100.8`,
    `eviction_candidates: [mlx-community--Qwen3.8-27B-4bit]` — pre-spawn (port
    8104 never bound, no vmlx process; same shape as the 08-21 eviction demo).
    Full load→ready→proxy→unload is blocked in a sharper sense than "a slot is
    free": the sole eviction candidate is the 4-bit model serving the working
    session (unloading it kills the session), and physical RAM (≈62 GB baseline
    + 100.8 GB ≈ 163 GB > 128 GB) would swap even after eviction. Backlog #17
    annotated; needs the CEO to free ~35 GB+ of app memory and drive the
    exercise from outside the session.
- **2026-08-26 — Standing verification executed (pi session; both standing TODO items).**
  - **[V] Post-blueprint-landing verification:** since the `cd58d3b` sync, the two blueprint commits (`2f79fd6`, `d9cf066`) touched `tasks/TODO.md` only — not linked, so no verification was strictly owed. Ran the full baseline anyway; it caught a real defect: the 2026-08-25 batch had left the CI selftest lint red (6 ruff errors in `selftest_gates.py`; origin's CI selftest job red since `560850ab`). Fixed upstream in blueprint `ffebfe9`; pin advanced here in `4f1c441`; check-drift IN_SYNC. Full re-verify green: ruff scripts+src clean, mypy clean, control-plane selftests 525/525, full product suite 58/58 across all 10 test files (scope: `tests/`, never a subset), coverage 88.71% ≥ 80 floor.
  - **[B] Gate-tiering + catch ledger (blueprint, report-only):** 41 gates → T1=14 / T2=2 / T3=0 / n-a=25 (T2 = `doc-consistency` + `manifest-drift-guard`, both advisory by design). Catch ledger empty — zero in-the-wild catches recorded. Nothing flagged for human review.
- **2026-08-25 — Handoff before pi restart. Group A fully landed; sweep verified NOT run.**
  - **Done + pushed (through pre-push gates):** Group A — 3 fixture tests (2a
    shortlist closed), tpm-lint retired (D-171), 6 provenance backfills.
    Blueprint at `9a5ac32`, vortex at `e074bfa`, both at origin.
  - **2b mutation sweep — verified not running, no output.** Checked: no
    mutation-pass/pytest process on host, no `swbp-mutation.*` temp clone,
    no output file in either repo / /tmp / home, both repos clean, Lima
    `dev-vm` **Stopped** (not running in the VM either). The "other LLM"
    run died before its first incremental append. Only mutation artifact
    on disk: `2026-08-23-d161-vortex-mutation-report.md` (6 mutants:
    4 killed / 2 survived). **Next session: author the mutants file for
    the ambiguous gates and run `scripts/mutation-pass.sh` against
    Blueprint HEAD, incremental `--out` to
    `docs/research/2026-08-24-d161-gates-mutation-report.md`.**
  - **pi routing (host config, not repo):** `~/.pi/agent/models.json` now
    has a `vortex` provider → `http://localhost:9000/v1`, model
    `qwen3.8-27b-mtplxopt-dspark` (endpoint verified live, 200). Existing
    `local` :8002 provider untouched (A/B possible). Switch via `/model`.
  - **Throughput measured (same day):** dspark :9000 ≈ 24 tok/s agent /
    40.6 code / 30.3 prose; mtplx :8002 (the model running this session)
    ≈ 30 tok/s avg at ~50k ctx; lookup (drafter-free) strictly worse
    (≈16, tok/chunk ~1.05 — n-gram drafter never matches); dflash
    unavailable (no drafter registered; hybrid markov_rank=256 head
    unsupported by mlx-dspark). Verdict: dspark mode is the ceiling for
    this 27B-8bit locally; only levers left = smaller model or
    purpose-trained drafter.
  - **Minor flags still open:** (1) audit report header still reads
    "38 TEETH" — correction (35/3/2/1=41) is buried in the Post-report
    addendum; a casual reader meets the wrong number first. (2) 5 of the
    6 provenance backfills live in the audit report only, not
    `DECISIONS.md` (tpm-lint got D-171) — decide if acceptable.
  - **Optional, unconfirmed:** launchd agent so the :9000 daemon + model
    survive reboot (not set up).

- **2026-08-24 — Steady state. Flap-bug thread fully closed; direction settled (D-170).**
  Refreeze v11 (`8097f33`) pinned the tri-state regression; refreeze v12
  (`85f0cbd`) added the frozen CLI tests (`test_cli.py`, TPM seat: CEO);
  coverage 88.15% ≥ 80% floor; full product suite green; CI +
  check-drift green. Gate audit landed in two passes: `b3f040f`
  (wiring: 40/41 live, 1 doc-only, 0 orphan) + `65da200` (teeth by
  static read: 38 proven / 3 unproven / 2 settled) — report at
  `tasks/AUDIT-gates-2026-08-24.md`. Decision memo at
  `tasks/DECISION-MEMO-builder-vs-template-2026-08-24.md` (`6c07c49`).
  **Direction settled (D-170 in Blueprint `docs/DECISIONS.md`): both —
  template at seed (born-linked), builder for life.** Open work:
  combined TODO in Blueprint `tasks/TODO.md` (Group A foundation batch,
  2b mutation sweep, catch ledger, tiering, born-linked seed path;
  vortex product debt — memory-figure mismatch + `_anneal_probe`
  hardening — each pairs with a refreeze, D-139 named seat).

- **2026-08-23 — Flaky-probe fix landed (2026-08-18 anomaly class closed).**
  Port scan is now tri-state (`_scan_port` in `lifecycle.py`): pid /
  confirmed-empty `None` / `SCAN_UNKNOWN` after 2 retries. Only transient
  `psutil.Error` counts as incompleteness — `AccessDenied` (other users'
  processes, permanent on macOS) and `NoSuchProcess` are safe skips. All
  callers fail closed on unknown: `owner_status` holds last status (no
  state flip), `spawn` refuses (`PortConflictError`), `terminate` refuses
  and never drops the sidecar (the old false-`None` path that caused the
  `409 unidentified process` despite byte-exact match). `SidecarStore.read`
  now distinguishes absent from present-but-unreadable. `app.py` sanitizes
  `port_pid` via `as_pid()`. Tri-state regression tests were drafted but
  NOT committed here (INV-1: agents don't author frozen-suite tests) —
  SUPERSEDED 2026-08-24: pinned in refreeze v11 (`8097f33`) with a named
  TPM seat. Full product suite green (36 passed, all 6 test files);
  ruff clean.

- **2026-08-21 — Milestone #1 preflight WIRED AND SMOKED (all green).**
  dev-vm started; gateway verified from guest (`host.lima.internal` →
  vortex :9000 ✅ mtplx :8001 ✅). VM-side config written
  (`~/.config/sw-dev-blueprint/models.env`: EM/coder =
  `mtplx-qwen38-27b-optimized-quality`, SANDBOX_LLM_HOST/PORT set;
  `model-profiles.toml`: 32k context em/coder). **Key finding: mtplx
  honors `chat_template_kwargs.enable_thinking=false`** — reasoning_content
  empty, content clean (without it, --reasoning-mode auto separates
  reasoning into its own field; safe but burns budget). Smoke tests
  through real `llm-call.sh` FROM INSIDE THE VM: (a) plumbing round-trip
  → "SMOKE-OK", finish=stop, rc=0; (b) coder sentinel micro-task →
  byte-exact `=== FILE: … END FILE ===` block. mtplx left loaded (~30GB)
  for the run. Remaining to launch: TPM spec authoring → refreeze →
  orchestrate (blueprint-driven).
- **2026-08-21 — Milestone #1 seats named (D-139 cleared).** TPM =
  conductor LLM (this seat); EM/coder = `qwen3.8-27b-8bit` served by
  **mtplx** (`mtplx-qwen38-27b-optimized-quality`, :8001) — CEO corrected
  the earlier dspark mapping; mtplx is the runtime for the run. Conductor
  = same chat agent. Run driven by sw-dev-blueprint acting on vortex.
  Open preflight item: verify clean content-only completions through
  `llm-call.sh` — mtplx serves qwen3 with `--reasoning-mode auto`, and a
  live probe showed tokens consumed as `reasoning_content` with empty
  `content` (thinking-model parsing hazard).
- **2026-08-21 — CEO architecture ruling: blueprint-driven milestones.**
  Vortex stays **app-only**. `sw-dev-blueprint` is maturing into a
  framework that does the codework itself; the symlink control plane
  (`3ad9098`, branch `experiment/symlink-control-plane`) IS the intended
  wiring, not a stopgap. The next milestone (UI) must be RUN BY the actual
  sw-dev-blueprint acting on this repo — never a vortex-independent copy.
  Consequence: milestone preflights live on the blueprint side; vortex's
  `update-template.sh` path stays dormant while symlinks are in place.
- **2026-08-21 — UI concept SIGNED OFF (CEO).** Form factor A confirmed via
  the live interactive preview (`examples/ui-demo/`, look-and-feel adopted
  from the original Aug-17 preview at `~/dev/ui-demo/`, now deleted — its
  `top`-hack RAM figure was obsoleted by `a27fcf9`). UI is the
  first-milestone candidate. Implementation = one HTML template + static
  route + polling JS mounted in the daemon; no new API surface, so no new
  TPM acceptance scope per the concept doc. Milestone preflights still
  unmet: Lima gateway wiring + VM `models.env`.
- **2026-08-21 — ds4 runtime live PASSED (last P2 item closed).** Full
  lifecycle through vortex for `deepseek-v4-flash-0731` (:8005, ds4
  server / mtplx engine): spawn → ready in ~13s (op `4caa91b18e17`,
  sidecar pid 46748) → real completion via the :9000 universal surface
  (usage + cache_write passthrough) → unload `d1627e168fbd` stopped
  clean, port freed, sidecar dropped. Peak AM figure ~126.7/128 GB.
  Every catalog runtime family except vmlx has now run live through
  vortex (llama-server, dspark, mtplx, ds4; vmlx entry is the 100.8GB
  model — headroom-bound).
- **2026-08-21 — mtplx runtime live + adoption-across-restart PASSED
  (backlog P2 items closed).** Out-of-band mtplx app server on :8001
  (pid 44845, launched 14:47 via the desktop app — the exact
  out-of-band-spawner pattern predicted by the anomaly investigation)
  stopped by the CEO; vortex then spawned its own runtime on :8001
  (ready in ~7.5s, op `4dd0bc140545`, sidecar pid 46201). Proxy
  round-trip served real completions through :9000 (usage +
  `mtplx_stats` passthrough intact). Daemon restarted mid-loaded
  (46242): model process unchanged (46201), new daemon reported it
  `loaded` immediately via sidecar reconcile, completion served
  post-restart ("POST-RESTART-OK"). Unload `b5c4edaf5f15` → stopped,
  port free, sidecar dropped. NOTE: qwen3.8 reasoning-mode auto ate the
  first probe's tokens as `reasoning_content` (empty `content`) — the
  known thinking-model caveat; budget max_tokens accordingly.
  Second runtime family now proven live through vortex (llama-server
  was the only one before). ds4 catalog entry remains unexercised.
- **2026-08-21 — Daemon-drift anomaly investigation (findings; fix pending
  CEO go).** Reconstructed from artifacts (`kern.boottime`, boot2/boot3
  logs, sidecar dir mtimes, today's eviction-demo timings):
  (1) The machine **rebooted Aug 20 15:36**; boot3 daemon started 16:38.
  Boot3's log shows its FIRST `Flash_IQ3XXS/load` also got **409**, before
  today's successful run — the refusal reproduced across daemons.
  (2) Post-reboot, any `:8102` occupant must have been spawned by something
  other than vortex — prime suspect **testchat's SCRIPT_MODELS spawner**
  (`testchat/src/services/models.py` launches the very same
  `run-server-0731-ud.sh` on `:8102`). Vortex refusing it is the
  single-owner invariant working as designed, not drift.
  (3) Today's load took ~20s (fresh spawn, not instant adoption) and the
  port was free at preflight — the out-of-band server died between
  Aug 20 and Aug 21.
  (4) Remaining true anomaly is the **Aug 18 mid-session drop** from
  `loaded`. Leading theory: transient probe failure at ~126/128 GB memory
  pressure — `_find_listening_pid` swallows per-process `psutil.Error`
  and returns None (→ silently reports "unloaded"), and `identifies()`
  likewise swallows sidecar-read OSError / start-time-fetch failure
  (→ false "unidentified" 409). Both self-healed on later polls, matching
  the observed flapping; a fresh out-of-process check succeeded minutes
  later. Unprovable retroactively: lifecycle logs NOTHING on these paths.
  (5) **Root defect = observability**: state flips are silent, and the 409
  body does not distinguish no-record / pid-mismatch /
  start-time-unavailable.
  Proposed fixes (coder lane, D-175 direct): F1 log every owner_status
  transition + reason; F2 structured diagnostics in the PortConflictError
  409 body; F3 anchor sidecar/catalog paths to repo root (CWD-proof;
  current daemon verified cwd=repo root); F4 boot-time stale-sidecar
  reconciliation log.
- **2026-08-21 — F1–F4 LANDED (same day).** 18/18 tests green, ruff clean
  (E4,E7,E9,F; pre-existing SIM102 in `spawn()` untouched), daemon
  restarted on new code (`/tmp/vortex-boot4.log`). Live verification:
  warn-once-per-port scan warning fires; refusal diagnostics live-fire
  `409 ... refusing (no sidecar record)` via a fake `:8102` occupant.
  **New finding:** every scan skips ~310 unreadable processes (macOS
  denies connection enumeration on privileged processes) — the concrete
  silent-flap mechanism; if a model's own process is transiently
  unreadable it vanishes from `loaded`. Now visible in logs forever.
  Regression tests pinning F2's diagnostic shape = future freeze item.
- **2026-08-21 — Live-demo eviction PASSED (backlog P2 item closed).**
  Drove the real structured conflict on this machine: loaded
  `Flash_IQ3XXS` via `POST /api/models/{id}/load` (ready in ~20s,
  op `431abc7de1c8`; AM figure peaked ~126GB), then attempted
  `mtplx-qwen38-27b-optimized-quality` → **HTTP 409** with
  `required_gb: 30.4`, `eviction_candidates: ["Flash_IQ3XXS"]`
  (budget math: 102.4 − 90 = 12.4 < 30.4). Refusal was pre-spawn:
  port 8001 stayed free, no mtplx process ever existed. Unload
  (`34caea6dd630`) returned `stopped: true` in ~10s; `/api/status`
  back to `loaded: []`. First live (non-CI) evidence for the
  never-silent-kills invariant.
- **2026-08-18 — Daemon adoption anomaly + resolution.** A long-running
  daemon dropped Flash_IQ3XXS from `loaded` mid-session and then refused
  adoption (`409 unidentified process`) despite a byte-exact sidecar match
  (verified: live `create_time` == recorded `start_time`, delta 0.0; fresh
  in-process `SidecarStore.identifies()` returned True). Clean daemon restart
  re-adopted at boot (sidecar path works; `v1/models` + proxy round-trip
  verified `OK`). Root cause of the mid-session drop uninvestigated —
  candidate backlog item: daemon state drift across long uptimes.
  Daemon now pid 19743 (`/tmp/vortex.pid`), log `/tmp/vortex-boot2.log`.
  Also: `/api/status` reports the Activity-Monitor figure (wired+active+
  inactive+spec+compressor via vm_stat, `a27fcf9`) — display-only; AM's
  exact "Memory Used" decimal (~123.7) is not reproducible from public
  stats (app-attributed inactive pages); top-style figure (~126) and AM
  track together within the cache delta.
- **2026-08-15 — Brownfield adoption landed.** Control plane installed
  verbatim from blueprint @`8f9ce08` (66 template-owned files hash-verified,
  birth ref stamped, `.manifest-project` regenerated, gate hook armed).
  Legacy prototype pinned at `b76b5ea`; its 16 tests snapshotted
  (`scripts/.approved/legacy-pin.json`, NOT an oracle — D-1). Ledger D-172..D-174.
  Testchat ruled hands-off by the CEO (never an experimentation subject).
- **2026-08-16 — Adoption commit `015a4a2` landed.** 112 files, 454/454
  plane selftests, ruff clean. D-160 placeholder gate satisfied (PRODUCT /
  ARCHITECTURE / CLAUDE contacts filled; `.manifest-project` re-pinned after
  the AGENTS.md symlink hash trip).
- **2026-08-16 — TPM seat named (D-139 cleared): the conductor.** EM/coder =
  `qwen3.8-27b-8bit` served via mlx-dspark (`lmstudio-community`
  Qwen3.8-27B-MLX-8bit, 8-bit complete; mlx-community 8-bit is shard-incomplete
  — never use), loaded through vortex at :8103 behind the :9000 universal
  surface. Verified round-trip 0.3s, thinking off (`--no-thinking`), usage
  passthrough intact. Cache capped pre-import (8GB cache / 50GB memory).
- **Pre-spec tunnel** (D-173): plane is gate-clean until the first freeze
  creates `scripts/.approved/VERSION`.
- **2026-08-17 — Adoption check done.** Full control-plane selftest suite
  green on this machine: 456 passed / 74s (`pytest scripts/selftest/selftest_*.py`,
  CI-identical invocation). 454→456 = the two phantom-ready regression tests
  shipped with `859bfb2`.
- **2026-08-17 — Catalog maintenance.** `Flash_Q2KXL` entry removed
  (`fede767`; Q2_K_XL GGUF deleted from disk 2026-08-17, ~90GB reclaimed).
  `mtplx-qwen38-27b-optimized-quality` (:8001, 30.4GB) and
  `vmlx-dsv4-configi-mlx` (:8104, 100.8GB) registered — registration only;
  exercise-live (BACKLOG item) still pending: the 3-bit is resident
  (~107GB/128GB), so no further model may load until the CEO frees memory.
- **2026-08-17 — Ready-probe fix verified live.** `859bfb2` predicate
  (port ownership + /v1/models 200 + real 1-token chat completion) passes
  against the resident Flash_IQ3XXS; negative path pinned by the two
  regression tests in the 456.
- **2026-08-17 — Milestone + Lima deferred by CEO.** No orchestrate run, no
  `dev-vm` boot while the 3-bit is resident (memory headroom ~20GB).
  Direct ad-hoc work only (D-175 routing). Preflight prerequisites
  (VM gateway wiring, VM `models.env`) remain unmet until a run is
  authorized.
- **2026-08-17 — CEO rulings.** (1) `omlx` is NOT in the backlog/plan —
  install only on the day it is actually needed; never re-suggest as
  pending. (2) UI concept (router phase 2) un-gated: `docs/UI-CONCEPT.md`
  drafted, awaiting CEO sign-off (form factor A recommended: server-rendered
  page on `:9000/`). (3) check-drift verified IN_SYNC on
  `experiment/symlink-control-plane` (child == template @`1ce8a33f`, rc=0)
  — the symlink declutter does not register as drift.
- **2026-08-17 — Memory figure in UI = Activity Monitor's number.** The
  daemon reports psutil-used (~111GB) while Activity Monitor counts ~126GB
  (wired + compressor + active + inactive + cache). The UI shows the AM
  figure (top PhysMem), not psutil-used. The daemon's eviction math
  (`manager.py eviction_required`) is model-estimate-based
  (`0.8*total` vs sum of loaded estimates) and is independent of the
  displayed figure — changing the display cannot affect loadability.
  **No load-threshold rule**: high-occupancy loads (e.g. the 3-bit at
  ~126GB) are legitimate; the DSpark failure was GPU working-set, not RAM.

- **2026-08-25 — Product debt landed: named memory source + bounded anneal retry
  (refreeze v13 `697cc17` + src fix `6884ae1`, CEO-ordered direct, TPM seat: this
  agent).** (1) `/api/status` now carries `ram_source` (`vm_stat` | `psutil`) —
  the 2026-08-17 silent-basis flip is closed; AM figure stays the truth,
  eviction math untouched. (2) `_anneal_probe` retries transport EXCEPTIONS up
  to ANNEAL_ATTEMPTS=3 (0.5s gap); a loading-503 stays single-shot so the spawn
  poll cadence governs load waits (D-174 chat-call counts preserved). Freeze ran
  inside dev-vm after syncing the linked plane to blueprint `cd58d3b`
  (`dc6e678`) — the sync was forced by D-170's refreeze.sh catch-ledger wiring
  changing bytes under the child's pinned manifest ("control plane tampered"
  fail-closed). Red-check properly red pre-implementation. Caveats: mypy/coverage
  gates not runnable on host (no plugins installed; no CI remote yet); D-56
  advisory warning on fake 127.0.0.1 URLs in test_anneal_retry.py (monkeypatched,
  no network). VM stopped after the freeze.

## Halt notes

- ~~HALT lifted — seat named.~~ Consumed: the first milestone ran
  end-to-end 2026-08-22 (freeze v1 → plan → tasks → `[success]`).
- ~~Orchestrate pre-flight requires: Lima `dev-vm` running, model
  reachable from inside the VM, working tree clean.~~ Met and consumed
  by the real M1 run (gateway + VM `models.env` wired and verified
  2026-08-21; run green 2026-08-22). These are standing pre-flight
  checks for FUTURE runs, not open work.

## Open questions

- ~~Refreeze-mode question (D-165): at the first freeze, are the 16
  legacy tests carried into the frozen suite or retired? (Milestone 1
  decides.)~~ ANSWERED by freeze v1 (`73eb737`): the legacy tests were
  CARRIED into the frozen suite (test-nodeids v1 = 27 = legacy catalog+serve
  plus the 9 new UI tests; v3 = 33 after ui_api_contract joined at v2).
  The `legacy-pin.json` snapshot remains as provenance only (NOT an
  oracle). Refreeze mode going forward is the standard delta machinery.
- OSS brownfield subject for adoption run #2 — candidate search parked
  (D-1 "do not suggest": only after vortex mechanics are proven).

## Next actions

1. ~~CEO names TPM seat → author first spec → freeze → orchestrate~~
   DONE 2026-08-22 (M1 complete, three freezes v1–v3 all `[success]`).
2. ~~Verify installed plane's selftests pass on this machine~~ — DONE
   2026-08-17 (456/456, 74s)
3. ~~Stand up Lima + models.env when the first milestone launches~~ —
   DONE 2026-08-21; exercised for real by the M1 run.
4. ~~Exercise the vmlx catalog entry live once a model slot is free~~ —
   PARTIAL 2026-08-26: the load path is live-verified to the memory gate (409,
   `required_gb: 100.8`, eviction candidate = the session's own 4-bit model,
   pre-spawn). The full load→ready→proxy→unload remains blocked: the eviction
   candidate is the model serving the working session, and ≈163 GB > 128 GB
   physical would swap even after eviction. CEO must free ~35 GB+ of app memory
   and drive the exercise from outside the session (BACKLOG #17 annotated).

## Backlog

- **FEATURE (proposed, un-speced): `vortex ctx-tune <model>`** — automated
  context-length selection. Three parts: (1) workload profiler (largest
  artifact + tool-output budget + real session token usage from opencode
  session store), (2) model probe (needle test at 32k/64k/128k/256k +
  TTFT/TPS curve), (3) decision + application (recommend
  `max(workload_peak×2, artifact+budget)` clamped to the needle-validated
  ceiling, write into catalog `ctx_size` + opencode `limit.context`) with a
  compaction-frequency/TTFT watchdog that re-tunes only on >30% signal
  shift. CEO decision to build pending; raised 2026-08-18. Context choice
  should be a program's decision, not a human's.

## Session 2026-08-23 — M1 close-out: browser eyeball + status-doc reconciliation

  **Browser eyeball DONE (conductor, real headless Chrome at
  1280×900, screenshot reviewed).** Daemon served the dashboard on
  :9000 from this tree (`uvicorn vortex.app:build_app --factory`);
  findings:
  - Title bar "vortex · model menu" renders; dark theme, layout clean.
  - RAM meter live and consistent with `/api/status` (50.4 / 128 GiB,
    39.4%; blue fill ~40% of track).
  - Model menu lists all five catalog entries (deepseek-v4-flash-0731,
    Flash_IQ3XXS, qwen3.8-27b-8bit, mtplx-qwen38-27b-optimized-quality,
    vmlx-dsv4-configi-mlx) with idle status dots, per-model size column,
    and a `load` action button each — matches catalog.json exactly.
  - Down-state banner correctly ABSENT (daemon up); conflict card
    correctly dormant (no conflict active). Footer poll note present.
  - Known residual (not M1 scope): the conflict card only ever shows via
    `s.conflict`, which `GET /api/status` never carries — BACKLOG item 5.
  Eyeball evidence: screenshot retained in session record; daemon shut
  down after verification, port freed.

  **Status-document reconciliation** (this commit):
  - Retired: "milestone launch memory-blocked" (M1 ran green
    2026-08-22), "Lima gateway wiring + VM models.env unmet" (met and
    consumed by the real run), D-165 refreeze-mode open question
    (answered below), UI route/slicing open decision (settled by plan).
  - Preserved verbatim: all v1/v2/v3 freeze/plan/task/success evidence.
  - CLAUDE.md tech-stack testing line updated (16-legacy-test snapshot
    → frozen suite); `.manifest-project` re-pinned.

## Results

  Delta-mapped frozen tests green against spec v1 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated.

## Session 2026-08-22 (afternoon) — M1 run complete

  Milestone #1 (Router Phase 2 UI dashboard) executed end-to-end by the
  pipeline: freeze v1 -> plan -> T1+T2 attempt-1 green -> [success] a6f6ec6.
  Full frozen suite re-verified on host: 27/27. Dashboard live-serves 200.

  Incident trail (all resolved):
  - v1 freeze crashed twice post-apply (blueprint first-freeze old-contracts
    bug; VM git dubious-ownership). Manual completion missed ERD-DELTA-v1.md
    -> plan gate failed closed. Repaired 83918c0 (+correction row).
  - Blueprint bugs fixed upstream (6f37b21, 438d4c8, bd0231e, 8a247f8).
    The last fix closes the v1 ERD-delta contradiction by snapshotting the
    full initial ERD as ERD-DELTA-v1.md; all 467 control-plane selftests pass.
    Vortex's control-plane pin is aligned to 8a247f8.

  Open: CEO live acceptance of the served dashboard (Playwright-green and
  conductor visual QA are necessary, never sufficient under D-44). Conductor
  visual QA completed 2026-08-23; CEO acceptance remains pending.

## Results

  Delta-mapped frozen tests green against spec v2 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated.

## Results

  Delta-mapped frozen tests green against spec v3 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated.

## Session 2026-08-23 — conflict-card milestone and D-168 child live-fire

  **Product closure:** the dashboard conflict card now consumes the real
  model-load `409` detail, clears after a successful action, and no longer
  reads nonexistent `s.conflict` status data. The low-RAM VM also exposed and
  closed an idempotency defect: requesting an already-ready model no longer
  reports that same model as an eviction conflict. Spec v10 completed at
  `5f32f10` on plane `c66fa5779ab1`; 36/36 frozen tests and whole-source mypy
  were independently replayed green in the dev VM.

  **Control-plane closure:** Vortex live use exposed five child/composition
  defects after the original D-168 repair: real non-dry-run re-exec state,
  child working-directory preservation, child-repo sandbox mounting, stale
  one-file brief carry-forward, and future-DAG-file mypy coupling. Each was
  fixed upstream with a focused regression, the complete Blueprint suite was
  green before publication, and Vortex adopted the final published ref
  `c66fa57` in `526262d`. Blueprint reports 487/487 selftests at that ref.

  **Strict evidence still open:** Blueprint advanced from `6f8b6e8` to
  `9d431cd` during the real v4 run while the run remained pinned to its
  starting plane, proving the immutable/same-SHA behavior through that point.
  The run later halted on separate planning/product defects, so D-168 still
  needs one uninterrupted successful multi-task run that crosses a mid-run
  Blueprint advancement and records the unchanged starting SHA in both the
  success subject and metrics. Do not infer that proof from the later v10
  success, which began directly on `c66fa57`.

## Session 2026-08-23 — D-169 diagnosis taxonomy adoption

  Blueprint `5d4969c` adds the positive-evidence-only
  `transient_or_environmental` diagnosis and routes it to a preserved
  operator-review record plus a hard halt. The shell never automatically
  retries, re-probes, rewrites the plan, or sends the case to the TPM. Vortex
  adopted that exact published ref in `2a32945`; its inherited control-plane
  suite passed 490/490 in this child tree.

## Results

  Full frozen TPM suite green against spec v10 (on-demand regression check, D-112). Feature built and validated.

## Results

  Delta-mapped frozen tests green against spec v20 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated.

## Results

  Delta-mapped frozen tests green against spec v29 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated.

## Results

  Delta-mapped frozen tests green against spec v37 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated.

## Results

  Delta-mapped frozen tests green against spec v38 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated.

## Results

  Delta-mapped frozen tests green against spec v43 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated.

## Results

  Delta-mapped frozen tests green against spec v48 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v50 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Full frozen TPM suite green against spec v53 (on-demand regression check, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v56 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

### T13 close-out (v54–v56, 2026-12-13, TPM seat: Claude Code)

- Catalog resilience shipped: a duplicate or invalid row in
  `config/catalog.local.json` is set aside with its reason instead of
  stopping startup; an unreadable file is moved to
  `catalog.local.json.unreadable`; set-aside rows are written back on save;
  `/api/catalog` carries `rejected`; the dashboard shows
  "Not loaded from catalog.local.json".
- Host checks: ruff and mypy clean, 290 passed, coverage 90.8%. Live check on
  a throwaway instance (:9123, empty-model catalog) showed both rejection
  reasons on the dashboard.
- Freezes: 3 (v54 + two repairs). Coder calls: T1 8 attempts, T2 1, T3 1.
  Every T1 failure traced to the TPM's brief or mapping, not the coder.
- Post-`[success]` hand-fix count: 0.
- Known cosmetic gap (spec): a set-aside row that is not an object (for
  example a bare string) has no public id, so the dashboard labels it
  "whole file", the label meant for an unreadable file. Fix in the next
  milestone touching ui.py.
- Pipeline observation: the planning-only v56 freeze made subtree re-plan
  refuse ("file(s) left the inventory") and fall back to full plan emission.
  It still planned correctly.

## Results

  Delta-mapped frozen tests green against spec v58 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

### T14 close-out (v57–v58, 2026-12-13, TPM seat: Claude Code)

- Add now resolves and verifies a GGUF file: it uses the reported file if it
  exists, else the single match one folder deeper under the LM Studio models
  root; none or several -> refused ("not found" / "ambiguous"), nothing saved.
- Live check against the real library (read-only): the Qwen4 `ud` listing
  now resolves to `unsloth/Qwen4-35B-A3B-GGUF/UD-Q8_K_XL/…-00001-of-00002.gguf`.
- Host checks: ruff and mypy clean, 297 passed, coverage 90.9%.
- Freezes: 2 (v57 + planning-only repair v58). Coder calls: 5 for T1; every
  failure was ruff I001 on the import block the brief named but did not show.
- Post-`[success]` hand-fix count: 0.

## Results

  Delta-mapped frozen tests green against spec v60 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v61 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

### T15 close-out (v59–v61, 2026-12-13, TPM seat: Claude Code)

- Add builds a full llama.cpp launch for GGUF models: binary from
  `config/runtimes.local.json` (else Homebrew), `--alias --jinja -ngl 99`,
  `-c` capped at 131072, `--mmproj` when exactly one projector sits beside or
  above the file, MTP drafting for `qwen4exp`.
- Operator config set on this Mac: `config/runtimes.local.json` names the
  source build `~/src/llama.cpp/build/bin/llama-server` (gitignored).
- Live load (host, spare port 8398): the generated command for
  Qwen3.8-27B-OBLITERATED Q4_K_M loaded with its vision projector and 131K
  context and answered a chat request. Qwen4 (62 GB) was not loaded: it
  does not fit beside the running Splash Qwen4; its generated command
  carries the same flags as `start-qwen4.sh` except sampling and memory
  placement (out of scope).
- Freezes: 3. v60 (planning-only) renumbered tasks to the carried plan's
  ids; v61 removed a duplicated `--host/--port` suffix the v60 build left
  (found by inspecting the live command; the v59 tests read only the first
  occurrence). T1 also failed ruff I001 twice despite the exact import block
  in the brief, then passed after the EM consult.
- Host checks: ruff and mypy clean, 306 passed, coverage 91.1%.
- Post-`[success]` hand-fix count: 0 (the duplicate rode v61, not a hand-fix).

## Results

  Delta-mapped frozen tests green against spec v66 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v67 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v68 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v69 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v71 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v72 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v73 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v74 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v75 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v79 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v85 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v86 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v87 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v88 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v89 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v91 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v93 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Full frozen TPM suite green against spec v94 (on-demand regression check, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v96 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  SUCCESS WITH ACCEPTED FLAKE — not a clean run: tests/test_engine_routes.py::test_loaded_and_starting_models_use_their_engine, tests/test_serve.py::test_single_slot_load_in_flight_rejects_unload failed in the verdict run and passed on the re-runs, which is evidence of a flake, not proof (D-220). Delta-mapped frozen tests green against spec v97 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated.
WARNING (D-77): carried-forward node(s) failed in the full run — accepted as a flake on re-run evidence, not proven harmless (tests/test_engine_routes.py::test_loaded_and_starting_models_use_their_engine: 2/2 isolated passes; tests/test_serve.py::test_single_slot_load_in_flight_rejects_unload: 2/2 isolated passes; suite-order re-run green). Occurrences are tracked; the threshold routes a recurring test defect to the TPM. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v98 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v99 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Delta-mapped frozen tests green against spec v100 — feature done (verdict scope: mapped tests only, D-112). Feature built and validated. Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.

## Results

  Full frozen TPM suite green against spec v101 (on-demand regression check, D-112). Feature built; the CEO has not yet checked the product (D-44). Existing tests: no regressions — 38 passed, 0 skipped, 0 known failing.
