# ERD-DELTA v101 — fail fast on permanent load errors and allow forced restart

## Changed acceptance criteria

- AC-141: permanent HTTP load errors (409 cached failure, 400/404/422/500/501) raise `LoadFailureError` on the first anneal probe with the runtime's error message and stop retrying.
- AC-142: normal slow loading (503, 429, 502, 504, transport blips/timeouts, and transient loading 409) continues polling until ready.
- AC-143: `Lifecycle.spawn` aborts immediately on `LoadFailureError`, cleans up the spawned process and sidecar, and re-raises `LoadFailureError`, such that no listener remains on the port and the sidecar is absent.
- AC-144: `Manager.load` marks the operation terminal `error` / `failed` with the failure message and frees the operation slot, such that `ops.active()` is `None` and other models can load.
- AC-145: `POST /api/restart?force=true` overrides an in-flight load or unload operation, terminates verified Vortex-owned stuck processes (including pre-bind processes via sidecar pid/start_time while sparing unrelated or reused PIDs), keeps the aborted terminal operation state immutable against late worker updates, and preserves default 409 busy refusal and engine-update 409 protection, such that the stuck process is dead, the stuck operation stays `error` with `"aborted by forced restart"`, and the restart hook runs once.
- AC-146: the banner Restart control prompts for explicit confirmation to force restart when `POST /api/restart` returns 409 with an active operation, posts `/api/restart?force=true` on confirm, and shows the error without forcing on cancel or engine-update 409, such that a cancelled confirmation sends no forced request and re-enables the button.

## Superseded acceptance criteria

None. AC-20 and AC-133 remain intact for normal (non-forced) restarts; AC-145 and AC-146 extend them with explicit force-restart handling.

## Changed files

- `src/vortex/operations.py` — EDIT: make terminal operation states (`ready`, `unloaded`, `error`) immutable in `OperationStore.update`.
- `src/vortex/lifecycle.py` — EDIT: add `LoadFailureError`, extract error reasons from non-retryable HTTP responses in `_anneal_probe`, fail fast with cleanup in `Lifecycle.spawn`, and fall back to verified sidecar `(pid, start_time)` termination in `Lifecycle.terminate` when no listener is bound yet.
- `src/vortex/manager.py` — EDIT: surface `LoadFailureError` (and spawn exception) messages on the failed operation and release the active slot.
- `src/vortex/app.py` — EDIT: add `force: bool = False` query parameter to `POST /api/restart`.
- `src/vortex/banner_script.py` — EDIT: on 409 with `detail.operation`, ask explicit confirmation before posting `/api/restart?force=true`.

## Test-to-file mapping

* `tests/test_operations_terminal.py::test_operation_store_terminal_state_is_immutable`
    -> `src/vortex/operations.py`
* `tests/test_load_failure_and_force_restart.py::test_anneal_fails_fast_on_409_cached_load_error`
    -> `src/vortex/lifecycle.py`
* `tests/test_load_failure_and_force_restart.py::test_anneal_fails_fast_on_409_detail_and_plain_text`
    -> `src/vortex/lifecycle.py`
* `tests/test_load_failure_and_force_restart.py::test_anneal_fails_fast_on_non_retryable_http_errors`
    -> `src/vortex/lifecycle.py`
* `tests/test_load_failure_and_force_restart.py::test_anneal_keeps_retrying_transient_statuses_and_loading_409`
    -> `src/vortex/lifecycle.py`
* `tests/test_load_failure_and_force_restart.py::test_spawn_aborts_immediately_on_409_and_cleans_up`
    -> `src/vortex/lifecycle.py`
* `tests/test_load_failure_and_force_restart.py::test_terminate_kills_verified_prebind_sidecar_and_spares_reused_pid`
    -> `src/vortex/lifecycle.py`
* `tests/test_load_failure_and_force_restart.py::test_terminate_force_kills_sigterm_ignoring_prebind_sidecar`
    -> `src/vortex/lifecycle.py`
* `tests/test_load_failure_and_force_restart.py::test_manager_load_surfaces_failure_reason_and_frees_slot`
    -> `src/vortex/manager.py`
* `tests/test_load_failure_and_force_restart.py::test_manager_normal_slow_load_still_succeeds`
    -> `src/vortex/manager.py`
* `tests/test_load_failure_and_force_restart.py::test_force_restart_overrides_stuck_load_operation`
    -> `src/vortex/app.py`
* `tests/test_load_failure_and_force_restart.py::test_force_restart_completes_when_prebind_process_ignores_sigterm`
    -> `src/vortex/app.py`
