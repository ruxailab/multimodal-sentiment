from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class WebcamConfig:
    """Configuração do módulo de webcam (leve, baseado em MediaPipe)."""

    sample_fps: float = 2.0
    max_frames: int | None = None
    min_detection_confidence: float = 0.5
    min_presence_confidence: float = 0.5
    min_tracking_confidence: float = 0.5
    # Modelo Face Landmarker do MediaPipe (baixado automaticamente se ausente).
    model_url: str = (
        "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
        "face_landmarker/float16/1/face_landmarker.task"
    )
    model_path: Path | None = None


@dataclass(slots=True)
class AudioConfig:
    """Configuração do módulo de áudio (leve)."""

    asr_model: str = "tiny"  # faster-whisper: tiny/base/small...
    asr_language: str | None = "pt"
    asr_beam_size: int = 1
    chunk_seconds: float = 10.0
    sample_rate: int = 16000
    prosody_frame_seconds: float = 3.0
    prosody_hop_seconds: float = 1.5
    enable_asr: bool = True
    enable_prosody: bool = True
    # Vozeamento: frame vozeado = pYIN voiced_flag e RMS >= piso absoluto.
    # Valores nominais (não calibrados): -40 dBFS equivale a RMS 0.01.
    silence_floor_dbfs: float = -40.0
    min_voiced_ratio: float = 0.1
    pitch_fmin: float = 50.0
    pitch_fmax: float = 400.0


@dataclass(slots=True)
class ScreenConfig:
    """Configuração do módulo de screen share (vídeo, sem cliques)."""

    sample_fps: float = 0.5
    max_frames: int | None = None
    ocr_lang: str = "por+eng"
    enable_ocr: bool = True
    change_threshold: float = 12.0  # diferença média de pixels para marcar mudança


@dataclass(slots=True)
class MouseConfig:
    """Configuração do módulo de mouse tracking (browserTrackingURL / .ndjson)."""

    # Se None, usa FusionConfig.window_seconds no pipeline.
    window_seconds: float | None = None
    idle_gap_seconds: float = 0.5
    hesitation_pause_min: float = 0.1
    hesitation_pause_max: float = 1.0
    contemplation_pause_min: float = 1.0
    contemplation_pause_max: float = 5.0
    pause_before_click_seconds: float = 0.2
    direction_change_degrees: float = 45.0
    min_move_px: float = 2.0


@dataclass(slots=True)
class FusionConfig:
    """Configuração da fusão/regra."""

    window_seconds: float = 5.0


@dataclass(slots=True)
class PipelineConfig:
    """Configuração geral da Multimodal Sentiment."""

    output_dir: Path = field(default_factory=lambda: Path("output"))
    webcam: WebcamConfig = field(default_factory=WebcamConfig)
    audio: AudioConfig = field(default_factory=AudioConfig)
    screen: ScreenConfig = field(default_factory=ScreenConfig)
    mouse: MouseConfig = field(default_factory=MouseConfig)
    fusion: FusionConfig = field(default_factory=FusionConfig)

    def ensure_output_dir(self) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        return self.output_dir
