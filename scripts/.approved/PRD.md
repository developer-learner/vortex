# PRD — vortex router phase 2 UI (M1: operator dashboard)

## Problem

Vortex's management surface is headless: knowing *what is loaded, how much
RAM is left, and why a load was refused* requires CLI calls. The owner-
operator's recurring question is visual, and the answer should be one
browser tab away.

## Product

A server-rendered dashboard served by the vortex daemon itself at
`http://127.0.0.1:9000/`. One page, no framework, no new dependencies,
no external assets. The page is a thin client over the EXISTING management
API (`/api/status`, `/api/catalog`, `/api/models/{id}/load|unload`,
`/api/operations/{id}`) — it introduces no new endpoints and never invents
states beyond what those return.

## M1 scope (this milestone)

- **Model menu**: every catalog entry with live state (idle/loading/ready/
  unloading), runtime, port, RAM estimate, and one-click load/unload.
- **RAM meter**: used/total from `/api/status`, animated bar with warn
  (>70%) and danger (>85%) zones.
- **Action feedback**: load/unload buttons poll `/api/operations/{id}` and
  render real transition states; buttons disable while busy.
- **Conflict explanation**: when a load returns 409, show the refusal
  message, `required_gb`, and eviction candidates. Eviction is NEVER
  automatic — the card informs, the operator acts.
- **Daemon-down state**: if the API is unreachable, a friendly message
  with the start command — never a blank page or traceback.

## Explicitly out of scope for M1

Chat/inference surface (clients already have that), auth (daemon is
local-only), provisioning/tuning UI, multi-host fleet view, HTMX or any JS
framework, external CSS/JS/font assets.

## Success criteria

The frozen test suite is the binding definition (D-54). Informally: the
CEO opens `http://127.0.0.1:9000/` in a browser and can see machine state
at a glance and load/unload models with one click; conflicts explain
themselves; a stopped daemon explains itself too.

## v14 scope (engine wrappers inventory)

The operator's machine holds inference engine wrappers beyond what
`config/catalog.json` happens to reference — oMLX, mtplx, ollama, LM
Studio, llama-server/llama-cli, vLLM, mlx-lm. The daemon should report,
read-only, which of those wrappers are installed on the host, and surface
any that are installed but not yet referenced by any catalog entry, so the
owner can tell at a glance what Vortex could be pointed at.

- **Discovery module**: a vetted registry of wrappers is probed
  read-only. A wrapper counts as installed when its binary/app resolves on
  PATH or at a known install path. Detection never launches, loads, or
  alters any wrapper; the only subprocess ever spawned is a bounded
  version probe.
- **Inventory route**: `GET /api/engine-wrappers` returns the installed
  wrappers with name, kind, binary path, version string, default service
  port, live-port flag, and whether a catalog entry already references it.
- **Rescan route**: `POST /api/engine-wrappers/discover` forces a fresh
  scan and reports which installed wrappers are NOT referenced by any
  catalog entry (`newly_found`).
- **Dashboard section**: a second table on the same dashboard page lists
  installed wrappers; a Discover control triggers a rescan and flags
  newly-found wrappers.

## v14 acceptance criteria

- **AC-1:** the daemon exposes an engine-wrapper inventory at
  `GET /api/engine-wrappers` such that the response lists every installed
  wrapper defined by the vetted registry, each carrying name, kind,
  installed (always true for listed wrappers), binary_path, version, port,
  port_open, and in_catalog.
- **AC-2:** wrapper detection consults only the vetted registry (omlx,
  mtplx, ollama, lmstudio, llama-server, llama-cli, vllm, mlx-lm) such
  that no process or binary outside the registry is ever reported and the
  new module has no third-party dependencies.
- **AC-3:** `POST /api/engine-wrappers/discover` forces a fresh scan such
  that the response includes newly_found, the names of installed wrappers
  referenced by no catalog entry.
- **AC-4:** discovery never launches, loads, or alters any wrapper such
  that the only subprocess ever spawned is a bounded version probe (≤3s
  timeout) and repeated inventory reads are served from a short-lived
  cache.
- **AC-5:** the dashboard renders an "Engine wrappers" section such that
  each installed wrapper shows kind, binary path, version, port (with a
  live/open indication), and catalog status, refreshed on the existing
  poll cadence.
- **AC-6:** the dashboard provides a Discover control such that clicking
  it calls `POST /api/engine-wrappers/discover` and marks installed
  wrappers that are absent from the vortex catalog.

## v27 scope (operator shutdown control)

Vortex is launched from an app, but the dashboard offers no way to power it
back down. The owner-operator's ask is a single control that stops Vortex
cleanly from the page itself: unload every loaded model — freeing its RAM and
closing its port — and then stop the daemon, returning the machine to a clean
state. Stopping is deliberate and destructive, so the control is gated behind
an explicit confirmation.

- **Shutdown route**: a new `POST /api/shutdown` endpoint that unloads every
  loaded model, then signals the daemon to stop. The unload runs first, so
  the RAM is actually reclaimed — the model processes are session-leaders
  that would otherwise outlive the daemon. The daemon-stop signal is an
  injectable hook, so the behaviour is testable without killing the caller.
- **Stop control**: a Stop Vortex button in the dashboard header. Clicking it
  first requires the operator to confirm a warning; only on confirmation does
  the page call the shutdown route and fall back to the existing
  daemon-unreachable state. A cancelled confirmation leaves Vortex running.

## Explicitly out of scope for v27

A restart/relaunch control (the launcher owns start), a graceful per-client
drain, scheduling or auto-shutdown, and any confirmation UI beyond the
browser's native `confirm()`.

## v27 acceptance criteria

- **AC-7:** the daemon exposes `POST /api/shutdown` such that the call
  unloads every currently-loaded model — each loaded entry's process is
  terminated and its public id returned in the response `unloaded` list — and
  then invokes an injectable daemon-stop hook after the response body is
  sent, such that the response is `{"stopping": true, "unloaded": [<ids>]}`
  and the hook is called exactly once.
- **AC-8:** the dashboard header provides a Stop Vortex control such that
  clicking it first requires the operator to confirm a warning that every
  loaded model will be unloaded, and only on confirmation issues
  `POST /api/shutdown` and falls back to the daemon-unreachable state, such
  that a cancelled confirmation leaves Vortex running and sends no request.

## v32 scope (LM Studio library discovery)

Every loadable model must be hand-added to `config/catalog.json` today. The
owner-operator wants to *browse the models a library wrapper has already
downloaded* — LM Studio first — directly on the dashboard, so the catalog can
be grown from what the machine already holds instead of from memory. This
milestone delivers the read-only browse surface only; it never mutates the
catalog and never loads a model. It preserves config-first: a discovered model
is reported as DISCOVERED, never made loadable, exactly as the discovery layer
already reserves ("discovered, not configured").

- **Model discovery**: a library wrapper that exposes an OpenAI-style library
  listing (LM Studio on :1234, via `GET /api/v1/models`) is probed read-only.
  Each downloaded model is reported with its key, display name, publisher,
  architecture, quantization, size, parameter string, max context, format,
  whether the wrapper currently has it loaded, its source wrapper, and whether
  a catalog entry already references it. An unreachable library yields no
  models, never an error.
- **Inventory route**: `GET /api/discovered-models` returns the discovered
  models. **Rescan route**: `POST /api/discovered-models/discover` forces a
  fresh probe and reports which discovered models are NOT referenced by any
  catalog entry (`newly_found`).
- **Dashboard section**: a "Discovered models" table on the same dashboard
  page lists the library's models; a Scan control triggers a rescan and flags
  models absent from the catalog.

## Explicitly out of scope for v32

Promotion of a discovered model into the catalog (a later milestone: entry
synthesis, port allocation, launch-command derivation), loading a discovered
model, LM Studio as the runtime loader (presets/chat templates/JIT), auto
download of models not yet downloaded, and non-LM-Studio libraries (a later
add on the same route shape).

## v32 acceptance criteria

