import json
from pathlib import Path
from unittest.mock import patch

from services.assets.download_assets import DownloadedTaskAssets
from services.pipeline.run_architecture_b import run_architecture_b_for_task
from services.study.resolve_task_context import ResolvedTaskContext, TaskMediaUrls


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


@patch("services.pipeline.run_architecture_b.run_pipeline")
def test_response_includes_feature_series(mock_run, tmp_path: Path):
    work = tmp_path / "assets"
    out = work / "output"
    _write_jsonl(out / "fused_timeline.jsonl", [{"window_start": 0.0, "signals": {"sentiment": "neutral"}}])
    _write_jsonl(out / "webcam_features.jsonl", [{"timestamp": 0.5, "face_detected": True}])
    _write_jsonl(out / "audio_features.jsonl", [{"start": 0.0, "end": 1.5, "rms": 0.01}])
    _write_jsonl(out / "screen_features.jsonl", [{"timestamp": 0.0, "ocr_text": "ok"}])
    _write_jsonl(out / "mouse_features.jsonl", [{"timestamp": 0.0, "click_count": 2}])
    mock_run.return_value = {
        "duration_seconds": 5.0,
        "counts": {"webcam_samples": 1, "fused_windows": 1},
        "inputs": {"webcam_video": str(work / "w.webm")},
        "outputs": {"webcam_jsonl": str(out / "webcam_features.jsonl")},
        "report_path": str(out / "report.json"),
        "architecture": "Multimodal Sentiment",
    }

    context = ResolvedTaskContext(
        study_id="s",
        answers_doc_id="a",
        user_doc_id="u",
        task_id="0",
        media=TaskMediaUrls("cam", "mic", "screen", "mouse"),
        raw_task={},
    )
    assets = DownloadedTaskAssets(
        work_dir=work,
        webcam=work / "w.webm",
        audio=work / "a.webm",
        screen=None,
        mouse_tracking=work / "m.ndjson",
    )

    payload = run_architecture_b_for_task(context, assets)

    assert payload["fused_timeline"][0]["signals"]["sentiment"] == "neutral"
    assert payload["features"]["webcam"] == [{"timestamp": 0.5, "face_detected": True}]
    assert payload["features"]["audio"][0]["rms"] == 0.01
    assert payload["features"]["screen"][0]["ocr_text"] == "ok"
    assert payload["features"]["mouse"][0]["click_count"] == 2
    assert "outputs" not in payload["report"]
    assert "report_path" not in payload["report"]
