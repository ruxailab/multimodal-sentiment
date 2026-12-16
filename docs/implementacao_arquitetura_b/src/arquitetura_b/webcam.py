from __future__ import annotations

import urllib.request
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .config import WebcamConfig
from .models import WebcamFeature
from .video_io import open_video_capture

DEFAULT_MODEL_DIR = Path.home() / ".cache" / "arquitetura_b"
DEFAULT_MODEL_PATH = DEFAULT_MODEL_DIR / "face_landmarker.task"


def ensure_face_landmarker_model(config: WebcamConfig) -> Path:
    path = config.model_path or DEFAULT_MODEL_PATH
    path = Path(path)
    if path.exists():
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(config.model_url, path)  # noqa: S310 - URL controlada por config
    return path


def _blendshape_map(result: Any) -> dict[str, float]:
    if not result.face_blendshapes:
        return {}
    # face_blendshapes[0] é lista de Category(score, index, category_name)
    return {b.category_name: float(b.score) for b in result.face_blendshapes[0]}


def _head_pose_from_matrix(result: Any) -> dict[str, float | None]:
    if not result.facial_transformation_matrixes:
        return {"yaw": None, "pitch": None, "roll": None}
    mat = np.array(result.facial_transformation_matrixes[0], dtype=float)
    if mat.shape != (4, 4):
        return {"yaw": None, "pitch": None, "roll": None}
    # Aproximação de Euler a partir da matriz de rotação 3x3.
    r = mat[:3, :3]
    sy = np.sqrt(r[0, 0] * r[0, 0] + r[1, 0] * r[1, 0])
    singular = sy < 1e-6
    if not singular:
        pitch = np.arctan2(-r[2, 0], sy)
        yaw = np.arctan2(r[1, 0], r[0, 0])
        roll = np.arctan2(r[2, 1], r[2, 2])
    else:
        pitch = np.arctan2(-r[2, 0], sy)
        yaw = np.arctan2(-r[1, 2], r[1, 1])
        roll = 0.0
    return {
        "yaw": float(yaw),
        "pitch": float(pitch),
        "roll": float(roll),
    }


def _gaze_proxy(landmarks: list[Any]) -> dict[str, float | None]:
    # FaceLandmarker retorna 478 landmarks normalizados. Usa íris quando disponível.
    # Índices comuns no mesh: iris esquerda 468-472, direita 473-477; centros 468, 473.
    if len(landmarks) < 478:
        return {"gaze_x": None, "gaze_y": None}
    left_iris = landmarks[468]
    right_iris = landmarks[473]
    # Posição relativa aproximada no frame normalizado [0,1].
    gaze_x = float(((left_iris.x + right_iris.x) / 2.0) - 0.5)
    gaze_y = float(((left_iris.y + right_iris.y) / 2.0) - 0.5)
    return {"gaze_x": gaze_x, "gaze_y": gaze_y}


def _safe_mean(values: list[float]) -> float | None:
    return float(sum(values) / len(values)) if values else None


