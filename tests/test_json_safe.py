from pathlib import Path

from services.pipeline.run_architecture_b import _json_safe


def test_json_safe_converts_path_in_nested_config():
    data = {"config": {"output_dir": Path("/tmp/out"), "webcam": {"model_path": None}}}
    safe = _json_safe(data)
    assert safe["config"]["output_dir"] == "/tmp/out"