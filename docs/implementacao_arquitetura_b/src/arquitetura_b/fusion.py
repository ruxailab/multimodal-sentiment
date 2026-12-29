from __future__ import annotations

import re
from typing import Any

from .models import FusedWindow
from .sync import assign_to_windows, build_windows, mean

# Word-boundary OCR terms to reduce false positives (e.g. "falhas e defeitos", "perro…").
# Evita "falhas e defeitos" (garantia) e substrings tipo "perro…"; exige palavra completa.
_OCR_ERROR_RE = re.compile(r"\b(erro|error|inválido|invalido|invalid|denied)\b", re.I)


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


def _summarize_mouse(items: list[dict[str, Any]]) -> dict[str, Any]:
    if not items:
        return {"available": False}
    # Janelas vazias (só idle) ainda contam como mouse disponível se o stream cobre a tarefa.
    active = [i for i in items if (i.get("event_count") or 0) > 0 or not i.get("raw", {}).get("empty")]
    # Mesmo com empty=True, o módulo emite uma feature por janela coberta pelo arquivo.
    return {
        "available": True,
        "samples": len(items),
        "move_count": sum(int(i.get("move_count") or 0) for i in items),
        "click_count": sum(int(i.get("click_count") or 0) for i in items),
        "wheel_count": sum(int(i.get("wheel_count") or 0) for i in items),
        "event_count": sum(int(i.get("event_count") or 0) for i in items),
        "path_length_px": mean(i.get("path_length_px") for i in items),
        "mean_speed_px_s": mean(i.get("mean_speed_px_s") for i in items),
        "mean_accel_px_s2": mean(i.get("mean_accel_px_s2") for i in items),
        "direction_changes": sum(int(i.get("direction_changes") or 0) for i in items),
        "pause_ratio": mean(i.get("pause_ratio") for i in items),
        "idle_ratio": mean(i.get("idle_ratio") for i in items),
        "hesitation_pauses": sum(int(i.get("hesitation_pauses") or 0) for i in items),
        "contemplation_pauses": sum(int(i.get("contemplation_pauses") or 0) for i in items),
        "pauses_before_click": sum(int(i.get("pauses_before_click") or 0) for i in items),
        "activity_rate_hz": mean(i.get("activity_rate_hz") for i in items),
        "inter_move_interval_std": mean(i.get("inter_move_interval_std") for i in items),
        "active_windows": len(active),
    }


def _sentiment_label(valence: float | None) -> str:
    if valence is None:
        return "unknown"
    if valence >= 0.15:
        return "positive"
    if valence <= -0.15:
        return "negative"
    return "neutral"


