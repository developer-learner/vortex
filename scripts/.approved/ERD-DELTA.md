# ERD-DELTA v52 — explicit client model identity

## Changed acceptance criteria

AC-60 and AC-61 define a port-independent catalog identity. AC-62 exposes
the selected runtime. AC-63, AC-64 and AC-65 protect a pinned request.
Existing clients using only a public id keep today's behaviour.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/model_identity.py` — NEW: pure catalog description.
- `src/vortex/app.py` — EDIT: discovery and optional identity precondition.

## Test-to-file mapping

* `tests/test_model_identity.py::test_identity_survives_port_and_label_changes` -> `src/vortex/model_identity.py`
* `tests/test_model_identity.py::test_reused_port_distinguishes_variants` -> `src/vortex/model_identity.py`
* `tests/test_client_identity.py::test_visible_model_details` -> `src/vortex/app.py`
* `tests/test_client_identity.py::test_changed_selection_never_reaches_runtime` -> `src/vortex/app.py`
* `tests/test_client_identity.py::test_matching_selection_preserves_routing` -> `src/vortex/app.py`
* `tests/test_client_identity.py::test_unavailable_selection_stays_unavailable` -> `src/vortex/app.py`

## Task DAG

Task order: T1 (model_identity.py) -> T2 (app.py)

`src/vortex/app.py` depends on `src/vortex/model_identity.py`

## Coder briefs (verbatim)

### T1 — src/vortex/model_identity.py (client-facing model descriptor)

Create a pure function describe_model(entry: CatalogEntry) returning a dict
with precisely these fields: identity, display_name (fall back to public_id),
quant (nullable), engine and runtime. CatalogEntry comes from .catalog.
Identity is a deterministic lowercase SHA-256 hex digest of compact, sorted
UTF-8 JSON with these fields: public_id, engine, runtime, quant, source_path,
upstream_alias and launch_command. For launch_command retain the ordered
argument list except the --port value pair and --port=value form. This keeps
a move to another port stable. Keep paths and command arguments private
inside the digest. Use the standard library. Self-check that changing a
weight path or quant changes the digest, and a renamed display label or
changed port preserves it.

### T2 — src/vortex/app.py (replaces)

Repair src/vortex/app.py. First remove the entire misplaced import of ModelIdentityError and describe_model just below the .manager import. Import only describe_model from .model_identity, on its own line immediately ABOVE the .mtplx_packs import and AFTER the closing parenthesis of the .memory group. Alphabetical order: manager, memory, model_identity, mtplx_packs. ModelIdentityError is unused. Verify there is exactly one model_identity import in that location.

Keep the v51 behaviour: expand each GET /v1/models row with describe_model(entry), retaining id, object and owned_by. After readiness and before any upstream call on POST /v1/chat/completions check the optional X-Vortex-Model-Identity header against the selected entry's description identity. Reject any supplied mismatch (including empty string) with HTTPException 409 detail model_changed. Preserve 404 for unavailable models and existing routing for matching and absent headers. Verify streaming and ordinary calls share that check.
