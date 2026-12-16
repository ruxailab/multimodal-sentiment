from __future__ import annotations

from typing import Any

from .models import FusedWindow
from .sync import assign_to_windows, build_windows, mean


def _as_dict(item: Any) -> dict[str, Any]:
    if isinstance(item, dict):
        return item
    if hasattr(item, "to_dict"):
        return item.to_dict()
    return dict(vars(item))


def _summarize_webcam(items: list[dict[str, Any]]) -> dict[str, Any]:
    if not items:
        return {"available": False}
    faces = [1.0 if i.get("face_detected") else 0.0 for i in items]
    return {
        "available": True,
        "samples": len(items),
        "face_presence_rate": mean(faces),
        "gaze_x_mean": mean(i.get("gaze_x") for i in items),
        "gaze_y_mean": mean(i.get("gaze_y") for i in items),
        "head_yaw_mean": mean(i.get("head_yaw") for i in items),
        "head_pitch_mean": mean(i.get("head_pitch") for i in items),
        "blink_mean": mean(i.get("blink") for i in items),
        "smile_mean": mean(i.get("smile") for i in items),
        "brow_down_mean": mean(i.get("brow_down") for i in items),
        "cheek_squint_mean": mean(i.get("cheek_squint") for i in items),
        "valence_proxy_mean": mean(i.get("valence_proxy") for i in items),
        "arousal_proxy_mean": mean(i.get("arousal_proxy") for i in items),
    }


def _summarize_audio(items: list[dict[str, Any]]) -> dict[str, Any]:
    if not items:
        return {"available": False}
    text = " ".join(i.get("text", "").strip() for i in items if i.get("text")).strip()
    return {
        "available": True,
        "segments": len(items),
        "text": text,
        "rms_mean": mean(i.get("rms") for i in items),
        "pitch_mean": mean(i.get("pitch_mean") for i in items),
        "pitch_std_mean": mean(i.get("pitch_std") for i in items),
        "speaking_rate_wps_mean": mean(i.get("speaking_rate_wps") for i in items),
        "pause_ratio_mean": mean(i.get("pause_ratio") for i in items),
        "voiced_ratio_mean": mean(i.get("voiced_ratio") for i in items),
        "speech_segments": sum(1 for i in items if i.get("speech_present")),
        "valence_proxy_mean": mean(i.get("valence_proxy") for i in items),
        "arousal_proxy_mean": mean(i.get("arousal_proxy") for i in items),
    }


def _summarize_screen(items: list[dict[str, Any]]) -> dict[str, Any]:
    if not items:
        return {"available": False}
    texts = [i.get("ocr_text", "").strip() for i in items if i.get("ocr_text")]
    # Dedup preservando ordem para evitar repetição de OCR idêntico.
    dedup: list[str] = []
    for t in texts:
        if not dedup or t != dedup[-1]:
            dedup.append(t)
    return {
        "available": True,
        "samples": len(items),
        "scene_changes": sum(1 for i in items if i.get("scene_changed")),
        "change_score_mean": mean(i.get("change_score") for i in items),
        "ocr_text": " | ".join(dedup)[:1000],
    }


def _sentiment_label(valence: float | None) -> str:
    if valence is None:
        return "unknown"
    if valence >= 0.15:
        return "positive"
    if valence <= -0.15:
        return "negative"
    return "neutral"


