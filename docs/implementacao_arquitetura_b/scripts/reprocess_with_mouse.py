#!/usr/bin/env python3
"""Re-fuse existing webcam/audio/screen features with mouse tracking.

Reuses JSONL from a previous run (fast) and writes a new report tree including
mouse_features.jsonl and updated fused_timeline.jsonl / report.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arquitetura_b.config import PipelineConfig
from arquitetura_b.fusion import fuse_features
from arquitetura_b.mouse import extract_mouse_features

TEST_ID = "TMpTRuAThCwcvb60fXyl"
OLD_REPORTS = ROOT / "reports" / f"old-{TEST_ID}"
NEW_REPORTS = ROOT / "reports" / TEST_ID
ASSETS = ROOT / "assets" / TEST_ID


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _find_media(task_dir: Path, kind: str) -> Path | None:
    folder = task_dir / kind
    if not folder.exists():
        return None
    files = sorted(folder.iterdir())
    return files[0] if files else None


def process_task(person: str, task: str) -> dict:
    old = OLD_REPORTS / person / task
    asset = ASSETS / person / task
    out = NEW_REPORTS / person / task
    out.mkdir(parents=True, exist_ok=True)

    old_report = json.loads((old / "report.json").read_text(encoding="utf-8"))
    duration = float(old_report["duration_seconds"])
    window = float(old_report["config"]["fusion"]["window_seconds"])

    webcam = _read_jsonl(old / "webcam_features.jsonl")
    audio = _read_jsonl(old / "audio_features.jsonl")
    screen = _read_jsonl(old / "screen_features.jsonl")

    mouse_file = _find_media(asset, "mouse_tracking")
    mouse_features = []
    if mouse_file:
        cfg = PipelineConfig()
        mouse_features = extract_mouse_features(
            mouse_file,
            cfg.mouse,
            window_seconds=window,
            duration=duration,
        )

    fused = fuse_features(
        webcam_features=webcam,
        audio_features=audio,
        screen_features=screen,
        mouse_features=mouse_features,
        duration=duration,
        window_seconds=window,
    )

    mouse_rows = [m.to_dict() for m in mouse_features]
    fused_rows = [f.to_dict() for f in fused]

    # Preserve previous modality JSONLs; rewrite fused + mouse + report.
    for name in ("webcam_features.jsonl", "audio_features.jsonl", "screen_features.jsonl"):
        src = old / name
        if src.exists():
            (out / name).write_bytes(src.read_bytes())

    _write_jsonl(out / "mouse_features.jsonl", mouse_rows)
    _write_jsonl(out / "fused_timeline.jsonl", fused_rows)

    report = {
        **{k: old_report.get(k) for k in ("architecture", "description", "inputs", "duration_seconds", "config")},
        "description": "Pipeline híbrida auditável: webcam + áudio + screen share (vídeo) + mouse tracking.",
        "inputs": {
            **(old_report.get("inputs") or {}),
            "mouse_tracking": str(mouse_file) if mouse_file else None,
        },
        "counts": {
            "webcam_samples": len(webcam),
            "audio_segments": len(audio),
            "screen_samples": len(screen),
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
            "Proxies heurísticos e auditáveis, não diagnóstico clínico.",
            "Mouse tracking entra em engajamento, carga cognitiva (fallback) e risco de frustração/dificuldade; não altera sentimento/valência.",
            "Reprocessado a partir de features existentes + mouse (.ndjson).",
        ],
        "test_id": TEST_ID,
        "respondent_id": person,
        "task": task,
        "mouse_tracking": {
            "available": bool(mouse_file),
            "path": str(mouse_file) if mouse_file else None,
            "used_in_fusion": True,
        },
    }
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    mouse_avail_windows = sum(1 for f in fused_rows if (f.get("mouse") or {}).get("available"))
    return {
        "person": person,
        "task": task,
        "mouse_file": bool(mouse_file),
        "mouse_windows": len(mouse_rows),
        "fused_windows": len(fused_rows),
        "mouse_available_in_fused": mouse_avail_windows,
    }


def main() -> int:
    results = []
    for person_dir in sorted(OLD_REPORTS.iterdir()):
        if not person_dir.is_dir() or person_dir.name.startswith("old-"):
            continue
        for task_dir in sorted(person_dir.glob("task_*")):
            results.append(process_task(person_dir.name, task_dir.name))
            print(json.dumps(results[-1], ensure_ascii=False))
    print(json.dumps({"done": len(results), "out": str(NEW_REPORTS)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
