# Vortex TODO — current actionable work

> Refreshed 2026-10-08 against Vortex `main` (`a0f30b1`), frozen spec **v43**
> (last `[success]` `d566092`, 2026-09-30), and the canonical register in
> `tasks/BACKLOG.md`. Since the 2026-09-23 refresh: **R1 and T1 are done**
> (v36 T1 admission policy + v37 under `swbp orchestrate`), v38 Restart
> Vortex, v39–v43 Add to Vortex (4 post-`[success]` hand-fixes, `d65e468`).
> No milestone spec is staged; the next milestone needs a feature choice. This is the short execution
> list; `BACKLOG.md` keeps the detailed history and original item numbers.
>
> Baseline: product suite 144 tests (coverage ~91%); GitHub CI and swbp-guard
> green on `2f46a09`. Since 2026-09-23 Vortex is a **builder-targeted app**
> (D-186): no control-plane files; every pipeline step runs as
> `~/dev/sw-dev-blueprint/scripts/swbp <cmd> --app ~/dev/vortex`, pinned by
> `.swbp`. Refreezes and builds run in the Lima `dev-vm` (D-152).
>
> Shipped since the v26 list: v27–v29 Stop Vortex, v30 anneal-probe model id,
> v31 RAM display parity, dashboard endpoint column, `nemotron` catalog entry,
> Splash/mtplx catalog entries, v32–v35 discovered-models, D-186 migration.

> **2026-12-04:** added T13–T18 from Qwen4-35B-A3B onboarding (`BACKLOG.md`
> #24–#29). The rest of this list wasn't re-verified in that pass.

## Legend

- **Criticality:** P0 blocks the pipeline/release path · P1 safety ·
  P2 roadmap value · P3 maintenance/optional · P4 housekeeping
- **Cost:** XS < 1h · S ≈ half day · M ≈ 1–2 days · L multi-day
- **Kind:** **milestone** = frozen spec → `swbp refreeze` → `swbp orchestrate`;
  **ad hoc** = direct change/operation, no refreeze;
  **decision** = CEO/TPM call first, then becomes one of the above

## Pending — ordered by criticality

| # | Item | Crit | Cost | Kind | Blocker |
|---|------|------|------|------|---------|
| ~~T13~~ | ~~Stay available when a local catalog entry is invalid (BACKLOG #24)~~ — DONE v56 (2026-12-13) | P1 | S/M | milestone | — |
| ~~T14~~ | ~~Resolve and verify the actual GGUF file before Add (BACKLOG #27)~~ — DONE v58 (2026-12-13) | P2 | S | milestone | — |
| ~~T15~~ | ~~Generate a working llama.cpp launch configuration (BACKLOG #26)~~ — DONE v61 (2026-12-13) | P1 | M | milestone | — |
| T16 | Protect active workloads during restart (BACKLOG #25) | P1 | M | decision → milestone | CEO call: confirm-before-terminate, restart continuity |
| T17 | Splash entry alongside llama.cpp for the same model (BACKLOG #28) | P2 | M | milestone (may share with T15; separate acceptance tests) | — |
| T18 | Normalize thinking-off request per runtime (BACKLOG #29) | P3 | S | milestone | — |
| T10 | vmlx live exercise (+ provisioning/tuning v2) | P2 | M + operator | ad hoc (exercise); v2 = milestone | ~35 GB free RAM; drive from outside the session |
| T3 | Remove Starlette TestClient deprecation warning | P3 | S/M | milestone (dependency change) | CEO approval for httpx2 |
| T12 | Build `vortex ctx-tune <model>`? | P3 | L if built | decision → milestone | CEO call (recommendation: defer until after T1) |

## Details

### T13–T18 — Qwen4 onboarding follow-ups (added 2026-12-04)

- Full specs live in `BACKLOG.md` #24–#29; #22 (labels milestone) also gained
  the LM Studio GGUF `ud` fixture.
- **Order:** T13 → T14 → T15; decide T16 in parallel; T17 may share T15's
  milestone but with its own acceptance test; T18 last.

### T10 — vmlx live exercise / provisioning v2

- **State:** load reaches the memory gate correctly (409, `required_gb: 100.8`)
  but the only eviction candidate is the model serving the working session.
- **Done when:** a real vmlx load → ready → proxy → unload cycle succeeds and
  the evidence is recorded.

### T3 — TestClient deprecation warning

- `StarletteDeprecationWarning` (httpx → httpx2) from `fastapi/testclient.py`.
  Fix is a dependency migration touching `requirements.txt`/`pyproject.toml`
  and tests → maintenance milestone.

### T12 — decision

- Note at `tasks/T12-ctx-tune-decision.md` (build / no-build / defer).

## Closed since the last refresh

- **R1** first real milestone under `swbp orchestrate` — v37 `[success]`
  `c1e8aba` (2026-09-23); v38 and v43 since.
- **T1** fail-safe admission under uncertain occupancy — v36 (AC-13..AC-16).
- **T7** model-specific Git provenance — Blueprint D-174 commit broker (M1).
- **T11** second OSS adoption subject — rich 15.0.0 (`~/dev/rich-adoption`, D-175).

- **T2** continuous readiness — no-code acceptance (2026-09-01).
- **T4** publish docs — pushed; CI green.
- **T5** D-168 plane live-fire — superseded by R1 (D-186, 2026-09-23).
- **T6** organic escalation-ladder climb — validated via Testchat v115 (2026-09-03).
- **T8** Testchat recut — done, v119 `aa3deea` (2026-09-02).
- **T9** `LLM_ENDPOINT` cutover — done 2026-10-12 (testchat `1ba8cc1`):
  `.env`/`.env.example` point chat at `http://127.0.0.1:9000/v1/chat/completions`
  with `LLM_MODEL=qwen3.8-flash-next-4-8bit`; live round-trip through the real
  app streamed clean; rollback is an env swap (LM Studio must have a model
  loaded — it now sits idle since Vortex owns loading); `list_models`' admin
  probe degrades gracefully to a 404; frozen suite 258 passed. Code defaults
  stay at `:1234` (changing them is a spec change, not done here).
- **H1** launchd auto-start — dropped 2026-10-13: the CEO does not want Vortex
  starting at login. Start it with `Vortex.app` as before. Don't re-propose.

## Recommended order

1. T13 → T14 → T15 (Qwen4 onboarding fixes), with the T16 decision in parallel; then T17, T18.
2. T10 when host memory allows.
3. T3 / T12 as their decision gates open.