def _rule_based_signals(webcam: dict[str, Any], audio: dict[str, Any], screen: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    notes: list[str] = []
    signals: dict[str, Any] = {
        "sentiment": "unknown",
        "sentiment_score": None,
        "engagement": "unknown",
        "cognitive_load": "unknown",
        "frustration_risk": "unknown",
        "confidence": "low",
    }

    evidence = 0

    face_rate = webcam.get("face_presence_rate")
    gaze_x = webcam.get("gaze_x_mean")
    blink = webcam.get("blink_mean")
    brow = webcam.get("brow_down_mean")
    smile = webcam.get("smile_mean")
    cheek_squint = webcam.get("cheek_squint_mean")
    valence_w = webcam.get("valence_proxy_mean")
    arousal_a = audio.get("arousal_proxy_mean")
    valence_a = audio.get("valence_proxy_mean")
    pause_ratio = audio.get("pause_ratio_mean")
    speaking_rate = audio.get("speaking_rate_wps_mean")
    scene_changes = screen.get("scene_changes")
    ocr_text = (screen.get("ocr_text") or "").lower()

    # Sentimento/valência agregada (proxy auditável, não diagnóstico).
    valences = [v for v in [valence_w, valence_a] if v is not None]
    if valences:
        sentiment_score = float(sum(valences) / len(valences))
        signals["sentiment_score"] = sentiment_score
        signals["sentiment"] = _sentiment_label(sentiment_score)
        notes.append(f"Sentimento proxy: {signals['sentiment']} (score={sentiment_score:.3f}).")

    if webcam.get("available"):
        evidence += 1
        if face_rate is not None and face_rate < 0.4:
            signals["engagement"] = "low"
            notes.append("Baixa presença facial na janela.")
        elif gaze_x is not None and abs(gaze_x) > 0.25:
            signals["engagement"] = "medium"
            notes.append("Desvio de olhar elevado; possível atenção fora da tela/tarefa.")
        else:
            signals["engagement"] = "high"

    if audio.get("available"):
        evidence += 1
        if pause_ratio is None and speaking_rate is None:
            notes.append("Sem fala detectada na janela; carga cognitiva não avaliável pelo áudio.")
        elif pause_ratio is not None and pause_ratio > 0.55:
            signals["cognitive_load"] = "high"
            notes.append("Pausas longas na fala; pode indicar carga cognitiva ou hesitação.")
        elif speaking_rate is not None and speaking_rate > 3.2:
            signals["cognitive_load"] = "medium"
            notes.append("Fala rápida; pode indicar ativação/carga moderada.")
        else:
            signals["cognitive_load"] = "low"

    if screen.get("available"):
        evidence += 1
        if scene_changes is not None and scene_changes >= 2:
            notes.append("Múltiplas mudanças na tela; contexto de tarefa dinâmico.")
        if any(k in ocr_text for k in ["erro", "error", "falha", "inválido", "invalid", "denied"]):
            signals["frustration_risk"] = "high"
            notes.append("OCR detectou termos associados a erro/falha.")
        elif brow is not None and brow > 0.45 and (smile is None or smile < 0.2):
            signals["frustration_risk"] = "medium"
            notes.append("Sobrancelhas contraídas com pouco sorriso; possível frustração.")
        else:
            signals["frustration_risk"] = "low"

    # Ajuste simples de confiança pela cobertura multimodal.
    if evidence == 1:
        signals["confidence"] = "low"
    elif evidence == 2:
        signals["confidence"] = "medium"
    elif evidence == 3:
        signals["confidence"] = "medium-high"

    # Arousal agregado quando houver proxies.
    arousals = [v for v in [webcam.get("arousal_proxy_mean"), arousal_a] if v is not None]
    if arousals:
        signals["arousal_proxy_mean"] = sum(arousals) / len(arousals)
    if blink is not None:
        signals["blink_mean"] = blink
    if cheek_squint is not None:
        signals["cheek_squint_mean"] = cheek_squint

    if not notes:
        notes.append("Sem sinais fortes detectados pelas regras atuais.")
    return signals, notes


def fuse_features(
    *,
    webcam_features: list[Any],
    audio_features: list[Any],
    screen_features: list[Any],
    duration: float,
    window_seconds: float,
) -> list[FusedWindow]:
    windows = build_windows(duration, window_seconds)
    webcam_dicts = [_as_dict(i) for i in webcam_features]
    audio_dicts = [_as_dict(i) for i in audio_features]
    screen_dicts = [_as_dict(i) for i in screen_features]

    wbuckets = assign_to_windows(webcam_dicts, windows)
    abuckets = assign_to_windows(audio_dicts, windows)
    sbuckets = assign_to_windows(screen_dicts, windows)

    fused: list[FusedWindow] = []
    for idx, (start, end) in enumerate(windows):
        webcam_summary = _summarize_webcam(wbuckets[idx])
        audio_summary = _summarize_audio(abuckets[idx])
        screen_summary = _summarize_screen(sbuckets[idx])
        signals, notes = _rule_based_signals(webcam_summary, audio_summary, screen_summary)
        fused.append(
            FusedWindow(
                window_start=start,
                window_end=end,
                webcam=webcam_summary,
                audio=audio_summary,
                screen=screen_summary,
                signals=signals,
                notes=notes,
            )
        )
    return fused