def _rule_based_signals(
    webcam: dict[str, Any],
    audio: dict[str, Any],
    screen: dict[str, Any],
    mouse: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], list[str]]:
    mouse = mouse or {"available": False}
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

    # Sentimento/valência agregada (proxy auditável). Mouse NÃO entra (literatura fraca em campo aberto).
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

    frustration_from_ocr = False
    if screen.get("available"):
        evidence += 1
        if scene_changes is not None and scene_changes >= 2:
            notes.append("Múltiplas mudanças na tela; contexto de tarefa dinâmico.")
        if _OCR_ERROR_RE.search(ocr_text):
            signals["frustration_risk"] = "high"
            frustration_from_ocr = True
            notes.append("OCR detectou termos associados a erro/falha (word-boundary).")
        elif brow is not None and brow > 0.45 and (smile is None or smile < 0.2):
            signals["frustration_risk"] = "medium"
            notes.append("Sobrancelhas contraídas com pouco sorriso; possível frustração.")
        else:
            signals["frustration_risk"] = "low"

    # --- Mouse tracking (4ª modalidade) ---
    if mouse.get("available"):
        evidence += 1
        idle = mouse.get("idle_ratio")
        activity = mouse.get("activity_rate_hz")
        contempl = int(mouse.get("contemplation_pauses") or 0)
        hesit = int(mouse.get("hesitation_pauses") or 0)
        pbc = int(mouse.get("pauses_before_click") or 0)
        dir_chg = int(mouse.get("direction_changes") or 0)
        speed = mouse.get("mean_speed_px_s")
        m_pause = mouse.get("pause_ratio")
        clicks = int(mouse.get("click_count") or 0)
        moves = int(mouse.get("move_count") or 0)

        # Engajamento: idle extremo rebaixa; atividade reforça se webcam ausente.
        if idle is not None and idle >= 0.75 and (moves + clicks) == 0:
            if signals["engagement"] == "high":
                signals["engagement"] = "medium"
                notes.append("Mouse idle elevado; engajamento rebaixado para medium.")
            elif signals["engagement"] == "unknown":
                signals["engagement"] = "low"
                notes.append("Sem atividade de mouse na janela; engajamento low (fallback).")
        elif signals["engagement"] == "unknown":
            if activity is not None and activity >= 2.0:
                signals["engagement"] = "high"
                notes.append("Alta taxa de eventos de mouse; engajamento high (fallback).")
            elif activity is not None and activity >= 0.4:
                signals["engagement"] = "medium"
                notes.append("Atividade moderada de mouse; engajamento medium (fallback).")
            else:
                signals["engagement"] = "low"
                notes.append("Baixa atividade de mouse; engajamento low (fallback).")

        # Carga cognitiva: fallback quando áudio não atribuiu rótulo.
        if signals["cognitive_load"] == "unknown":
            if contempl >= 2 or (m_pause is not None and m_pause >= 0.55):
                signals["cognitive_load"] = "high"
                notes.append(
                    "Mouse: pausas de contemplação/pause_ratio elevados; carga cognitiva high (fallback)."
                )
            elif dir_chg >= 4 and (speed is None or speed < 400):
                signals["cognitive_load"] = "medium"
                notes.append(
                    "Mouse: muitas mudanças de direção com velocidade moderada/baixa; CC medium (fallback)."
                )
            elif hesit >= 3 or contempl >= 1:
                signals["cognitive_load"] = "medium"
                notes.append("Mouse: hesitação/contemplação presente; CC medium (fallback).")
            elif (moves + clicks + int(mouse.get("wheel_count") or 0)) > 0:
                signals["cognitive_load"] = "low"
                notes.append("Mouse ativo sem padrão de pausa forte; CC low (fallback).")

        # Frustração / dificuldade: hesitação pré-clique (Arroyo / CogniMouse).
        if pbc >= 2 or (pbc >= 1 and dir_chg >= 5):
            if signals["frustration_risk"] in {"unknown", "low"}:
                signals["frustration_risk"] = "medium"
                notes.append(
                    "Mouse: pausas antes do clique / trajetória irregular; risco de dificuldade medium."
                )
            elif signals["frustration_risk"] == "medium" and not frustration_from_ocr:
                signals["frustration_risk"] = "high"
                notes.append("Mouse reforça hesitação; risco de frustração elevado para high.")
        elif signals["frustration_risk"] == "unknown":
            signals["frustration_risk"] = "low"

    # Confiança por cobertura multimodal (até 4).
    if evidence <= 1:
        signals["confidence"] = "low"
    elif evidence == 2:
        signals["confidence"] = "medium"
    elif evidence == 3:
        signals["confidence"] = "medium-high"
    else:
        signals["confidence"] = "high"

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
    mouse_features: list[Any] | None = None,
    duration: float,
    window_seconds: float,
) -> list[FusedWindow]:
    windows = build_windows(duration, window_seconds)
    webcam_dicts = [_as_dict(i) for i in webcam_features]
    audio_dicts = [_as_dict(i) for i in audio_features]
    screen_dicts = [_as_dict(i) for i in screen_features]
    mouse_dicts = [_as_dict(i) for i in (mouse_features or [])]

    wbuckets = assign_to_windows(webcam_dicts, windows)
    abuckets = assign_to_windows(audio_dicts, windows)
    sbuckets = assign_to_windows(screen_dicts, windows)
    mbuckets = assign_to_windows(mouse_dicts, windows) if mouse_dicts else [[] for _ in windows]

    fused: list[FusedWindow] = []
    for idx, (start, end) in enumerate(windows):
        webcam_summary = _summarize_webcam(wbuckets[idx])
        audio_summary = _summarize_audio(abuckets[idx])
        screen_summary = _summarize_screen(sbuckets[idx])
        mouse_summary = _summarize_mouse(mbuckets[idx])
        signals, notes = _rule_based_signals(webcam_summary, audio_summary, screen_summary, mouse_summary)
        fused.append(
            FusedWindow(
                window_start=start,
                window_end=end,
                webcam=webcam_summary,
                audio=audio_summary,
                screen=screen_summary,
                mouse=mouse_summary,
                signals=signals,
                notes=notes,
            )
        )
    return fused