- **AC-9:** the discovery layer exposes `discover_models` such that probing a
  library wrapper's `/api/v1/models` listing yields one DiscoveredModel per
  downloaded entry carrying key, display_name, publisher, architecture,
  quantization, size_bytes, params, max_context, fmt, loaded, source, and
  in_catalog, where in_catalog is true exactly when the model's key matches a
  catalog entry's upstream alias, an entry without a key is skipped, and an
  unreachable library yields an empty list rather than raising.
- **AC-10:** the daemon exposes `GET /api/discovered-models` returning the
  discovered models with all of the above fields, and
  `POST /api/discovered-models/discover` forcing a fresh probe such that the
  response includes newly_found, the keys of discovered models referenced by
  no catalog entry; discovery is injected into the app exactly as wrapper
  discovery is, so the routes are exercisable without a running library.
- **AC-11:** the dashboard renders a "Discovered models" section such that each
  discovered model shows its key, publisher, quantization, and catalog status
  on the existing poll cadence, and provides a Scan control such that clicking
  it calls `POST /api/discovered-models/discover` and marks discovered models
  absent from the catalog.

## v36 scope (fail-safe admission under uncertain occupancy — T1)

Scope brief: the outcome is that Vortex never admits a load it cannot cover
because a catalog port is held by a process it cannot identify, or because a
port scan was incomplete. Such an entry's catalog RAM estimate is counted —
once — in admission, it is never offered for eviction, and a load that cannot
fit is refused even when nothing is evictable. Policy chosen: option 2 of the
T1 decision note (count the catalog estimate); host-available memory as an
extra bound (option 3) is deferred. One file changes: `src/vortex/manager.py`.
Expected time band: 10–25 minutes of pipeline time.

## Explicitly out of scope for v36

Using host-available memory (`psutil.virtual_memory().available`) as an
additional bound, evicting or killing unidentified processes, and any change
to how ports are scanned or processes identified.

## v36 acceptance criteria

- **AC-12:** WHEN another catalog entry's port scan is incomplete or its port
  holds a process Vortex cannot identify, THE SYSTEM SHALL count that entry's
  catalog RAM estimate in load admission, such that a load that only fits by
  ignoring it is refused with MemoryConflict and no load operation starts.
- **AC-13:** THE SYSTEM SHALL never offer such an uncertain entry as an
  eviction candidate, such that `eviction_required` lists only identified
  loaded entries.
- **AC-14:** WHEN another entry's runtime is identified (verified this session
  or not), THE SYSTEM SHALL keep counting its estimate and offering it for
  eviction as before, such that an over-subscribing load is still refused
  with that entry among the eviction candidates.
- **AC-15:** WHEN other catalog entries are simply unloaded (no process on
  their port), THE SYSTEM SHALL not count them, such that a load that fits the
  budget is admitted.
- **AC-16:** THE SYSTEM SHALL count an uncertain entry already held as ready
  only once, and SHALL never count the load target against itself, such that
  a load that fits under single counting is admitted.
- **AC-17:** WHEN a load is refused and nothing loaded can be evicted, THE
  SYSTEM SHALL say in the MemoryConflict message that the memory is held by a
  process Vortex cannot identify and name the uncertain entries, such that
  the refusal explains itself.

## v38 scope (operator restart control)

Scope brief: the outcome is a Restart Vortex control in the dashboard that
returns Vortex to a clean, live state in one click — every loaded model is
unloaded (RAM freed, ports closed), the daemon exits, and a fresh daemon is
started from the same command line, re-reading `config/catalog.json`. Today
picking up a catalog edit means Stop Vortex, then relaunching Vortex.app by
hand. This deliberately reverses v27's out-of-scope note ("a restart/relaunch
control (the launcher owns start)"): the CEO asked for it on 2026-09-29, with
models unloaded rather than carried across the restart.

Essential scope, three files:
- `src/vortex/restart.py` (NEW) owns the relaunch mechanism only: a detached
  helper that waits for a given process to exit, then runs a given command in a
  given directory. It knows nothing about FastAPI, models, or the catalog.
- `src/vortex/app.py` adds `POST /api/restart`: refuse while a load/unload is in
  flight; otherwise unload every loaded model, then invoke an injectable
  restart hook after the response is sent. The default hook starts the
  relauncher with this process's own interpreter + argv and cwd, then stops
  this process exactly as shutdown does.
- `src/vortex/ui.py` adds the header button, confirm gate, in-flight
  disabling, the wait-for-new-daemon poll, reload, and visible failure.

Deferred: carrying loaded models across a restart (sidecar re-adoption), a
restart from the CLI, restarting the model runtimes themselves, and any
server-side boot identifier for the poll. Expected time band: 20–45 minutes
of pipeline time.

## Explicitly out of scope for v38

Keeping models loaded across the restart, killing or restarting processes
Vortex cannot identify, relaunching through Vortex.app, a restart schedule or
watchdog, and any confirmation UI beyond the browser's native `confirm()`.

## v38 acceptance criteria

- **AC-18:** WHEN `POST /api/restart` is called and no load or unload
  operation is in flight, THE SYSTEM SHALL terminate every loaded model's
  process, return `{"restarting": true, "unloaded": [<public ids>]}` with
  status 200, and invoke the injectable restart hook exactly once after the
  response is sent, such that the model is no longer advertised on
  `/v1/models` and its port is closed.
- **AC-19:** THE SYSTEM SHALL keep restart and shutdown distinct, such that
  `POST /api/restart` never invokes the shutdown hook and
  `POST /api/shutdown` never invokes the restart hook.
- **AC-20:** IF a load or unload operation is in flight when
  `POST /api/restart` is called, THEN THE SYSTEM SHALL respond 409 with a
  `detail` carrying `"busy": true` and the in-flight operation id, and SHALL
  neither unload any model nor invoke the restart hook, such that the
  in-flight operation is still reported as in progress and the restart hook
  has not been called.
- **AC-21:** THE relauncher SHALL wait until the given process id has exited
  before running the given command, SHALL run it in the given working
  directory, and SHALL run detached in its own session, such that the new
  daemon survives the old daemon's exit.
- **AC-22:** the dashboard header SHALL provide a Restart Vortex control
  beside Stop Vortex such that clicking it first requires the operator to
  confirm a warning that every loaded model will be unloaded, and a cancelled
  confirmation sends no request and leaves Vortex running.
- **AC-23:** WHILE a restart is in flight, THE dashboard SHALL keep the
  Restart control disabled, SHALL poll `/api/status` until the new daemon
  answers, and SHALL then reload the page.
- **AC-24:** WHEN the restart request fails (including the 409 busy refusal)
  or the new daemon does not answer within the poll budget, THE dashboard
  SHALL show an error beginning "Restart failed" and SHALL re-enable the
  Restart control.

## v39 scope (add discovered models to Vortex)

Scope brief: the outcome is that a model the operator downloads in LM Studio
becomes loadable in Vortex with one click — no hand-written catalog entry.
Today discovery (v32) only lists library models; making one loadable means
editing `config/catalog.json` by hand. v39 adds an "Add to Vortex" control per
discovered model, an "Add all new" control, and a Remove control for entries
added this way. Config-first is preserved and restated: scanning still never
makes a model loadable — only the operator's click does, and every added entry
is an ordinary catalog entry with the same validation and safety invariants
(single-owner ports, identified-process termination).

The CEO fixed four policies on 2026-09-30:
1. Runtime rule: an MLX model is served by `mlx-serve --model <path>`; a GGUF
   model by `llama-server -m <path>`; anything else (embeddings, unknown
   formats) is refused with a stated reason.
2. Added entries persist in a separate, gitignored `config/catalog.local.json`
   merged at startup, so clicks never dirty the committed catalog.
3. Controls: one Add per discovered model plus "Add all new" (confirmed).
4. A Remove control for added entries.

