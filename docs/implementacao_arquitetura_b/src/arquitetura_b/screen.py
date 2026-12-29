from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .config import ScreenConfig
from .models import ScreenFeature
from .video_io import open_video_capture


def _ocr_frame(frame_bgr: np.ndarray, lang: str) -> tuple[str, float | None, dict[str, Any]]:
    try:
        import pytesseract  # type: ignore
        from PIL import Image  # type: ignore
    except Exception:
        return "", None, {"ocr": "unavailable", "reason": "pytesseract/Pillow não instalados"}

    # Pré-processamento simples para OCR em telas.
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    image = Image.fromarray(thresh)

    try:
        data = pytesseract.image_to_data(image, lang=lang, output_type=pytesseract.Output.DICT)
        texts: list[str] = []
        confs: list[float] = []
        for text, conf in zip(data.get("text", []), data.get("conf", [])):
            text = (text or "").strip()
            if not text:
                continue
            try:
                c = float(conf)
            except Exception:
                c = -1.0
            if c >= 0:
                texts.append(text)
                confs.append(c)
        ocr_text = " ".join(texts).strip()
        ocr_conf = float(sum(confs) / len(confs)) / 100.0 if confs else None
        return ocr_text, ocr_conf, {"ocr": "ok"}
    except Exception as exc:
        return "", None, {"ocr": "error", "reason": str(exc)}


def extract_screen_features(video_path: str | Path, config: ScreenConfig | None = None) -> list[ScreenFeature]:
    """Extrai features de screen share a partir de vídeo (sem eventos de clique).

    Faz amostragem temporal, detecção simples de mudança de cena e OCR opcional.
    """
    cfg = config or ScreenConfig()
    video_path = Path(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"Vídeo de screen share não encontrado: {video_path}")

    cap = open_video_capture(video_path)
    if not cap.isOpened():
        raise RuntimeError(f"Não foi possível abrir o vídeo: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if not np.isfinite(fps) or fps <= 0:
        fps = 30.0
    sample_interval = 1.0 / max(cfg.sample_fps, 0.1)
    next_sample_t = 0.0
    features: list[ScreenFeature] = []
    prev_small: np.ndarray | None = None

    try:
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
            small = cv2.resize(frame_bgr, (320, 180))
            small_gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            change_score = None
            scene_changed = False
            if prev_small is not None:
                diff = cv2.absdiff(small_gray, prev_small)
                change_score = float(np.mean(diff))
                scene_changed = change_score >= cfg.change_threshold
            prev_small = small_gray

            ocr_text, ocr_conf, raw = "", None, {"ocr": "disabled"}
            if cfg.enable_ocr:
                # OCR apenas quando muda de cena ou no primeiro frame, para leveza.
                if frame_idx == 0 or scene_changed or not features:
                    ocr_text, ocr_conf, raw = _ocr_frame(frame_bgr, cfg.ocr_lang)
                else:
                    last = features[-1]
                    ocr_text, ocr_conf, raw = last.ocr_text, last.ocr_confidence, {"ocr": "reused"}

            features.append(
                ScreenFeature(
                    timestamp=float(timestamp),
                    frame_index=frame_idx,
                    change_score=change_score,
                    scene_changed=scene_changed,
                    ocr_text=ocr_text,
                    ocr_confidence=ocr_conf,
                    raw=raw,
                )
            )

            frame_idx += 1
            if cfg.max_frames is not None and len(features) >= cfg.max_frames:
                break
    finally:
        cap.release()

    return features
