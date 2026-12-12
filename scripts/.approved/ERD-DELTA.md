# ERD-DELTA v51 — explicit client model identity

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

### T2 — src/vortex/app.py (protect client selection)

Use describe_model from .model_identity. In GET /v1/models expand each ready
model's existing public description with those five fields, retaining id,
object and owned_by. For POST /v1/chat/completions after the existing model
lookup and readiness refusal, before either streaming or ordinary forwarding,
compare any supplied X-Vortex-Model-Identity request header with the selected
entry's describe_model identity. On mismatch including an empty header, raise
HTTPException with status 409 and detail model_changed. Omitted or matching
header keeps the existing upstream alias routing. The header is gateway-only.
Self-check both streaming modes reject a mismatch before any upstream I/O,
and missing/unready models still return 404.
