from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class WebcamFeature:
    timestamp: float
    face_detected: bool
    detection_score: float | None = None
    gaze_x: float | None = None
    gaze_y: float | None = None
    head_yaw: float | None = None
    head_pitch: float | None = None
    head_roll: float | None = None
    blink: float | None = None
    mouth_open: float | None = None
    brow_down: float | None = None
    smile: float | None = None
    cheek_squint: float | None = None
    valence_proxy: float | None = None
    arousal_proxy: float | None = None
    blendshapes_top: dict[str, float] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class AudioSegment:
    start: float
    end: float
    text: str = ""
    confidence: float | None = None
    rms: float | None = None
    zcr: float | None = None
    pitch_mean: float | None = None
    pitch_std: float | None = None
    speaking_rate_wps: float | None = None
    pause_ratio: float | None = None
    valence_proxy: float | None = None
    arousal_proxy: float | None = None
    voiced_ratio: float | None = None
    silence_ratio: float | None = None
    voiced_frames: int | None = None
    n_frames: int | None = None
    speech_present: bool | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def timestamp(self) -> float:
        return self.start

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["timestamp"] = self.timestamp
        return data


@dataclass(slots=True)
class ScreenFeature:
    timestamp: float
    frame_index: int
    change_score: float | None = None
    scene_changed: bool = False
    ocr_text: str = ""
    ocr_confidence: float | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class MouseFeature:
    """Agregados de mouse tracking em uma janela temporal (segundos relativos à sessão)."""

    timestamp: float
    window_end: float
    move_count: int = 0
    click_count: int = 0
    wheel_count: int = 0
    event_count: int = 0
    path_length_px: float | None = None
    mean_speed_px_s: float | None = None
    mean_accel_px_s2: float | None = None
    direction_changes: int = 0
    pause_ratio: float | None = None
    idle_ratio: float | None = None
    hesitation_pauses: int = 0
    contemplation_pauses: int = 0
    pauses_before_click: int = 0
    activity_rate_hz: float | None = None
    inter_move_interval_std: float | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class FusedWindow:
    window_start: float
    window_end: float
    webcam: dict[str, Any] = field(default_factory=dict)
    audio: dict[str, Any] = field(default_factory=dict)
    screen: dict[str, Any] = field(default_factory=dict)
    mouse: dict[str, Any] = field(default_factory=dict)
    signals: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
