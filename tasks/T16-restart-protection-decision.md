# T16 — Protect active workloads during restart (decision note)

> Milestone kickoff for `tasks/BACKLOG.md` #25. Records the problem, the two
> policy decisions (confirm-before-terminate and restart continuity), the
> target API/UI contract, and the blind-test plan. Implementation lands through
> the normal Vortex `swbp` milestone pipeline after PRs #3–#7 merge to `main`.

## Problem

`POST /api/restart` (`src/vortex/app.py`) currently checks only `ops.active()`
(in-flight load/unload operations). If none is active, it immediately calls
`lifecycle.terminate(entry)` on every ready model and returns the `unloaded`
list only *after* killing them. Three gaps follow:

1. **No API-level confirmation gate.** Only the dashboard button (`src/vortex/ui.py`)
   prompts with a generic browser `confirm()`. Scripts, CLI tools, or agents
   calling `POST /api/restart` terminate running models without seeing which
   models are affected.
2. **No in-flight inference tracking.** `/v1/chat/completions` does not track
   active streaming or non-streaming requests, so a restart can kill a model
   mid-generation (observed twice on 2026-12-04 with `Qwen3.8-27B-MLX-8bit`).
3. **Unnecessary model teardown on daemon restart.** Restarting the daemon to
   reload `config/catalog.json` / `config/catalog.local.json` or code changes
   unloads every loaded model, even though model runtimes already run in their
   own sessions and sidecar re-adoption was proven on 2026-08-21.

## Policy decisions

### 1. Active workload protection (confirm-before-terminate)
- **Track in-flight chat requests** per model (`in_flight_by_model`) around both
  streaming (`StreamingResponse` generator `finally`) and non-streaming paths
  in `POST /v1/chat/completions`.
- **Refuse by default (`409`)** when `POST /api/restart` would disturb active
  work:
  - Always refuse with `409` if any `/v1/chat/completions` request is in flight
    (unless `force=true`), returning `active_requests` and `loaded` model IDs.
  - When unloading models (`unload=true`), refuse with `409` if any model is
    currently loaded and `confirm=true` (or `force=true`) was not supplied,
    returning the affected `loaded` model IDs so callers can inspect and
    confirm before termination.
- Existing `409` guard when `ops.active()` is non-null (load/unload in flight)
  remains unchanged.

### 2. Restart continuity (model processes vs. open HTTP streams)
- **Loaded model processes survive a normal daemon restart.** Default
  `POST /api/restart` restarts the Vortex daemon *without* calling
  `lifecycle.terminate(entry)` on ready models. On boot, the new daemon
  re-adopts running models via their existing sidecars, so open chat clients
  (e.g. Testchat, OpenCode) continue working on their next turn with no model
  reload.
- **Explicit clean-slate option.** Callers that intentionally want every model
  unloaded pass `unload=true` (and `confirm=true` when models are loaded).
- **In-flight SSE/HTTP streams are NOT migrated across process exit.** Keeping
  a live TCP/HTTP stream open across a uvicorn restart requires socket/FD
  handoff or a separate proxy layer, which is out of scope. Instead, in-flight
  streams are protected by refusing restart (`409`) while active requests are
  running unless `force=true`.

## Target API and UI contract

- `POST /api/restart` (query params or JSON body: `unload: bool = False`,
  `confirm: bool = False`, `force: bool = False`):
  - If `ops.active()` is set → `409` with existing `{"busy": true, "operation": ...}`.
  - If any `/v1/chat/completions` request is in flight and not `force` → `409`
    with `{"message": ..., "active_requests": <int>, "active_models": [<ids>], "loaded": [<ids>], "requires_confirmation": true}`.
  - If `unload=True` and `loaded` is non-empty and not (`confirm` or `force`) →
    `409` with `{"message": ..., "loaded": [<ids>], "active_requests": 0, "requires_confirmation": true}`.
  - Otherwise:
    - If `unload=True`, terminate every ready model and return
      `{"restarting": true, "unloaded": [<ids>], "preserved": []}`.
    - If `unload=False` (default), leave ready models running and return
      `{"restarting": true, "unloaded": [], "preserved": [<ids>]}`.
    - Invoke `restart_daemon` after the response is sent.
- Dashboard (`src/vortex/ui.py`):
  - Restart control sends `POST /api/restart` (preserving loaded models by
    default) and surfaces the exact `409` detail (active requests / loaded
    models) in `#uierror` or a confirmation prompt if the user chooses to force
    or unload.

## Blind-test plan

1. **Default restart preserves loaded models:** with a ready model and zero
   in-flight chat requests, `POST /api/restart` returns `200` with
   `preserved: [<id>]`, `unloaded: []`, does not terminate the model process,
   and invokes the restart hook once.
2. **In-flight chat blocks restart:** while a streaming or non-streaming
   `/v1/chat/completions` request is active, `POST /api/restart` returns `409`
   naming the active model and request count, does not terminate any model, and
   does not invoke the restart hook. Once the stream finishes (or errors), the
   counter returns to `0` and restart succeeds.
3. **Forced restart overrides in-flight block:** `POST /api/restart?force=true`
   proceeds even when a chat request is active.
4. **Unload restart requires confirmation when models are loaded:**
   `POST /api/restart?unload=true` with a ready model returns `409` listing
   `loaded: [<id>]` and terminates nothing; repeating with
   `unload=true&confirm=true` terminates the model and returns `200` with
   `unloaded: [<id>]`.
5. **Existing `ops.active()` guard preserved:** an in-flight load/unload
   operation still returns `409` with `"busy": true` regardless of flags.

## Done when

- PRs #3–#7 are merged to `main`.
- PRD scope and acceptance criteria for T16 are added and frozen via
  `swbp refreeze`.
- Blind tests and implementation pass `swbp orchestrate` and full CI gates.