Essential scope, five files: `src/vortex/discovery.py` (each discovered model
carries its on-disk path, read from LM Studio's `lms ls --json`; "in catalog"
also matches by path), `src/vortex/catalog_synth.py` (NEW — the pure
discovered-model → catalog-entry rule), `src/vortex/catalog.py` (entry origin
and source path, local-catalog merge, add, remove, save), `src/vortex/app.py`
(three routes and local-catalog persistence), `src/vortex/ui.py` (the
controls). Deferred: auto-add on download, per-model runtime override, tuning
flags (MTP, context size) on added entries, non-LM-Studio libraries, and
verifying an added model can actually load (the first load's readiness probe
is that check). Expected time band: 45–90 minutes of pipeline time.

## Explicitly out of scope for v39

Loading a model as part of adding it, editing an added entry, removing
entries that came from `config/catalog.json`, choosing among several runtimes
per format, downloading models, and any limit on how many models are loaded.

## v39 acceptance criteria

- **AC-25:** THE discovery layer SHALL report, for each discovered model, the
  absolute on-disk path LM Studio's `lms ls --json` gives for that model key
  (joined onto the LM Studio models root), or no path when the listing omits
  the key or cannot be read, such that a model whose files are known carries a
  path and an unreadable listing never raises.
- **AC-26:** THE discovery layer SHALL mark a discovered model as in the
  catalog WHEN its key equals an entry's upstream alias OR its path equals an
  entry's source path or appears in an entry's launch command, such that a
  model already served by a hand-written entry is not reported as newly found.
- **AC-27:** WHEN a discovered MLX model with a known path is synthesized, THE
  SYSTEM SHALL produce an entry whose launch command runs mlx-serve on that
  path on the lowest free port in 8200–8299, such that the entry passes catalog
  validation, records the path as its source path, and has origin "local".
- **AC-28:** WHEN a discovered GGUF model with a known path is synthesized, THE
  SYSTEM SHALL produce an entry whose launch command runs llama-server with
  `-m <path>` on the lowest free port in 8200–8299, such that it passes catalog
  validation with origin "local".
- **AC-29:** IF a discovered model has no known path, an unsupported format, no
  architecture, an id or path already in the catalog, or no free port remains,
  THEN synthesis SHALL raise SynthesisError naming the reason, such that no
  entry is produced.
- **AC-30:** THE synthesized entry SHALL estimate RAM as the model size plus
  10% (rounded to 0.1 GB) and SHALL be exclusive exactly when that estimate
  exceeds 40 GB, such that large models evict others on load as hand entries do.
- **AC-31:** WHEN `POST /api/discovered-models/{key}/add` names a discovered
  model that synthesizes, THE SYSTEM SHALL add the entry to the live catalog
  and persist it to the local catalog file, such that the response is 201 with
  the added entry, `/api/catalog` lists it with origin "local", and the model
  can be loaded without a restart.
- **AC-32:** IF the key is not a discovered model, THEN the add route SHALL
  respond 404; IF synthesis raises SynthesisError, THEN it SHALL respond 422
  with the reason, such that nothing is added and the local file is unchanged.
- **AC-33:** WHEN `POST /api/discovered-models/add-new` is called, THE SYSTEM
  SHALL rescan and add every discovered model not in the catalog that
  synthesizes, such that the response lists added ids and skipped keys with
  their reasons, and ports never collide between models added in one call.
- **AC-34:** WHEN `DELETE /api/catalog/{public_id}` names an entry with origin
  "local" that is not loaded and has no operation in flight, THE SYSTEM SHALL
  remove it from the live catalog and the local file, such that it is no
  longer listed or loadable; IF the entry is unknown THEN 404; IF it came from
  `config/catalog.json`, is loaded, or has an operation in flight THEN 409
  with the reason, such that nothing is removed.
- **AC-35:** WHEN the daemon starts, THE SYSTEM SHALL merge the entries of
  `config/catalog.local.json` (if present) into the catalog with origin
  "local", rejecting duplicate ids or ports exactly as config entries are,
  such that added models survive a restart.
- **AC-36:** THE dashboard SHALL offer an Add control on each discovered model
  not in the catalog and an "Add all new" control that first confirms, SHALL
  offer a Remove control that first confirms on each catalog entry whose
  origin is "local", and SHALL refresh the catalog and discovered lists after
  each succeeds, such that a cancelled confirm sends no request.
- **AC-37:** WHEN an add, add-all, or remove request fails, THE dashboard
  SHALL show an error beginning "Add failed" or "Remove failed" with the
  server's reason, and WHEN add-all skips models THE dashboard SHALL list the
  skipped keys and reasons, such that no failure or skip is silent.

## v45 scope (speed test page)

Scope brief: the outcome is a Speed page in Vortex where the operator can see
how fast every loadable model is on this machine and measure any of them on
demand, so model choice (for example, which model to seat as the pipeline's
coder) rests on numbers measured the same way, not on remembered benchmarks.
The CEO asked for it on 2026-10-10 and approved a look-and-feel mockup
(`examples/speed-mockup/index.html`, dummy data, not a spec).

Every catalog model is listed. A model never tested shows a dash. The
operator ticks up to three models and starts one test run; Vortex tests them
one after another. A model that is not loaded is loaded for its test and
unloaded again afterwards; a model already loaded is tested and left loaded.
A model that will not fit in memory next to what is loaded is skipped with a
reason; Vortex never unloads another model to make room. While a run is in
progress, load and unload requests are refused so the measurement is not
disturbed. Each model's latest result is kept across restarts.

A test measures three numbers with the same fixed prompt at temperature 0:
speed for one request (tokens per second), speed for four requests at once
(total tokens per second), and time to the first token.

## Explicitly out of scope for v45

Answer quality or correctness scoring, history or charts of past results,
custom prompts or lengths, streaming-based timing, testing models outside the
catalog, automatic eviction to make room, scheduling or repeating tests, and
guarding against a pipeline milestone running at the same time (the page
warns instead).

## v45 acceptance criteria