* `tests/test_load_failure_and_force_restart.py::test_force_restart_overrides_stuck_unload_and_preserves_terminal_state`
    -> `src/vortex/app.py`
* `tests/test_load_failure_and_force_restart.py::test_force_restart_still_blocked_by_engine_update`
    -> `src/vortex/app.py`
* `tests/test_banner_script.py::test_both_buttons_are_wired`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_stop_and_restart_ask_first`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_stop_stops_and_a_failure_is_shown`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_restart_waits_for_the_new_vortex_and_loads_the_page_again`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_a_restart_that_fails_says_so`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_force_restart_on_busy_409_confirms_then_forces`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_force_restart_cancelled_keeps_error_and_reenables`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_engine_update_409_does_not_offer_force_restart`
    -> `src/vortex/banner_script.py`

## Task DAG

`src/vortex/manager.py` depends on `src/vortex/operations.py`, `src/vortex/lifecycle.py`
`src/vortex/app.py` depends on `src/vortex/manager.py`
`src/vortex/banner_script.py` depends on `src/vortex/app.py`

Task order: T1 (src/vortex/operations.py) -> T2 (src/vortex/lifecycle.py) -> T3 (src/vortex/manager.py) -> T4 (src/vortex/app.py) -> T5 (src/vortex/banner_script.py)

## Coder briefs (verbatim)

### T1 — src/vortex/operations.py

Update `OperationStore.update` in `src/vortex/operations.py` so a terminal operation cannot be overwritten by a late background worker.

1. Once an operation's `state` is terminal (`"ready"`, `"unloaded"`, or `"error"`), `OperationStore.update(op_id, ...)` must leave all fields (`state`, `phase`, `message`, `updated_at`) unchanged and return `False`.
2. Non-terminal operations (`"loading"`, `"unloading"`) continue to update normally and return `True`; missing operation IDs continue to return `False`.
3. Keep all snapshot copying, locking, `active()`, `active_for()`, and retention/pruning behavior unchanged.

Self-verify: after `update(op_id, state="error", phase="failed", message="aborted by forced restart")`, a subsequent `update(op_id, state="unloaded", phase="done")` or `update(op_id, state="error", message="exited early")` returns `False` and leaves `state == "error"` and `message == "aborted by forced restart"`.

### T2 — src/vortex/lifecycle.py

Extend `src/vortex/lifecycle.py` for permanent load-error fail-fast and verified pre-bind cleanup on `terminate`.

1. Export `LoadFailureError(RuntimeError)` at module level.
2. Helper to extract a concise reason from `httpx.Response`: parse JSON (catching `ValueError`); if dict, check `error.message` (when `error` is dict), `error`, `detail`, `message` (str) for first non-empty string, else stripped `resp.text` (max 300 chars), fallback `f"HTTP {resp.status_code}"`.
3. In `_anneal_probe(chat_endpoint, model_id)`: keep HTTP 200, transport retries, and `{429, 502, 503, 504}` unchanged. For other `status >= 400`, extract reason; if `409` with `"loading"` in `reason.lower()` and none of `"fail"`, `"error"`, `"unsupported"`, `"cannot"`, `"invalid"`, `"unable"`, return `False`; else raise `LoadFailureError(reason)` immediately (never swallowed by transport `except`).
4. In `Lifecycle.spawn(entry)`: on `LoadFailureError` from `_harmonic_ready(entry)`, exit the wait loop immediately, terminate and wait on the spawned process (`proc.terminate()`, wait briefly, `proc.kill()` + `proc.wait()`), remove the sidecar, and re-raise `LoadFailureError` with no listener remaining.
5. In `Lifecycle.terminate(entry)`: keep port-listener ownership checks when `_find_listening_pid(entry.port)` finds a PID. When `None`, read `self.sidecars.read(entry.public_id)`: if present with `pid` and `start_time`, verify `psutil.Process(pid)` is alive (not zombie) and `abs(proc.create_time() - start_time) <= 2.0`; if verified, call `proc.terminate()`, wait with `proc.wait(timeout=...)` catching `psutil.TimeoutExpired` (NOT `subprocess.TimeoutExpired`), on `psutil.TimeoutExpired` call `proc.kill()` and `proc.wait(timeout=5.0)` (ignoring `psutil.NoSuchProcess` if already gone), remove sidecar, return `True`. Otherwise spare the process, remove stale sidecar, return `False`.

Important: (a) never write bare `except: pass` without an inline comment (D-68); (b) in `_anneal_probe`, add `except LoadFailureError: raise` before catching transport/general errors; (c) in `spawn()`, kill/wait on child and remove sidecar before re-raising `LoadFailureError`; (d) on `psutil.Process.wait(...)`, catch `psutil.TimeoutExpired` so SIGTERM-ignoring processes are force-killed and sidecars cleaned up.

### T3 — src/vortex/manager.py

Update the background load worker in `src/vortex/manager.py` so permanent load failures report the exact reason and immediately free the operation slot.

1. In `Manager.load`'s background worker, when `lifecycle.spawn(entry)` raises `LoadFailureError` (or any exception), record the operation as terminal `state="error"`, `phase="failed"`, and `message=str(exc)` (using a non-empty fallback like `"load failed"` only if `str(exc)` is blank).
2. Ensure no lingering active operation remains in `OperationStore` for that model, so `ops.active()` and `ops.active_for(public_id)` return `None` immediately after the failure and a subsequent load of another model succeeds without returning `BusyError`.
3. Keep all existing load, unload, admission, duplicate-operation, and slow-load (`503` anneal) behavior unchanged.

Self-verify: when `spawn` raises `LoadFailureError("Unsupported nvfp4 PLE layout")`, the operation snapshot has `state == "error"`, `phase == "failed"`, `message == "Unsupported nvfp4 PLE layout"`, and `ops.active()` is `None`.

### T4 — src/vortex/app.py

Update `POST /api/restart` in `src/vortex/app.py` to support explicit forced restarts when a model load or unload is stuck.

1. Add query parameter `force: bool = False` to the `POST /api/restart` handler.
2. Keep the existing engine-update check at the top of `POST /api/restart` completely verbatim and unconditional: do NOT call `engine_updates.locked()` (no such attribute exists on `EngineUpdates`); keep the exact existing guard so an active engine binary update still raises HTTP 409 even when `force=True`.
3. For the `ops.active()` check:
   - When `active is not None` and `not force`: preserve the exact existing 409 response (`detail={"message": ..., "busy": True, "operation": active.id}`) and do not restart.
   - When `active is not None` and `force`: mark the stuck operation terminal via `ops.update(active.id, state="error", phase="failed", message="aborted by forced restart")`, look up `active.public_id` in `catalog` using `Catalog`'s existing lookup method (handling missing entry safely), terminate the stuck entry via `lifecycle.terminate(stuck_entry)` (adding `active.public_id` to `unloaded` if terminated), terminate all remaining `manager.all_ready()` entries (avoiding duplicate ids in `unloaded`), and proceed with `BackgroundTask(restart_daemon)`.
4. Response payload: when `force` is `False`, return the exact existing `{"restarting": True, "unloaded": unloaded}`; when `force` is `True`, return `{"restarting": True, "unloaded": unloaded, "forced": True}`.

Important: mypy failed because `EngineUpdates` has no attribute `locked`. Leave the existing engine-update busy guard in `POST /api/restart` untouched verbatim; only add `force: bool = False` and the `ops.active()` forced-abort branch below it.

### T5 — src/vortex/banner_script.py

Update the `restartvortex` click handler in `BANNER_SCRIPT` (`src/vortex/banner_script.py`) to offer an explicit confirmation for force restart when a load or unload is in progress.

1. Keep the initial `confirm("Restart Vortex? This unloads all loaded models, freeing their RAM, then starts a clean server.")`, button disabling, `POST /api/restart`, `waitForRestart`, and `setError("Restart failed: ...")` behavior intact.
2. When `POST /api/restart` responds with HTTP `409`:
   - Read the JSON body safely (falling back to `{}` on parse error) and inspect `detail = (body && body.detail) || {}`.
   - If `detail.operation` is truthy: prompt with `confirm("A load or unload is in progress. Force restart Vortex anyway? This aborts the stuck operation and unloads all loaded models.")`.
     - If cancelled: throw `new Error("a load or unload is in progress")` so `btn.disabled` resets to `false` and `setError("Restart failed: a load or unload is in progress")` is shown.
     - If confirmed: send `fetch("/api/restart?force=true", { method: "POST" })`; if that response is not `ok`, throw `new Error("restart " + r2.status)`; otherwise call `waitForRestart(btn, 0, false)`.
   - If `detail.operation` is absent (for example, an engine update 409 or a body without `detail`): do not show a second confirm; throw `new Error(detail.message || "a load or unload is in progress")`.

Self-verify: `BANNER_SCRIPT` still passes all `tests/test_ui_restart.py` checks (`confirm(` before `/api/restart` mentioning `unload` and `model`, `method: "POST"`, `disabled = true/false`, `setError("Restart failed` >= 2), and `POST /api/restart?force=true` is only sent after the second confirmation.
