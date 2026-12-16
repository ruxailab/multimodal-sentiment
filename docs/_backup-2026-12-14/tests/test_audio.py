import numpy as np

from arquitetura_b.audio import _prosody_for_window, extract_prosody_segments
from arquitetura_b.config import AudioConfig
from arquitetura_b.fusion import fuse_features
from arquitetura_b.models import AudioSegment

SR = 16000


def _tone(freq: float, seconds: float, amplitude: float = 0.3) -> np.ndarray:
    t = np.arange(int(seconds * SR)) / SR
    return (amplitude * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def test_silence_has_no_voice_and_undefined_descriptors():
    p = _prosody_for_window(np.zeros(3 * SR, dtype=np.float32), SR)
    assert p["voiced_ratio"] == 0.0
    assert p["silence_ratio"] == 1.0
    assert p["speech_present"] is False
    assert p["pitch_mean"] is None
    assert p["pitch_std"] is None
    assert p["pause_ratio"] is None


def test_low_level_noise_below_floor_is_not_voice():
    rng = np.random.default_rng(0)
    noise = (0.001 * rng.standard_normal(3 * SR)).astype(np.float32)
    hum = _tone(60.0, 3.0, amplitude=0.002)
    p = _prosody_for_window(noise + hum, SR)
    assert p["speech_present"] is False
    assert p["pause_ratio"] is None


def test_synthetic_tone_is_voiced_with_stable_pitch():
    p = _prosody_for_window(_tone(200.0, 3.0), SR)
    assert p["speech_present"] is True
    assert p["voiced_ratio"] > 0.9
    assert abs(p["pitch_mean"] - 200.0) < 5.0
    assert p["pitch_std"] < 5.0
    assert p["pause_ratio"] < 0.1


def test_tone_followed_by_silence_gives_proportional_pause_ratio():
    y = np.concatenate([_tone(200.0, 1.5), np.zeros(int(1.5 * SR), dtype=np.float32)])
    p = _prosody_for_window(y, SR)
    assert p["speech_present"] is True
    assert 0.35 < p["pause_ratio"] < 0.65
    assert abs(p["pitch_mean"] - 200.0) < 5.0


def test_segments_without_speech_have_no_arousal():
    y = np.concatenate([np.zeros(3 * SR, dtype=np.float32), _tone(200.0, 3.0)])
    segs = extract_prosody_segments(y, SR, AudioConfig(enable_asr=False))
    first, last = segs[0], segs[-1]
    assert first.speech_present is False
    assert first.arousal_proxy is None
    assert first.pause_ratio is None
    assert last.speech_present is True
    assert last.arousal_proxy is not None


def test_fusion_abstains_on_cognitive_load_without_speech():
    audio = [AudioSegment(start=0.0, end=3.0, rms=0.001, pause_ratio=None, speech_present=False, voiced_ratio=0.0)]
    fused = fuse_features(webcam_features=[], audio_features=audio, screen_features=[], duration=5.0, window_seconds=5.0)
    assert fused[0].audio["available"] is True
    assert fused[0].audio["speech_segments"] == 0
    assert fused[0].signals["cognitive_load"] == "unknown"
