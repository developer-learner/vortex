# ERD-DELTA v53 — explicit client model identity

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

### T1 — src/vortex/model_identity.py (replaces)

Keep the describe_model catalog descriptor and existing SHA-256 logic through the end of _strip_port. Remove the entire trailing Self-checks section including its fixtures, _self_check function and invocation. Importing this production module should only declare the model interface, never run tests. Verification belongs exclusively in the frozen tests. Mentally verify that describe_model retains its five fields and all digest inputs are unchanged.

### T2 — src/vortex/app.py (replaces)

Correct the X-Vortex-Model-Identity check in src/vortex/app.py immediately after the 404 readiness check. It is a single RAW STRING, the value under the identity key in the dict returned by describe_model(entry). Compare identity_header directly to that one string, character for character. Remove both JSON conversions in that header check. Empty strings and malformed strings are ordinary mismatches. A present mismatch raises HTTPException 409 detail model_changed before either streaming or non-streaming forwarding. Missing header or matching digest continues normally. Keep the current GET /v1/models fields, alias handling, and sorted imports intact. Verify mentally that the digest copied directly from one discovery row succeeds while an empty string yields 409.
