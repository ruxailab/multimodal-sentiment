"""Golden-file test: fusing the stored features reproduces the stored fused timeline exactly."""
import json
from pathlib import Path

import pytest

from arquitetura_b.fusion import fuse_features

REPORTS = Path(__file__).resolve().parents[2] / "reports"
RUNS = sorted(p.parent for p in REPORTS.glob("*/fused_timeline.jsonl")) if REPORTS.exists() else []


def _read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


@pytest.mark.skipif(not RUNS, reason="no stored runs under reports/")
@pytest.mark.parametrize("run_dir", RUNS, ids=[p.name for p in RUNS])
def test_fusion_reproduces_stored_signals_and_notes(run_dir: Path):
    report = json.loads((run_dir / "report.json").read_text(encoding="utf-8"))
    stored = _read(run_dir / "fused_timeline.jsonl")
    fused = fuse_features(
        webcam_features=_read(run_dir / "webcam_features.jsonl"),
        audio_features=_read(run_dir / "audio_features.jsonl"),
        screen_features=_read(run_dir / "screen_features.jsonl"),
        duration=report["duration_seconds"],
        window_seconds=report["config"]["fusion"]["window_seconds"],
    )
    assert len(fused) == len(stored)
    for new, old in zip(fused, stored):
        assert (new.window_start, new.window_end) == (old["window_start"], old["window_end"])
        assert new.signals == old["signals"]
        assert new.notes == old["notes"]
