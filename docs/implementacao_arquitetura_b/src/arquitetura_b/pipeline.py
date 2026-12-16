from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .config import PipelineConfig
from .fusion import fuse_features


def _video_duration(path: str | Path) -> float | None:
    try:
        import cv2  # type: ignore

        from .video_io import has_video_stream, open_video_capture
    except Exception:
        return None
    if not has_video_stream(path):
        return None
    cap = open_video_capture(path)
    if not cap.isOpened():
        return None
    try:
        fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
        frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
        if fps > 0 and frames > 0:
            return float(frames / fps)
    finally:
        cap.release()
    return None


def _audio_duration(path: str | Path) -> float | None:
    try:
        import soundfile as sf  # type: ignore

        info = sf.info(str(path))
        if info.samplerate > 0:
            return float(info.frames / info.samplerate)
    except Exception:
        pass
    try:
        import librosa  # type: ignore

        return float(librosa.get_duration(path=str(path)))
    except Exception:
        return None


def _infer_duration(*paths: str | Path | None) -> float:
    durations: list[float] = []
    for p in paths:
        if not p:
            continue
        p = Path(p)
        if not p.exists():
            continue
        d = _video_duration(p)
        if d is None:
            d = _audio_duration(p)
        if d is not None and d > 0:
            durations.append(d)
    return max(durations) if durations else 0.0


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run_pipeline(
    *,
    webcam_video: str | Path | None = None,
    audio_source: str | Path | None = None,
    screen_video: str | Path | None = None,
    mouse_tracking: str | Path | None = None,
    config: PipelineConfig | None = None,
) -> dict[str, Any]:
    """Executa a Multimodal Sentiment e salva artefatos auditáveis.

    Entradas podem ser arquivos separados ou o mesmo arquivo de vídeo,
    conforme disponibilidade. Mouse tracking é opcional (.ndjson).
    """
    cfg = config or PipelineConfig()
    out = cfg.ensure_output_dir()

    webcam_features = []
    audio_features = []
    screen_features = []
    mouse_features = []

    if webcam_video:
        from .webcam import extract_webcam_features

        webcam_features = extract_webcam_features(webcam_video, cfg.webcam)
    if audio_source:
        from .audio import extract_audio_features

        audio_features = extract_audio_features(audio_source, cfg.audio)
    if screen_video:
        from .screen import extract_screen_features

        screen_features = extract_screen_features(screen_video, cfg.screen)

    duration = _infer_duration(webcam_video, audio_source, screen_video)

    if mouse_tracking:
        from .mouse import extract_mouse_features

        mouse_win = cfg.mouse.window_seconds or cfg.fusion.window_seconds
        mouse_features = extract_mouse_features(
            mouse_tracking,
            cfg.mouse,
            window_seconds=mouse_win,
            duration=duration if duration > 0 else None,
        )

    fused = fuse_features(
        webcam_features=webcam_features,
        audio_features=audio_features,
        screen_features=screen_features,
        mouse_features=mouse_features,
        duration=duration,
        window_seconds=cfg.fusion.window_seconds,
    )

    webcam_rows = [f.to_dict() for f in webcam_features]
    audio_rows = [f.to_dict() for f in audio_features]
    screen_rows = [f.to_dict() for f in screen_features]
    mouse_rows = [f.to_dict() for f in mouse_features]
    fused_rows = [f.to_dict() for f in fused]

    _write_jsonl(out / "webcam_features.jsonl", webcam_rows)
    _write_jsonl(out / "audio_features.jsonl", audio_rows)
    _write_jsonl(out / "screen_features.jsonl", screen_rows)
    _write_jsonl(out / "mouse_features.jsonl", mouse_rows)
    _write_jsonl(out / "fused_timeline.jsonl", fused_rows)

    report = {
        "architecture": "Multimodal Sentiment",
        "description": "Pipeline híbrida auditável: webcam + áudio + screen share (vídeo) + mouse tracking.",
        "inputs": {
            "webcam_video": str(webcam_video) if webcam_video else None,
            "audio_source": str(audio_source) if audio_source else None,
            "screen_video": str(screen_video) if screen_video else None,
            "mouse_tracking": str(mouse_tracking) if mouse_tracking else None,
        },
        "duration_seconds": duration,
        "counts": {
            "webcam_samples": len(webcam_rows),
            "audio_segments": len(audio_rows),
            "screen_samples": len(screen_rows),
            "mouse_windows": len(mouse_rows),
            "fused_windows": len(fused_rows),
        },
        "outputs": {
            "webcam_jsonl": str(out / "webcam_features.jsonl"),
            "audio_jsonl": str(out / "audio_features.jsonl"),
            "screen_jsonl": str(out / "screen_features.jsonl"),
            "mouse_jsonl": str(out / "mouse_features.jsonl"),
            "fused_jsonl": str(out / "fused_timeline.jsonl"),
        },
        "notes": [
            "Proxies de sentimento/valência/arousal/engajamento/carga cognitiva são heurísticos e auditáveis, não diagnóstico clínico.",
            "Mouse tracking entra em engajamento, carga cognitiva (fallback) e risco de frustração/dificuldade; não altera sentimento/valência.",
            "Para reprodutibilidade, preserve os JSONL/CSV gerados e a configuração usada.",
        ],
        "config": asdict(cfg),
    }

    report_path = out / "report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    report["report_path"] = str(report_path)
    return report
