# ERD-DELTA v67 — context limit follow-up

## Changed acceptance criteria

- AC-89: files of a model launched by download name (context_estimate).
- AC-90: text section of a config first, whichever key it uses (context_estimate).
- AC-91: whole millions without a decimal (ui).

## Superseded acceptance criteria

None. AC-83 and AC-88 stand; these make them exact.

## Changed files

- `src/vortex/context_estimate.py` — EDIT: two more places to look; config order.
- `src/vortex/ui.py` — EDIT: `contextLabel`.

## Test-to-file mapping

* `tests/test_context_estimate.py::test_any_text_model_key_wins_over_the_outer_config`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_a_model_launched_by_its_download_name`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_a_download_name_that_is_not_on_disk_gives_nothing`
    -> `src/vortex/context_estimate.py`
* `tests/test_ui_context.py::test_whole_millions_carry_no_decimal`
    -> `src/vortex/ui.py`

## Task DAG

Task order: T1 (context_estimate.py) -> T2 (ui.py)

`src/vortex/ui.py` depends on `src/vortex/context_estimate.py`

## Coder briefs (verbatim)

### T1 — src/vortex/context_estimate.py (download names, config order)

Two corrections in `src/vortex/context_estimate.py`.

1. When a config.json has a "text_config" dict, try all the size keys in that
   dict first, in their present order, and only then all of them in the outer
   dict. {"max_position_embeddings": 77, "text_config": {"model_max_length":
   262144}} gives 262144.
2. In `estimated_limit`, after the paths it tries today, also look for the
   files of a model known by its download name. The names are the item after
   "--model" or "-m" when it is not an absolute path, then
   `entry.upstream_alias or entry.public_id`. For each name, `folder` is the
   name with every "/" replaced by "--"; skip a name that starts with "/".
   Try these folders under `Path.home()`, read at call time, in this order:
   - `.mtplx/models/<folder>`
   - `.cache/huggingface/hub/models--<folder>/snapshots/<version>`, where
     `<version>` is the stripped text of
     `.cache/huggingface/hub/models--<folder>/refs/main`. Without that file
     there is no current version, and the cache gives nothing for this name.

Each folder is read by the function that already reads a model path. Put the
lookup in a helper that takes one name and returns the list of folders. An
`OSError` or `ValueError` while reading `refs/main` is logged with
`logger.info` and gives nothing for that folder. Local variables are plain
assignments whose types mypy infers.

Self-verify: ["mtplx", "--model", "Owner/Pack"] finds
`~/.mtplx/models/Owner--Pack/config.json`; a name with no folder on disk gives
None; a "--draft-model" value is never used; ruff and mypy are clean.

### T2 — src/vortex/ui.py (whole millions)

In `src/vortex/ui.py`, the page function `contextLabel(n)` shows 1048576 as
"1.0M". Make its last line pass the one-decimal text through `Number(...)`
before adding "M", so that 1048576 gives "1M" and 1500000 gives "1.5M". Sizes
below one million stay as they are.

Self-verify: `contextLabel` still returns "131K" for 131072; ruff is clean.