def extract_webcam_features(video_path: str | Path, config: WebcamConfig | None = None) -> list[WebcamFeature]:
    """Extrai features faciais leves de um vídeo de webcam.

    Usa MediaPipe Face Landmarker (CPU por padrão). O modelo é baixado
    automaticamente na primeira execução.
    """
    cfg = config or WebcamConfig()
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Vídeo de webcam não encontrado: {video_path}")

    try:
        import mediapipe as mp  # type: ignore
        from mediapipe.tasks import python as mp_python  # type: ignore
        from mediapipe.tasks.python import vision  # type: ignore
    except Exception as exc:  # pragma: no cover - depende do ambiente
        raise RuntimeError(
            "MediaPipe não está disponível. Instale com: pip install mediapipe"
        ) from exc

    model_path = ensure_face_landmarker_model(cfg)

    base_options = mp_python.BaseOptions(model_asset_path=str(model_path))
    options = vision.FaceLandmarkerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_faces=1,
        min_face_detection_confidence=cfg.min_detection_confidence,
        min_face_presence_confidence=cfg.min_presence_confidence,
        min_tracking_confidence=cfg.min_tracking_confidence,
        output_face_blendshapes=True,
        output_facial_transformation_matrixes=True,
    )

    cap = open_video_capture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Não foi possível abrir o vídeo: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if not np.isfinite(fps) or fps <= 0:
        fps = 30.0
    sample_interval = 1.0 / max(cfg.sample_fps, 0.1)
    next_sample_t = 0.0
    features: list[WebcamFeature] = []

    try:
        with vision.FaceLandmarker.create_from_options(options) as landmarker:
            frame_idx = 0
            while True:
                ok, frame_bgr = cap.read()
                if not ok:
                    break
                pos_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
                timestamp = (pos_ms / 1000.0) if pos_ms and pos_ms > 0 else (frame_idx / fps)
                if timestamp + 1e-6 < next_sample_t:
                    frame_idx += 1
                    continue
                next_sample_t = timestamp + sample_interval

                frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
                timestamp_ms = int(timestamp * 1000)
                result = landmarker.detect_for_video(mp_image, timestamp_ms)

                face_detected = bool(result.face_landmarks)
                blendshapes = _blendshape_map(result)
                pose = _head_pose_from_matrix(result)
                gaze = {"gaze_x": None, "gaze_y": None}
                detection_score = None
                if face_detected:
                    gaze = _gaze_proxy(result.face_landmarks[0])
                    # MediaPipe tasks não expõe score direto aqui; usa presença como proxy.
                    detection_score = 1.0

                blink = _safe_mean(
                    [v for k, v in blendshapes.items() if k in {"eyeBlinkLeft", "eyeBlinkRight"}]
                )
                mouth_open = blendshapes.get("jawOpen")
                brow_down = _safe_mean(
                    [v for k, v in blendshapes.items() if k in {"browDownLeft", "browDownRight"}]
                )
                smile = _safe_mean(
                    [v for k, v in blendshapes.items() if k in {"mouthSmileLeft", "mouthSmileRight"}]
                )
                cheek_squint = _safe_mean(
                    [v for k, v in blendshapes.items() if k in {"cheekSquintLeft", "cheekSquintRight"}]
                )

                # Proxies simples e auditáveis (não são emoção clínica).
                # valence_proxy combina AU12 (smile), AU6 (cheek_squint) e AU4 (brow_down).
                valence_proxy = None
                if smile is not None or brow_down is not None or cheek_squint is not None:
                    valence_proxy = float((smile or 0.0) + 0.5 * (cheek_squint or 0.0) - (brow_down or 0.0))
                arousal_proxy = None
                if mouth_open is not None or blink is not None:
                    arousal_proxy = float((mouth_open or 0.0) + 0.5 * (blink or 0.0))

                top_blendshapes = dict(sorted(blendshapes.items(), key=lambda kv: kv[1], reverse=True)[:8])

                features.append(
                    WebcamFeature(
                        timestamp=float(timestamp),
                        face_detected=face_detected,
                        detection_score=detection_score,
                        gaze_x=gaze["gaze_x"],
                        gaze_y=gaze["gaze_y"],
                        head_yaw=pose["yaw"],
                        head_pitch=pose["pitch"],
                        head_roll=pose["roll"],
                        blink=blink,
                        mouth_open=mouth_open,
                        brow_down=brow_down,
                        smile=smile,
                        cheek_squint=cheek_squint,
                        valence_proxy=valence_proxy,
                        arousal_proxy=arousal_proxy,
                        blendshapes_top=top_blendshapes,
                    )
                )

                frame_idx += 1
                if cfg.max_frames is not None and len(features) >= cfg.max_frames:
                    break
    finally:
        cap.release()

    return features
