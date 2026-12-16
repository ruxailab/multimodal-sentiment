from arquitetura_b.fusion import fuse_features
from arquitetura_b.models import AudioSegment, ScreenFeature, WebcamFeature


def test_fuse_features_produces_windows():
    webcam = [
        WebcamFeature(timestamp=1.0, face_detected=True, gaze_x=0.01, blink=0.2, smile=0.5, brow_down=0.1, cheek_squint=0.4, arousal_proxy=0.3),
        WebcamFeature(timestamp=6.0, face_detected=True, gaze_x=0.3, blink=0.1, smile=0.1, brow_down=0.6, cheek_squint=0.05, arousal_proxy=0.2),
    ]
    audio = [
        AudioSegment(start=0.5, end=2.0, text="ok", speaking_rate_wps=2.0, pause_ratio=0.1, arousal_proxy=0.2),
        AudioSegment(start=5.5, end=7.0, text="não funciona", speaking_rate_wps=1.0, pause_ratio=0.7, arousal_proxy=0.1),
    ]
    screen = [
        ScreenFeature(timestamp=1.0, frame_index=0, change_score=0.0, scene_changed=False, ocr_text="Tela inicial"),
        ScreenFeature(timestamp=6.0, frame_index=30, change_score=20.0, scene_changed=True, ocr_text="Erro ao salvar"),
    ]

    fused = fuse_features(
        webcam_features=webcam,
        audio_features=audio,
        screen_features=screen,
        duration=10.0,
        window_seconds=5.0,
    )

    assert len(fused) == 2
    assert fused[0].window_start == 0.0
    assert fused[0].window_end == 5.0
    assert fused[0].webcam["available"] is True
    assert fused[0].webcam["cheek_squint_mean"] == 0.4
    assert fused[0].signals["cheek_squint_mean"] == 0.4
    assert fused[0].audio["available"] is True
    assert fused[0].screen["available"] is True
    assert "engagement" in fused[0].signals
    assert fused[1].signals["frustration_risk"] in {"medium", "high"}
