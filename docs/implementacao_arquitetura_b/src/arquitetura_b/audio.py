from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from .config import AudioConfig
from .models import AudioSegment


def _extract_audio_with_ffmpeg(source: Path, sr: int) -> Path:
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    tmp.close()
    out = Path(tmp.name)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(source),
        "-vn",
        "-ac",
        "1",
        "-ar",
        str(sr),
        "-f",
        "wav",
        str(out),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not out.exists() or out.stat().st_size == 0:
        out.unlink(missing_ok=True)
        raise RuntimeError(
            "Falha ao extrair áudio com ffmpeg. Verifique se ffmpeg está instalado e se o arquivo tem faixa de áudio."
        )
    return out


def load_audio(source: str | Path, sr: int = 16000) -> tuple[np.ndarray, int]:
    """Carrega áudio como mono. Tenta librosa; fallback para ffmpeg."""
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de áudio/vídeo não encontrado: {path}")

    try:
        import librosa  # type: ignore

        y, loaded_sr = librosa.load(str(path), sr=sr, mono=True)
        return y.astype(np.float32), int(loaded_sr)
    except Exception:
        # Fallback: extrair WAV via ffmpeg e carregar com soundfile/librosa.
        wav_path = _extract_audio_with_ffmpeg(path, sr)
        try:
            import soundfile as sf  # type: ignore

            y, loaded_sr = sf.read(str(wav_path), dtype="float32")
            if y.ndim > 1:
                y = np.mean(y, axis=1)
            if loaded_sr != sr:
                import librosa  # type: ignore

                y = librosa.resample(y, orig_sr=loaded_sr, target_sr=sr)
                loaded_sr = sr
            return y.astype(np.float32), int(loaded_sr)
        finally:
            wav_path.unlink(missing_ok=True)


FRAME_LENGTH = 2048
HOP_LENGTH = 512


def _empty_prosody() -> dict[str, Any]:
    return {
        "rms": None,
        "zcr": None,
        "pitch_mean": None,
        "pitch_std": None,
        "pause_ratio": None,
        "voiced_ratio": None,
        "silence_ratio": None,
        "voiced_frames": 0,
        "n_frames": 0,
        "speech_present": None,
    }


def _prosody_for_window(y: np.ndarray, sr: int, config: AudioConfig | None = None) -> dict[str, Any]:
    """Prosódia com decisão de vozeamento por frame.

    Um frame é vozeado quando o pYIN o marca como vozeado E sua energia RMS
    está acima do piso absoluto ``silence_floor_dbfs``. O piso é necessário
    porque o pYIN também marca ruído tonal de fundo (p.ex. zumbido) como vozeado.
    F0 é estatística só dos frames vozeados; pause_ratio é a fração de frames
    não vozeados, definida apenas quando há fala (voiced_ratio >= min_voiced_ratio).
    """
    import librosa  # type: ignore

    cfg = config or AudioConfig()
    out = _empty_prosody()
    if y.size == 0:
        return out

    rms = librosa.feature.rms(y=y, frame_length=FRAME_LENGTH, hop_length=HOP_LENGTH)[0]
    zcr = librosa.feature.zero_crossing_rate(y, frame_length=FRAME_LENGTH, hop_length=HOP_LENGTH)[0]
    out["rms"] = float(np.mean(rms)) if rms.size else None
    out["zcr"] = float(np.mean(zcr)) if zcr.size else None
    if not rms.size:
        return out

    floor = 10.0 ** (cfg.silence_floor_dbfs / 20.0)
    loud = rms >= floor

    voiced_flag = np.zeros(rms.shape, dtype=bool)
    f0 = np.full(rms.shape, np.nan)
    if y.size >= FRAME_LENGTH:
        try:
            f0_raw, vflag, _ = librosa.pyin(
                y,
                fmin=cfg.pitch_fmin,
                fmax=cfg.pitch_fmax,
                sr=sr,
                frame_length=FRAME_LENGTH,
                hop_length=HOP_LENGTH,
            )
            n = min(len(vflag), len(rms))
            voiced_flag[:n] = vflag[:n]
            f0[:n] = f0_raw[:n]
        except Exception:
            pass

    voiced = voiced_flag & loud & np.isfinite(f0)
    n_frames = int(rms.size)
    voiced_frames = int(voiced.sum())
    voiced_ratio = voiced_frames / n_frames
    speech_present = voiced_ratio >= cfg.min_voiced_ratio

    out.update(
        voiced_ratio=float(voiced_ratio),
        silence_ratio=float(np.mean(~loud)),
        voiced_frames=voiced_frames,
        n_frames=n_frames,
        speech_present=bool(speech_present),
    )
    if speech_present:
        f0_voiced = f0[voiced]
        out["pitch_mean"] = float(np.mean(f0_voiced))
        out["pitch_std"] = float(np.std(f0_voiced))
        out["pause_ratio"] = float(1.0 - voiced_ratio)
    return out


