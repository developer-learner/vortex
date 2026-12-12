"""AC-60, AC-61: client-visible identity belongs to a model, independent of port."""

import json
import re

from vortex.catalog import CatalogEntry


def _model(port=8101, **updates):
    fields = {
        "public_id": "chosen",
        "engine": "splash",
        "runtime": "gguf",
        "launch_command": ["serve", "--model", "weights", "--port", str(port)],
        "ready_url": f"http://127.0.0.1:{port}/v1/models",
        "chat_endpoint": f"http://127.0.0.1:{port}/v1/chat/completions",
        "port": port,
        "display_name": "My model",
        "quant": "Q8",
        "upstream_alias": "local/q",
        "source_path": "/private/model.gguf",
    }
    fields.update(updates)
    return CatalogEntry.model_validate(fields)


def test_identity_survives_port_and_label_changes():
    """AC-60."""
    from vortex.model_identity import describe_model

    first = describe_model(_model())
    assert re.fullmatch("[0-9a-f]{64}", first["identity"])
    moved = describe_model(_model(8102, display_name="Renamed"))
    assert first["identity"] == moved["identity"]
    assert moved["display_name"] == "Renamed"
    assert "/private/" not in json.dumps(first)
    bare = describe_model(_model(display_name=None, quant=None))
    assert bare["display_name"] == "chosen"
    assert bare["quant"] is None
    assert (
        describe_model(_model(launch_command=["serve", "--port=8123"]))["identity"]
        == (describe_model(_model(8124, launch_command=["serve", "--port=8124"]))["identity"])
    )


def test_reused_port_distinguishes_variants():
    """AC-61."""
    from vortex.model_identity import describe_model

    original = describe_model(_model())["identity"]
    for change in (
        {"engine": "llama"},
        {"quant": "Q4"},
        {"runtime": "mlx"},
        {"public_id": "other"},
        {"upstream_alias": "local/new"},
        {"source_path": "/private/other.gguf"},
        {"launch_command": ["serve", "--model", "other", "--port", "8101"]},
    ):
        assert describe_model(_model(**change))["identity"] != original, change
