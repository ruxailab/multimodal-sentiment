import json
from pathlib import Path

from arquitetura_b.fusion import fuse_features
from arquitetura_b.mouse import extract_mouse_features
from arquitetura_b.models import MouseFeature, WebcamFeature


def _write_ndjson(path: Path, rows: list[dict]) -> None:
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_extract_mouse_features_basic(tmp_path: Path):
    t0 = 1_000_000
    rows = [
        {
            "ts": t0,
            "source": "meta",
            "sessionStartedAt": t0,
            "viewport": {"w": 1280, "h": 720},
        },
        {"ts": t0 + 100, "source": "input", "device": "mouse", "action": "move", "x": 10, "y": 10},
        {"ts": t0 + 200, "source": "input", "device": "mouse", "action": "move", "x": 40, "y": 10},
        {"ts": t0 + 300, "source": "input", "device": "mouse", "action": "move", "x": 40, "y": 50},
        {"ts": t0 + 2500, "source": "input", "device": "mouse", "action": "down", "x": 40, "y": 50, "button": "left"},
        {
            "ts": t0 + 2600,
            "source": "browser",
            "kind": "click",
            "x": 40,
            "y": 50,
            "button": "left",
            "target": {"tag": "button", "text": "OK"},
        },
        {"ts": t0 + 8000, "source": "input", "device": "mouse", "action": "wheel", "x": 40, "y": 50},
    ]
    path = tmp_path / "track.ndjson"
    _write_ndjson(path, rows)

    feats = extract_mouse_features(path, window_seconds=5.0)
    assert len(feats) >= 2
    assert isinstance(feats[0], MouseFeature)
    assert feats[0].move_count >= 2
    assert feats[0].click_count >= 1
    assert feats[0].path_length_px is not None and feats[0].path_length_px > 0
    assert feats[0].direction_changes >= 1
    # Gap ~2.2s antes do clique => pause before click
    assert feats[0].pauses_before_click >= 1


def test_fuse_uses_mouse_for_cognitive_load_fallback():
    webcam = [WebcamFeature(timestamp=1.0, face_detected=True, gaze_x=0.01, blink=0.1)]
    mouse = [
        MouseFeature(
            timestamp=0.0,
            window_end=5.0,
            move_count=3,
            click_count=0,
            event_count=3,
            contemplation_pauses=2,
            pause_ratio=0.6,
            idle_ratio=0.6,
            activity_rate_hz=0.6,
        )
    ]
    fused = fuse_features(
        webcam_features=webcam,
        audio_features=[],
        screen_features=[],
        mouse_features=mouse,
        duration=5.0,
        window_seconds=5.0,
    )
    assert fused[0].mouse["available"] is True
    assert fused[0].signals["cognitive_load"] == "high"
    assert fused[0].signals["confidence"] in {"medium", "medium-high", "high"}
    assert any("Mouse" in n or "mouse" in n.lower() for n in fused[0].notes)
