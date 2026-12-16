from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from arquitetura_b.config import PipelineConfig
from arquitetura_b.pipeline import run_pipeline

from services.assets.download_assets import DownloadedTaskAssets
from services.study.resolve_task_context import ResolvedTaskContext


def default_pipeline_config(output_dir: Path) -> PipelineConfig:
    cfg = PipelineConfig(output_dir=output_dir)
    cfg.fusion.window_seconds = 5.0
    cfg.webcam.sample_fps = 2.0
    cfg.screen.sample_fps = 0.5
    cfg.screen.enable_ocr = True
    cfg.screen.ocr_lang = "por+eng"
    cfg.audio.enable_asr = False
    cfg.audio.enable_prosody = True
    cfg.audio.asr_language = "pt"
    cfg.mouse.window_seconds = cfg.fusion.window_seconds
    return cfg


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _json_safe(value: Any) -> Any:
    """Make pipeline artifacts JSON-serializable for Flask jsonify."""
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    return value


def _sanitize_report(report: dict[str, Any]) -> dict[str, Any]:
    cleaned = {k: v for k, v in report.items() if k not in ("report_path", "outputs")}
    if "inputs" in cleaned and isinstance(cleaned["inputs"], dict):
        cleaned["inputs"] = {
            k: (Path(v).name if v else None) for k, v in cleaned["inputs"].items()
        }
    return _json_safe(cleaned)


def run_architecture_b_for_task(
    context: ResolvedTaskContext,
    assets: DownloadedTaskAssets,
) -> dict[str, Any]:
    if not any((assets.webcam, assets.audio, assets.screen, assets.mouse_tracking)):
        raise ValueError("No assets were downloaded successfully")

    out_dir = assets.work_dir / "output"
    cfg = default_pipeline_config(out_dir)

    report = run_pipeline(
        webcam_video=assets.webcam,
        audio_source=assets.audio,
        screen_video=assets.screen,
        mouse_tracking=assets.mouse_tracking,
        config=cfg,
    )

    payload = {
        "study_id": context.study_id,
        "answers_doc_id": context.answers_doc_id,
        "user_doc_id": context.user_doc_id,
        "task_id": context.task_id,
        "modalities_present": context.media.modalities_present,
        "duration_seconds": report.get("duration_seconds"),
        "counts": report.get("counts"),
        "report": _sanitize_report(report),
        "fused_timeline": _read_jsonl(out_dir / "fused_timeline.jsonl"),
        "features": {
            "webcam": _read_jsonl(out_dir / "webcam_features.jsonl"),
            "audio": _read_jsonl(out_dir / "audio_features.jsonl"),
            "screen": _read_jsonl(out_dir / "screen_features.jsonl"),
            "mouse": _read_jsonl(out_dir / "mouse_features.jsonl"),
        },
    }
    return _json_safe(payload)