def extract_prosody_segments(y: np.ndarray, sr: int, config: AudioConfig) -> list[AudioSegment]:
    duration = len(y) / sr if sr else 0.0
    if duration <= 0:
        return []
    segments: list[AudioSegment] = []
    start = 0.0
    while start < duration - 1e-9:
        end = min(start + config.prosody_frame_seconds, duration)
        i0 = int(start * sr)
        i1 = int(end * sr)
        chunk = y[i0:i1]
        p = _prosody_for_window(chunk, sr, config)
        arousal_proxy = None
        if p["speech_present"]:
            # Proxy leve e auditável: energia + variação de pitch; indefinido sem fala.
            rms = p["rms"] or 0.0
            pstd = (p["pitch_std"] or 0.0) / 100.0
            arousal_proxy = float(min(1.0, 5.0 * rms + 0.5 * pstd))
        segments.append(
            AudioSegment(
                start=round(start, 3),
                end=round(end, 3),
                rms=p["rms"],
                zcr=p["zcr"],
                pitch_mean=p["pitch_mean"],
                pitch_std=p["pitch_std"],
                pause_ratio=p["pause_ratio"],
                arousal_proxy=arousal_proxy,
                voiced_ratio=p["voiced_ratio"],
                silence_ratio=p["silence_ratio"],
                voiced_frames=p["voiced_frames"],
                n_frames=p["n_frames"],
                speech_present=p["speech_present"],
                raw={
                    "voicing": "pyin+rms_floor",
                    "silence_floor_dbfs": config.silence_floor_dbfs,
                    "min_voiced_ratio": config.min_voiced_ratio,
                },
            )
        )
        start += config.prosody_hop_seconds
    return segments


def extract_asr_segments(audio_path: str | Path, config: AudioConfig) -> list[AudioSegment]:
    if not config.enable_asr:
        return []
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "faster-whisper não está disponível. Instale com: pip install faster-whisper"
        ) from exc

    model = WhisperModel(config.asr_model, device="cpu", compute_type="int8")
    # Decodifica com load_audio (16 kHz mono): o decode via PyAV do faster-whisper
    # quebra com versões recentes do PyAV (argumento metadata_errors removido).
    audio_array, _ = load_audio(audio_path, sr=16000)
    segments_iter, info = model.transcribe(
        audio_array,
        language=config.asr_language,
        beam_size=config.asr_beam_size,
        vad_filter=True,
    )
    out: list[AudioSegment] = []
    for seg in segments_iter:
        text = (seg.text or "").strip()
        duration = max(float(seg.end) - float(seg.start), 1e-6)
        words = [w for w in text.split() if w]
        speaking_rate = len(words) / duration if words else 0.0
        out.append(
            AudioSegment(
                start=round(float(seg.start), 3),
                end=round(float(seg.end), 3),
                text=text,
                confidence=float(getattr(seg, "avg_logprob", 0.0)),
                speaking_rate_wps=float(speaking_rate),
                raw={"language": getattr(info, "language", None)},
            )
        )
    return out


def _merge_audio(asr: list[AudioSegment], prosody: list[AudioSegment]) -> list[AudioSegment]:
    if not asr:
        return prosody
    if not prosody:
        return asr

    merged: list[AudioSegment] = []
    for a in asr:
        # Encontra janela de prosódia com maior sobreposição.
        best = None
        best_overlap = 0.0
        for p in prosody:
            overlap = max(0.0, min(a.end, p.end) - max(a.start, p.start))
            if overlap > best_overlap:
                best_overlap = overlap
                best = p
        if best is None:
            merged.append(a)
            continue
        merged.append(
            AudioSegment(
                start=a.start,
                end=a.end,
                text=a.text,
                confidence=a.confidence,
                rms=best.rms,
                zcr=best.zcr,
                pitch_mean=best.pitch_mean,
                pitch_std=best.pitch_std,
                speaking_rate_wps=a.speaking_rate_wps,
                pause_ratio=best.pause_ratio,
                valence_proxy=best.valence_proxy,
                arousal_proxy=best.arousal_proxy,
                voiced_ratio=best.voiced_ratio,
                silence_ratio=best.silence_ratio,
                voiced_frames=best.voiced_frames,
                n_frames=best.n_frames,
                speech_present=best.speech_present,
                raw={**best.raw, **a.raw},
            )
        )

    # Adiciona janelas de prosódia sem fala/ASR para manter sinal contínuo.
    for p in prosody:
        mid = (p.start + p.end) / 2.0
        covered = any(a.start <= mid <= a.end for a in asr)
        if not covered:
            merged.append(p)

    merged.sort(key=lambda s: (s.start, s.end))
    return merged


def extract_audio_features(source: str | Path, config: AudioConfig | None = None) -> list[AudioSegment]:
    """Extrai ASR + prosódia leve de um arquivo de áudio/vídeo."""
    cfg = config or AudioConfig()
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de áudio/vídeo não encontrado: {path}")

    prosody: list[AudioSegment] = []
    if cfg.enable_prosody:
        y, sr = load_audio(path, sr=cfg.sample_rate)
        prosody = extract_prosody_segments(y, sr, cfg)

    asr: list[AudioSegment] = []
    if cfg.enable_asr:
        asr = extract_asr_segments(path, cfg)

    return _merge_audio(asr, prosody)