- **AC-38:** WHEN a speed test runs against a serving model, THE SYSTEM SHALL
  send one request limited to 1 token, then one request limited to 256
  tokens, then four requests limited to 256 tokens at the same time, all with
  the same fixed prompt, temperature 0 and no streaming, and SHALL report
  `single_tps` (the 256-token request's completion tokens over its wall time),
  `multi_tps` (the four requests' total completion tokens over the wall time
  from the first start to the last finish) and `first_token_s` (the 1-token
  request's wall time, rounded to milliseconds), such that both speeds are
  positive and the first-token time is a non-negative number for a serving model.
- **AC-39:** IF a test request fails to connect, is answered with a non-200
  status, or its reply carries no `usage.completion_tokens`, THEN THE SYSTEM
  SHALL fail that model's test with a short reason, such that no result is
  recorded for it.
- **AC-40:** WHEN a model's test succeeds, THE SYSTEM SHALL store the result
  with a `tested_at` time ("YYYY-MM-DD HH:MM") as that model's latest result,
  replacing only that model's previous result, in a file that survives
  restarts, such that a missing or unreadable file reads as no results.
- **AC-41:** THE SYSTEM SHALL list every catalog model, in catalog order, on
  `GET /api/speed` with its id, display name, quant, runtime, memory estimate,
  load state, latest result (null if never tested) and its status in the
  latest run (null if not in it), together with whether a run is in progress
  and the selection limit of 3.
- **AC-42:** WHEN `POST /api/speed/run` names 1 to 3 distinct catalog models
  and no run is in progress, THE SYSTEM SHALL answer 202 and test them one
  after another in the background; IF the selection is empty, longer than 3,
  has duplicates or unknown ids THEN 400, and IF a run is in progress THEN
  409 busy, such that a refused request starts nothing.
- **AC-43:** WHEN a run reaches a model that is not loaded, THE SYSTEM SHALL
  load it, test it, and unload it again; WHEN it reaches a model that is
  already serving, THE SYSTEM SHALL test it and leave it loaded, such that
  every model ends the run in the load state it started in.
- **AC-44:** IF a model will not fit in memory next to the loaded models,
  THEN THE SYSTEM SHALL skip it with a reason saying it won't fit, such that
  it is never started and no other model is unloaded.
- **AC-45:** IF a model fails to load or its test fails, THEN THE SYSTEM SHALL
  mark it failed with the reason, unload it if the run loaded it, and go on
  to the next model, such that one failure never stops the run.
- **AC-46:** WHILE a run is in progress, THE SYSTEM SHALL refuse load and
  unload requests with 409 busy, such that nothing is started or stopped by
  them.
- **AC-47:** THE Speed page SHALL list every model with its three speeds and
  test time (a dash when untested), a checkbox per model capped at the
  selection limit, one "Test selected" control, each model's run status, a
  banner while a run is in progress saying loading and unloading are paused,
  the fastest model for each measure, and a warning not to run tests during a
  pipeline milestone because both use the GPU; WHEN a run request fails THE
  page SHALL show an error beginning "Speed test failed".
- **AC-48:** THE dashboard header SHALL link to the Speed page and the Speed
  page header SHALL link back to the dashboard, such that the existing
  dashboard routes and controls are unchanged.

## v46 scope (Speed ratify; runner reconciler; memory figure; CEO unit rulings)

This freeze builds no source: every Speed-page file is already built and is
re-accepted here as a ratify milestone of no-edit files. The delta is the
load-timeout reconciler in the Speed runner, the RAM figure the dashboard
reports, two CEO unit rulings of 2026-10-11 committed out of band with this
freeze — synthesized RAM estimates and the load admission budget now read in
plain GiB everywhere — and the frozen tests that pin all of it.

## v46 acceptance criteria

- **AC-49:** IF a model load started by a Speed run exceeds the runner's
  wait window but later reaches ready, THEN THE SYSTEM SHALL unload that
  model and mark the model failed with a timeout reason, such that a
  timed-out load never leaves a model loaded.
- **AC-50:** THE RAM figure the dashboard and the status report show SHALL
  be the macOS working set — active plus wired plus compressor, the figure
  Activity Monitor labels as memory used — and WHEN the memory statistic
  prints no page size THE SYSTEM SHALL show 0.0 rather than assume one,
  such that the meter matches Activity Monitor and never derives a total
  from a guessed page size.
- **AC-51:** THE synthesized catalog entry SHALL estimate RAM as the model
  file's plain size in GiB (size in bytes over 1024 cubed, rounded to 0.1),
  and SHALL be exclusive exactly when that estimate exceeds 40 GiB, such
  that the estimate carries the same unit as the catalog and the admission
  budget.
- **AC-52:** THE load admission budget SHALL be a flat 107 GiB minus the
  estimates counted against it, such that a load is admitted only when its
  estimate fits the remaining ceiling and the budget reads in the same unit
  as the catalog estimates.

## v49 scope (MTPLX packs in Discovered models and Add)

Scope brief: the outcome is that a model downloaded with `mtplx pull` shows up
under Discovered models and its Add button makes a working MTPLX catalog entry,
the way LM Studio models already do. Today an MTPLX pack is invisible to
discovery (it scans only LM Studio) and Add knows only mlx-serve and
llama-server, so the CEO hand-wrote the Inkling 2 Mini entry on 2026-12-04;
that hand entry (`config/catalog.local.json`, port 8207) is the reference the
synthesized entry must match, and it loaded and answered through :9000.

Essential scope, five files:
- `src/vortex/mtplx_packs.py` (NEW) owns reading the MTPLX cache: which folders
  are complete packs and what each row says. No catalog policy.
- `src/vortex/mtplx_entry.py` (NEW) owns the shape of an MTPLX catalog entry and
  the folder-name -> repo-id rule. No scanning, no port choice.
- `src/vortex/discovery.py` turns injected pack rows into DiscoveredModels and
  decides whether each is already in the catalog.
- `src/vortex/catalog_synth.py` routes an MTPLX pack to the entry builder and
  refuses a pack the catalog already launches by repo id.
- `src/vortex/app.py` makes the dashboard's discovery include the pack scan.

CEO policy change (2026-12-04): `RUNTIME_BINARIES` gains
`"mtplx": "/opt/homebrew/bin/mtplx"` (the Homebrew MTPLX, 2.13.3 on the
deployment host; the MTPLX.app copy at ~/.mtplx/bin is 2.11.3 and cannot run
Inkling 2).

Deferred: the engine-wrapper version the Status screen reports for mtplx (it
still resolves the MTPLX.app copy first), repointing the shipped Qwen MTPLX
config entry at the Homebrew binary (a config edit, outside the pipeline),
extra MTPLX model folders (`mtplx folders`), any dashboard markup change, and
MTPLX tuning flags. Expected time band: 20–45 minutes of pipeline time.

## Explicitly out of scope for v49

Downloading packs from Vortex, deleting pack folders, choosing between several
installed mtplx binaries, and checking a pack's checksums.

## v49 acceptance criteria

- **AC-53:** WHEN Vortex scans the MTPLX models folder (`~/.mtplx/models`),
  THE SYSTEM SHALL list each sub-folder named `<Owner>--<Name>` that holds
  `config.json`, at least one `.safetensors` file and `mtplx_runtime.json` as
  one row whose key is the folder name lowercased, display name `<Name>`,
  publisher `<Owner>`, repo id `<Owner>/<Name>`, architecture the config's
  `model_type`, and size the total bytes of every file in the folder including
  sub-folders, with rows sorted by folder name.
- **AC-54:** IF a folder holds any file ending `.incomplete`, or lacks
  `config.json`, `mtplx_runtime.json` or a `.safetensors` file, or its name
  has no `--`, THEN THE SYSTEM SHALL NOT list it, such that a download still
  in progress never becomes an Add candidate.
- **AC-55:** THE dashboard's model discovery SHALL report the MTPLX packs
  after the LM Studio models, each with format `mtplx` and source `mtplx`,
  such that both kinds appear under Discovered models. manual-only: the
  dashboard renders discovered rows and their Add control generically (frozen
  v39 UI tests); the CEO checks the Inkling row live.
- **AC-56:** THE SYSTEM SHALL report an MTPLX pack as already in the catalog
  WHEN an entry's upstream alias or public id equals the pack's key, an
  entry's source path is the pack folder, or an entry's launch command
  contains the pack folder or the pack's repo id, such that the shipped Qwen
  MTPLX entry (launched by repo id) is not offered for Add again.
- **AC-57:** WHEN the operator adds an MTPLX pack, THE SYSTEM SHALL create a
  local catalog entry with runtime and engine `mtplx` that launches
  `/opt/homebrew/bin/mtplx quickstart --model <repo id> --host 127.0.0.1
  --port <port> --model-id <public id>` on the lowest free port in 8200–8299,
  with upstream alias equal to the public id, source path the pack folder,
  extras `["MTP"]`, the pack's display name, and the RAM estimate and
  exclusivity of AC-51, such that the entry loads and answers through
  Vortex's remap exactly as the 2026-12-04 hand entry did.
- **AC-58:** IF the MTPLX models folder is missing or unreadable, THEN
  discovery SHALL report no MTPLX packs and still report the LM Studio
  models; IF a pack's `config.json` cannot be read, THEN the pack SHALL be
  listed without an architecture, such that adding it is refused with the
  existing "no architecture reported" reason, which the dashboard shows as
  "Add failed: …".
- **AC-59:** IF a catalog entry already launches an MTPLX pack's repo id or
  serves its folder, THEN adding that pack SHALL be refused with the existing
  "already in the catalog as <id>" reason, such that one pack never gets two
  entries.

## Client model identity (v51)

A client discovers the actual model through Vortex and can keep that choice
even as ports change. A saved choice must never silently follow a replacement.

- **AC-60:** WHEN a client requests a description of a catalog entry, Vortex SHALL give it a stable identity independent of its port, endpoint URLs and cosmetic labels.
- **AC-61:** WHEN a model's public id, source, engine, quantization, runtime, upstream model or non-network launch arguments change, Vortex SHALL distinguish the resulting identity even if the port is reused.
- **AC-62:** WHEN a client lists ready models, Vortex SHALL include each model's identity and human-readable model, quantization, engine and runtime alongside the existing discovery fields.
- **AC-63:** IF a chat request supplies an identity other than the currently selected entry's identity, Vortex SHALL return a 409 model_changed error before sending any message to an engine, including streaming requests.
- **AC-64:** WHEN a requested ready model matches the supplied identity, Vortex SHALL serve that model through the existing route and upstream alias.
- **AC-65:** WHEN a selected model is unavailable, Vortex SHALL retain the existing 404 response even if another model is available.

Existing clients can omit the identity header. This protects a client's
catalog selection, not an unreported in-place replacement of model bytes.
The client picker, history and build-seat integration belong to later milestones.

## Catalog resilience (v54)

A mistake in the operator's local catalog file must not take Vortex down.
On 2026-12-04 a hand-added row in `config/catalog.local.json` reused port
8001, and Vortex refused to start (`merged catalog invalid: duplicate port
8001`) until the row was fixed by hand. Every client routed through Vortex
lost its models for that time.

The CEO set the outcome on 2026-12-13: serve every healthy entry, show the
rejected row and its reason on the dashboard, and never lose the row from
disk. The TPM fixed the collision rule: the committed `config/catalog.json`
always wins, and among local rows the earlier row in the file wins.

Out of scope: an invalid committed `config/catalog.json` (it still stops
startup, as today), editing or removing a rejected row from the dashboard
(the operator fixes the file by hand and restarts), and Restart behaviour
(T16).

This replaces the local-file half of AC-35 ("rejecting duplicate ids or
ports exactly as config entries are"). Local entries still merge at startup
with origin "local".

- **AC-66:** WHEN the daemon starts and a row of `config/catalog.local.json`
  repeats the public id or the port of an entry already in the catalog, THE
  SYSTEM SHALL keep the earlier entry (config entries come before every local
  row, local rows in file order) and set the later row aside with a reason
  naming the duplicate public id or port, such that startup succeeds and
  every other entry is loadable.
- **AC-67:** WHEN the daemon starts and a row of `config/catalog.local.json`
  is not a valid catalog entry, THE SYSTEM SHALL set that row aside with a
  reason beginning "invalid entry", such that startup succeeds and every
  other entry is loadable.
- **AC-68:** IF `config/catalog.local.json` cannot be read as an object with
  an "entries" list, THEN THE SYSTEM SHALL move it to
  `catalog.local.json.unreadable` beside it, start with the config entries
  only, and record one rejection with no public id whose reason contains
  "unreadable", such that startup succeeds and the original text is kept on
  disk.
- **AC-69:** WHEN the local catalog is saved after an add or a remove, THE
  SYSTEM SHALL write every set-aside row back to the file unchanged after the
  local entries, such that a set-aside row is never lost and is set aside
  again on the next start.
- **AC-70:** THE `/api/catalog` response SHALL carry a "rejected" list with
  one `{"public_id", "reason"}` object per set-aside row (an empty list when
  none), such that a client can see what was not loaded and why.
- **AC-71:** WHILE the catalog has set-aside rows, THE dashboard SHALL show
  a section titled "Not loaded from catalog.local.json" listing each row's
  public id (or "whole file") and reason, and SHALL hide that section when
  there are none, such that a rejected row is never silent.

## Verified GGUF file on Add (v57)

On 2026-12-04, adding Qwen4-35B-A3B from LM Studio created an entry that
pointed at `~/.lmstudio/models/Qwen4-35B-A3B-GGUF/…`, but the files are under
`~/.lmstudio/models/unsloth/Qwen4-35B-A3B-GGUF/…`. LM Studio's own listing
leaves out the `unsloth` folder (captured 2026-12-13 as
`tests/fixtures/lms-ls-qwen4-ud.json`). The entry could never load, and nothing
said why until a load was tried.

Out of scope: MLX folders (unchanged), checking the other shards of a split
GGUF, the llama.cpp launch flags (T15), and changing what discovery lists.

This refines AC-28: the `-m` path is the verified file of AC-72.

- **AC-72:** WHEN a discovered GGUF model is synthesized, THE SYSTEM SHALL use
  its reported path if that is an existing file, and otherwise the single
  existing file at the same path one folder deeper under the LM Studio models
  root, such that the entry's `-m` argument and source path name a file that
  exists and the "already in the catalog" check compares that file.
- **AC-73:** IF no such file exists, or more than one folder holds it, THEN
  synthesis SHALL raise SynthesisError with a reason containing "not found"
  or "ambiguous", such that Add answers 422 with that reason, Add all new
  lists the model as skipped with that reason, and no entry is saved.

## Working llama.cpp launch on Add (v59)

Adding a GGUF model today produces `llama-server -m <file> --host --port`
with Homebrew's llama-server. Homebrew llama.cpp 1.1.0 cannot load Qwen4
(`unknown pre-tokenizer type: 'qwen4'`, 2026-12-04); a source build
(`~/src/llama.cpp`, 1.1.1-dev `8b42ea7`) can. The operator's hand-written
launcher (`start-qwen4.sh`) also passes the vision projector, MTP drafting,
a context size, GPU offload, `--jinja` and an alias. The CEO chose the full
scope on 2026-12-13. Flags are checked against `captures/llama-server-help.txt`.

Each feature flag is added on its own condition, so a basic load stays
possible when a feature does not apply.

Out of scope: per-model overrides from the dashboard, sampling flags
(temperature, top-p), memory-placement flags (`--load-mode`, `-ot`), choosing
among several projector files, MTP for architectures other than `qwen4exp`,
and changing entries that already exist.

- **AC-74:** THE SYSTEM SHALL launch added GGUF models with the llama-server
  named by `"llama-server"` in the gitignored `config/runtimes.local.json`
  when that value is an absolute path, and with
  `/opt/homebrew/bin/llama-server` otherwise (no file, unreadable file, or an
  invalid value), such that the operator can point Add at a newer build and
  a bad file never stops Add.
- **AC-75:** WHEN a GGUF model is added, its launch command SHALL run that
  binary with `-m <file> --host 127.0.0.1 --port <port> --alias <upstream
  alias> --jinja -ngl 99`, such that a plain model loads fully on the GPU
  with its own chat template.
- **AC-76:** WHEN exactly one `mmproj*.gguf` file sits in the model file's
  folder or the folder above it, THE launch command SHALL add `--mmproj
  <that file>`; with none or several it SHALL add nothing, such that vision
  is on only when the projector is unambiguous.
- **AC-77:** WHEN the model's architecture is `qwen4exp`, THE launch command
  SHALL add `--spec-type draft-mtp --spec-draft-n-max 2`; for any other
  architecture it SHALL add neither, such that MTP drafting is used only
  where it is known to work.
- **AC-78:** WHEN the model reports a maximum context, THE launch command
  SHALL add `-c` with the smaller of that value and 131072; with no reported
  value it SHALL add nothing, such that a huge context never exhausts memory.

## One copy of each launch flag (v61)

The v59/v60 build appended a second `--host 127.0.0.1 --port <port>` after
the launch command (seen on the host, 2026-12-13). llama-server takes the
last value, so loads worked, but the entry no longer matched AC-75.

- **AC-79:** THE launch command of an added GGUF model SHALL be exactly the
  command AC-75..AC-78 describe, with each flag once, such that the saved
  entry reads the same as the launcher it reproduces.

## Context limit for every model (v62)

Vortex knows a model's context limit only when `ctx_size` was typed into the
catalog (3 of 29 entries on 2026-12-22). testchat reads `ctx_size` from
`GET /api/catalog` to show "Context 12K/131K (9%)", so for every other model
it can show no limit. The operator wants the limit known for every model, now
and later, with nothing typed in.

Outcome: the model list and `/api/catalog` give each model's limit and say
where it came from. The limit in force is what the running server reports;
everything else is a fallback and is named as one. The rules go by engine and
answer shape, never by model name.

Why each file: reading a server (`context_probe.py`), reading a GGUF header
(`gguf_context.py`) and working out an estimate (`context_estimate.py`) are
three separate kinds of knowledge; `context_limits.py` owns what is remembered
and which source wins; `manager.py` announces readiness; `app.py` wires them;
`ui.py` shows the result. Expected time band: 1-1.5 hours if the first spec
holds, 3 or more with a second round.

Out of scope: writing limits into catalog files, changing how any model is
launched, reading launch scripts for hidden flags, dividing a llama.cpp size
between `--parallel` slots in an estimate (the running server reports the real
one), vMLX's unpublished memory-based prompt cap, and any testchat change.

Flagged assumptions: only oMLX and Splash were captured live; the other
engines' answers come from their installed code
(`captures/engine-limit-sources.txt`). testchat shows an estimate unmarked,
because it reads `ctx_size` only.

- **AC-80:** WHEN a model Vortex launched or adopted becomes ready, and WHEN
  Vortex starts while a model it owns is already running, THE SYSTEM SHALL
  read that model's limit from its own server once, in the background, and
  report it in `/api/catalog` as `ctx_size` with `ctx_source` `"reported"`,
  such that the limit in force wins over any written value.
- **AC-81:** WHEN a server lists several models, THE SYSTEM SHALL use only the
  row whose id equals the entry's upstream alias (or public id without one),
  and SHALL NOT treat a trained size (`n_ctx_train`) as a reported limit, such
  that one model never shows another's limit or a size that is not running.
- **AC-82:** IF the server reports no usable limit or the model is not
  running, THEN the catalog's own `ctx_size` SHALL be reported with
  `ctx_source` `"catalog"`.
- **AC-83:** IF there is neither, THEN THE SYSTEM SHALL use the size in the
  launch command, else the size in the model's own files, with `ctx_source`
  `"estimated"`.
- **AC-84:** IF nothing is known, THEN `ctx_size` SHALL be null and
  `ctx_source` `"unknown"`; no default number is ever used. `ctx_size` is
  always a positive whole number or null.
- **AC-85:** IF the model's server is slow, down, or answers nonsense, THEN
  loading, readiness, chat, `/api/catalog` and `/v1/models` SHALL work as
  before and the fallback value SHALL be shown with its own source, such that
  the operator sees the limit is not confirmed.
- **AC-86:** WHEN a model stops, or its process is replaced, THE SYSTEM SHALL
  no longer show the old process's limit, such that a relaunch with another
  size shows the new one.
- **AC-87:** WHILE a model stays ready, reads of `/api/catalog` and
  `/v1/models` SHALL send nothing to its server and SHALL NOT change any
  catalog entry or catalog file.
- **AC-88:** THE model list SHALL have a sortable Context column after Size
  showing the limit shortened ("131K", "1M"), estimates followed by "est.",
  and "unknown" when there is none. manual-only for the rendered text: the
  conductor and the CEO check it live in a browser; the frozen test pins the
  page's structure.

### Context limit follow-up (v67)

The check against the real catalog found three gaps: a model launched by its
download name ("Owner/Name") showed "unknown" with its files on disk; an outer
config value could win over the text model's own; 1048576 read "1.0M".
Expected time band: 10-20 minutes.

- **AC-89:** IF a stopped model has no limit in its launch command and is
  launched by a download name, THEN THE SYSTEM SHALL look for its files in the
  MTPLX model folder and in the current version in the Hugging Face cache,
  such that a downloaded model shows an estimate and one not on disk stays
  "unknown".
- **AC-90:** WHEN a model's config has a text section, THE SYSTEM SHALL use any
  size stated there before a size stated outside it, such that a vision
  model's estimate is its text limit.
- **AC-91:** THE Context column SHALL show whole millions without a decimal
  ("1M"), and other millions with one ("1.5M"). manual-only for the rendered
  text; the frozen test pins the page's structure.

## A dropped model does not read "loaded" (v68)

oMLX frees a model's memory on its own when other programs need it, and loads
it again on the next message if there is room. Vortex checks readiness only at
load time, so it went on showing NemoChonk as "loaded" while chats were refused
with 507 (seen 2026-12-21 and 2026-12-22, whenever Qwen4 was loaded as well).
The operator wants the list to tell the truth.

Why each file: `residency.py` asks the server and remembers the answer;
`app.py` runs the watch while the daemon runs and reports it; `ui.py` shows it.
Expected time band: 10-20 minutes.

Out of scope: preventing the drop, reloading a dropped model, changing how much
memory Vortex allows, and engines that do not report this.

- **AC-92:** WHILE the daemon runs, THE SYSTEM SHALL ask the oMLX server of
  each ready model about every 5 seconds, in the background, whether the model
  is in memory, and report the answer in `/api/catalog` as `in_memory` (true or
  false), such that reads of the catalog still send nothing to a model server.
- **AC-93:** WHILE a model is dropped, THE SYSTEM SHALL keep its `state`, its
  row in `/v1/models` and the forwarding of its chats as they are, such that
  the next message can bring it back.
- **AC-94:** IF the engine does not report this, the server is slow, down or
  answers nonsense, the model is loading again, or its process changed, THEN
  `in_memory` SHALL be null and the model SHALL be shown as before.
- **AC-95:** WHILE `in_memory` is false, THE model list SHALL show "dropped"
  with a short explanation instead of "loaded". manual-only for the rendered
  text; the frozen test pins the page's structure.

## A shorter model list that says when (v70)

The operator approved a mock-up of the list on 2026-12-25. The Status column
repeated what the dot and the button already say; what was missing is when a
model was added and when it was last used.

Why each file: `model_history.py` remembers the two dates; `app.py` records and
reports them; `ui_model_style.py` and `ui_model_cells.py` hold the look and the
cells of the list; `ui.py` puts them in the page.
Expected time band: 15-30 minutes.

Out of scope: changing how models are loaded, narrower layouts for phones, and
dates for speed tests.

- **AC-96:** THE model list SHALL have the columns Model, Publisher, Quant,
  Runtime, Extras, Size, Context, Endpoint, Last used, Added and Actions, and no
  Status column.
- **AC-97:** THE dot beside a model's name SHALL tell its state (loaded, loading,
  unloading, dropped or idle) by colour, by tooltip and to screen readers, blink
  while the model unloads, and carry the tag "dropped" when its memory was freed.
- **AC-98:** THE list SHALL show loaded and unloading models above the others,
  whatever column it is sorted by, and sort Last used and Added newest first on
  the first click, with empty values last.
- **AC-99:** WHEN Vortex first sees a model, THE SYSTEM SHALL record that day as
  the day it was added, keep it over restarts, and show it as "16 Aug ’26", or
  "~19 Dec ’26" when the recorded date is approximate.
- **AC-100:** WHEN a model finishes loading or answers a message with status 200,
  THE SYSTEM SHALL record the time, write it at most once a minute per model, keep
  it over restarts, and show it as "just now", "4m ago", "3h ago" or "6d ago", and
  as a date after 30 days. A history that cannot be read or written never stops a
  model and is never overwritten when unreadable.
- **AC-101:** WHILE a model is loaded, THE Endpoint cell SHALL show its port with a
  copy sign; a click copies the full chat address and shows a tick for a moment.
- **AC-102:** THE Context column SHALL mark an estimated limit with "~" before it
  ("~262K") and keep the explanation in its tooltip.

## Let Vortex choose the model (v72)

Local apps should be able to send `model: "auto"` to `POST /v1/chat/completions`
so they depend on Vortex rather than a hardcoded model name.

Why each file: `app.py` handles `POST /v1/chat/completions` and selects among
`manager.client_ready()`.

Out of scope: choosing by capability (images, long text, speed) and loading or
unloading models on demand.

- **AC-103:** WHEN `POST /v1/chat/completions` receives `model: "auto"`, THE
  SYSTEM SHALL pick at random from loaded, verified models (`manager.client_ready()`)
  without loading or unloading any model.
- **AC-104:** WHEN `model: "auto"` and no loaded, verified model is available,
  THE SYSTEM SHALL return HTTP 503 with `detail: "no_model_loaded"`.
- **AC-105:** IF a picked model fails before answering starts (transport error
  or non-200 upstream status), THEN THE SYSTEM SHALL try another loaded,
  verified model, and return HTTP 502 if all loaded models fail.
- **AC-106:** WHEN a `model: "auto"` request succeeds (streaming or non-streaming),
  THE SYSTEM SHALL include `X-Vortex-Model: <public_id>` in the response
  headers, set `"model": <public_id>` in non-streaming JSON responses, and
  record usage for that model.
- **AC-107:** Exact model IDs and `X-Vortex-Model-Identity` checks SHALL
  continue to behave identically to v71.
- **AC-108:** (Supersedes AC-105) IF a picked model fails before answering starts
  with a connection/transport error (other than a read timeout) or a non-200
  upstream HTTP status, THEN THE SYSTEM SHALL try another loaded, verified
  model. If a read timeout (`httpx.ReadTimeout`) occurs, THE SYSTEM SHALL NOT try
  another model and SHALL return HTTP 504. If every loaded model fails and any
  returned a non-200 HTTP status, THE SYSTEM SHALL return the last such HTTP
  status and body; otherwise, if all failed with transport errors, THE SYSTEM
  SHALL return HTTP 502.
- **AC-109:** (Refines AC-103 and AC-108) WHEN `model: "auto"`, THE SYSTEM SHALL
  exclude models with an active load or unload operation (`ops.active_for`),
  close every upstream HTTP client and response on all outcomes (200, non-200,
  refusals, cut-off replies, and timeouts), and when reading a streaming non-200
  error body fails with a transport error (such as a cut-off reply) close both
  connections and try the next candidate, or return HTTP 504 immediately without
  retrying if that read times out (`httpx.ReadTimeout`).
- **AC-110:** (Refines AC-103) WHEN `model: "auto"`, THE SYSTEM SHALL skip
  models whose `in_memory` residency (`residency.view`) is `False`, keep models
  whose `in_memory` is `True` or `None`, and return HTTP 503 with
  `detail: "no_model_loaded"` if no eligible models remain. Exact-model requests
  SHALL remain unchanged (AC-93).

## Clean answers and clear failures (v76)

Vortex is the one AI provider for local apps: an app sends a request with
`model: "auto"` and gets a usable answer or a plain reason. A model can spend
its whole length limit on thinking and return an empty message with status 200
(seen live 2026-12-27); that is not an answer. An app that needs one special
model names it, and is told when it is not available.

Why each file: `answers.py` holds the two small rules, away from the routing;
`app.py` applies them in `POST /v1/chat/completions`.

Out of scope: checking or changing the content of an answer, streamed answers
(passed on as the model writes them), and the replies of a model asked by name.

- **AC-111:** WHEN `model: "auto"` is answered without streaming, THE SYSTEM
  SHALL remove a thinking block (`<think>...</think>` at the start, or text
  that ends with `</think>` alone on its line) from each message's content. An
  answer whose thinking already has its own field, and an answer that only
  mentions the tags, SHALL stay unchanged.
- **AC-112:** IF a non-streaming `model: "auto"` reply has status 200 but no
  content, tool call, function call or refusal, or is not a JSON object, THEN
  THE SYSTEM SHALL treat it as no answer: not record usage and try another
  loaded model. IF the length limit caused it, THE SYSTEM SHALL not try another
  model and SHALL name `max_tokens` in the failure. An upstream HTTP error
  (AC-108) is reported before a missing answer.
- **AC-113:** A failure that Vortex itself reports for `model: "auto"` SHALL
  keep its status and `detail` and add `error` with `message`, `type`
  "vortex_error" and `code`: `no_model_loaded` (503), `model_too_slow` (504),
  `no_answer` (502) or `model_failed` (502).
- **AC-114:** (Refines AC-107) WHEN a named model is not loaded, THE SYSTEM
  SHALL return 404 with code `model_not_available` and never use another model.
  A changed model (409, `model_changed`) and a model that cannot be reached or
  breaks off its reply (502, `model_failed`) SHALL have the same shape, with
  every connection closed. A named model's own reply is passed on unchanged.
- **AC-115:** (Refines AC-113) A request body that is not a JSON object SHALL
  keep its 400 reply with only `error`, of type "invalid_request_error". A
  streamed automatic answer SHALL still record usage for its model (AC-106).

## Engine updates (v80)

The user keeps the engines current by hand, for bug fixes and speed: scan, tick,
update. No AI takes part. One milestone, checked by the user on the dashboard.

Out of scope: automatic or scheduled updates, undoing an update (the old version
is kept, the user goes back by hand), testing models after an update, and vMLX,
mlx-dspark, LM Studio, Ollama and the llama.cpp built from source.

- **AC-116:** WHEN the user presses Scan, THE SYSTEM SHALL refresh Homebrew and list each installed engine of oMLX, Splash, mlx-serve, MTPLX and llama.cpp with its current and its latest version, comparing versions as numbers. IF the scan fails, THE SYSTEM SHALL show the reason and keep the last list.
- **AC-117:** THE SYSTEM SHALL offer a tick box for each engine with a newer version and one box that ticks or unticks them all. WHEN Update is pressed, THE SYSTEM SHALL update only the ticked engines. Nothing is ticked beforehand, and ticks SHALL survive the page's own refresh.
- **AC-118:** WHILE an engine is in use by a model that is loaded, loading or unloading, or by another program, THE SYSTEM SHALL not update it, SHALL say who uses it, SHALL go on with the other ticked engines, and SHALL update it once it is free. The user SHALL be able to stop waiting; an update being installed is finished.
- **AC-119:** WHILE an engine is being replaced, THE SYSTEM SHALL refuse with 409 to load a model on it and to restart or stop Vortex. Models on other engines SHALL load as before.
- **AC-120:** THE SYSTEM SHALL report an engine as updated only after reading its new version back. IF an update fails, THE SYSTEM SHALL show the reason on that engine's row and go on with the next.
- **AC-121:** THE SYSTEM SHALL install oMLX only from a download whose SHA-256 is the one Homebrew publishes, SHALL keep the replaced app, and SHALL leave the old app in place when any step fails. Homebrew SHALL keep the old versions of the other engines.
- **AC-122:** WHILE a scan or an update runs, THE SYSTEM SHALL refuse a second one with 409, and the page SHALL disable Scan, Update and the tick boxes, also after a reload.

## Engine updates: where the tick boxes are (v86)

- **AC-123:** THE SYSTEM SHALL show the tick boxes, with the one that ticks them all, in a column after Latest. UNTIL a scan has listed the engines, THE SYSTEM SHALL not show that column.

## Engine updates: what a scan ticks (v87)

- **AC-124:** THE SYSTEM SHALL offer a tick box for each engine with a newer version and one box that ticks or unticks them all, and SHALL update only the ticked engines when Update is pressed. Ticks SHALL survive the page's own polling. WHEN a scan ends, THE SYSTEM SHALL tick every engine with a newer version; the user unticks what is not wanted. THE SYSTEM SHALL show the tick boxes and Update selected only after a scan seen by the open page and only WHILE an engine has a newer version. WHEN the page is loaded again, both SHALL stay hidden until the next scan, and the list of versions SHALL stay.

## Engine updates in the Engine wrappers table (v88)

- **AC-125:** THE SYSTEM SHALL offer engine updates in the Engine wrappers table and in no other section. UNTIL a scan has ended in the open page, THE SYSTEM SHALL show that table as it was, with a Scan for updates button. AFTER a scan, THE SYSTEM SHALL add Latest, a tick box and Status after Version, with every newer version ticked. The boxes and Update SHALL show only WHILE an engine in the table has a newer version. WHEN the page is loaded again, the added columns SHALL be hidden until the next scan, unless an update runs. THE SYSTEM SHALL update only ticked engines that have a row.
- **AC-126:** THE SYSTEM SHALL list Splash among the engine wrappers.

## Live speed on real work (v90)

Like a car's speedometer: the speed of a model while it works, and its true average over days.

- **AC-127:** THE SYSTEM SHALL measure each answer that passes through `/v1/chat/completions`, streamed or whole, named model or `auto`, and SHALL leave the question sent to the model and the answer sent to the app unchanged. IF an answer fails or breaks off, THE SYSTEM SHALL not count it.
- **AC-128:** THE SYSTEM SHALL keep for each model the average speed on real work for today, 7 days and all time, as tokens divided by time spent writing, with the number of answers, and keep answers that shared the model apart. It SHALL use the engine's own count and time when given and mark an average as estimated when an engine gave no count. A whole answer without the engine's own time is left out. The averages and the switch SHALL survive a restart. Only counts and times are stored.
- **AC-129:** WHEN the switch is set to Test Speed, THE SYSTEM SHALL stop measuring and keep the averages; WHEN it is set to Live Speed, it SHALL measure from that moment, also in the middle of an answer. An answer measured only in part SHALL not enter the averages. Measuring starts on.
- **AC-130:** WHILE the switch is on Live Speed, the Speed page SHALL show one table with, per model that is loaded, answering or measured, the speed now, today, 7 days, all time, sharing and the wait for the first word.
- **AC-131:** THE Speed page SHALL have one switch, at the top right, between Test Speed and Live Speed. WHILE it is on Test Speed the page SHALL show the speed test as before.

## One banner on every page (v92)

- **AC-132:** EVERY Vortex page SHALL have the same banner, in the same place and as wide as the page: the name, the tabs Models and Speed with the open one marked, the number of models loaded with the memory in use, Restart and Stop. It SHALL stay in view while the page scrolls.
- **AC-133:** Restart and Stop SHALL work the same on every page and ask first. IF one fails, the banner SHALL say so. WHILE Vortex does not answer, the banner SHALL say that it is not running.

## Thinking switch per model (v94)

Thinking makes answers slower and is not always wanted. The user decides per model; an app that has its own opinion keeps it.

Out of scope: thinking levels (low, high), a context setting, temperature, and the speed test, which stays as it is.

- **AC-134:** THE SYSTEM SHALL have a Thinking switch for each model, loaded or not. Until the user changes it, it SHALL be off for a model whose engine is `mlx-serve` or `mlx-dspark`, which do not think unless asked, and on for every other. WHILE it is off, THE SYSTEM SHALL ask the model not to think, by adding `enable_thinking` false to `chat_template_kwargs` and `thinking_budget` 0 (some models obey only that) to each request through `/v1/chat/completions`, streamed or whole, from the next request on and without a reload. WHILE it is on, THE SYSTEM SHALL ask the model to think, by adding only `enable_thinking` true to `chat_template_kwargs` in the same way. For `model: "auto"` each model tried SHALL follow its own switch.
- **AC-135:** IF a request says anything about thinking itself, THE SYSTEM SHALL leave it unchanged, whatever the switch says. An empty (null) field says nothing.
- **AC-136:** THE SYSTEM SHALL keep the switches over a restart, show them in `/api/catalog` as `thinking`, and change one with `POST /api/models/{public_id}/thinking`. An unknown model SHALL get 404 and a value other than true or false 422. IF the file with the switches cannot be read, THE SYSTEM SHALL treat every model as never changed and leave the file as it is.
- **AC-137:** THE model list SHALL show the switch in its own column before Actions, with the word On or Off. WHEN it is pressed, it SHALL show the new state at once and wait for the answer. IF the change fails, it SHALL go back and the page SHALL say so.

## The speed test uses everyday tasks (v95)

- **AC-138:** WHEN a speed test runs against a serving model, THE SYSTEM SHALL send one request limited to 1 token, then four everyday tasks (a short story, a small Python program, business advice, an email) one after another, each limited to 256 tokens, then the same four tasks at the same time, all with temperature 0 and no streaming, and SHALL report `single_tps` (the completion tokens of the four tasks done one after another over their total wall time), `multi_tps` (the total completion tokens of the four done at the same time over the wall time from the first start to the last finish) and `first_token_s` (the 1-token request's wall time, rounded to milliseconds).
- **AC-139:** THE stored result of a test SHALL carry `tasks` "everyday". A result stored before, which has no `tasks`, SHALL stay readable.
- **AC-140:** WHILE a model's result was measured before the everyday tasks, THE Speed page SHALL mark it "old test", dim its speeds, leave it out of the best picks, and list it after the new results when sorting by a speed.

## Fail fast on permanent load errors and allow forced restart (v101)

When an inference runtime (such as oMLX) permanently fails to load a model and
caches the error — returning HTTP 409 with a reason like
`Unsupported nvfp4 PLE layout` on every chat probe — Vortex previously treated
every non-200 probe as "still loading" and kept retrying every ~0.25s for the
full 10-minute `READY_TIMEOUT_SECONDS`. During that window the single operation
slot stayed occupied, the UI showed loading without the error, and Restart
Vortex refused with 409 busy.

Scope brief: fail fast on permanent runtime load errors, surface the runtime's
reason to the operator, clean up the failed process and sidecar, free the
operation slot so another model can be loaded immediately, preserve normal slow
model loading, and allow an explicit confirmed force restart when a load or
unload genuinely gets stuck (including terminating verified Vortex-owned
pre-bind processes and keeping the aborted operation terminal state immutable).
Five files change: `src/vortex/operations.py`, `src/vortex/lifecycle.py`,
`src/vortex/manager.py`, `src/vortex/app.py`, and
`src/vortex/banner_script.py`. Expected time band: 5–15 minutes of pipeline
time.

Out of scope: model format compatibility itself (such as nvfp4 PLE layout
support in oMLX), in-flight chat request tracking or preserving loaded models
across restarts (T16), and overriding active engine binary updates.

- **AC-141:** WHEN `_anneal_probe` receives a non-retryable HTTP error status
  (400, 404, 422, 500, 501, or 409 whose body does not indicate a transient
  loading state), THE SYSTEM SHALL extract the runtime's error message and
  raise `LoadFailureError` on the first probe without retrying.
- **AC-142:** WHILE a runtime returns a transient loading status (HTTP 503,
  429, 502, 504, a transport/timeout error, or HTTP 409 whose body indicates
  the model is still loading without error wording), THE SYSTEM SHALL keep
  polling until the model becomes ready or `ready_timeout` expires, such that
  normal slow model loading continues to work.
- **AC-143:** WHEN `_harmonic_ready` raises `LoadFailureError` during
  `Lifecycle.spawn`, THE SYSTEM SHALL stop polling immediately, terminate the
  spawned process, remove its sidecar record, and re-raise `LoadFailureError`,
  such that no process remains listening on the entry port and the sidecar
  store returns `None` for that entry.
- **AC-144:** WHEN a background load raises `LoadFailureError`, THE SYSTEM
  SHALL mark the operation terminal `state: "error"`, `phase: "failed"` with
  the failure reason in `message`, and release the active operation slot,
  such that `ops.active()` is `None` and another model can be loaded immediately.
- **AC-145:** WHEN `POST /api/restart` is called with `force=true` while a
  load or unload operation is in flight, THE SYSTEM SHALL abort the stuck
  operation (marking it terminal `error` and refusing any later worker updates
  to overwrite that terminal state), terminate the stuck Vortex-owned entry
  (including pre-bind processes verified by sidecar pid and start_time while
  never killing unrelated or reused PIDs) and any ready models, return 200
  with `{"restarting": true, "unloaded": [...], "forced": true}`, and invoke
  the restart hook once, such that the stuck process is terminated, the stuck
  operation remains `state: "error"` with `"aborted by forced restart"` even
  after the background worker exits, and the restart hook has been called once;
  default `POST /api/restart` (without `force=true`) SHALL keep returning 409
  busy (AC-20), and an active engine binary update SHALL still refuse 409 even
  when `force=true`.
- **AC-146:** WHEN clicking Restart in the banner receives HTTP 409 with a
  `detail.operation`, THE banner SHALL prompt for explicit force-restart
  confirmation, send `POST /api/restart?force=true` and reload on confirm, or
  show the busy error and re-enable the button on cancel, such that a cancelled
  force confirmation sends no forced restart request and leaves the Restart
  button enabled; WHEN HTTP 409 carries no `detail.operation` (such as an
  engine update), THE banner SHALL show the server's reason without offering
  force restart.
