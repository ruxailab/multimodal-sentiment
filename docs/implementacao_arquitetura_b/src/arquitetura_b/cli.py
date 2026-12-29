from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import PipelineConfig
from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arquitetura-b",
        description=(
            "Multimodal Sentiment: pipeline híbrida auditável para webcam + áudio + "
            "screen share (vídeo) + mouse tracking (.ndjson)."
        ),
    )
    parser.add_argument("--webcam", type=Path, help="Vídeo da webcam/face do participante.")
    parser.add_argument("--audio", type=Path, help="Arquivo de áudio ou vídeo com faixa de áudio.")
    parser.add_argument(
        "--screen",
        type=Path,
        help="Vídeo de screen share (apenas vídeo).",
    )
    parser.add_argument(
        "--mouse-tracking",
        type=Path,
        help="Arquivo .ndjson de browser/mouse tracking (RUXAILAB browserTrackingURL).",
    )
    parser.add_argument("--output", type=Path, default=Path("output"), help="Diretório de saída.")
    parser.add_argument("--window", type=float, default=5.0, help="Janela de fusão em segundos.")
    parser.add_argument("--webcam-fps", type=float, default=2.0, help="Amostragem da webcam em FPS.")
    parser.add_argument("--screen-fps", type=float, default=0.5, help="Amostragem do screen share em FPS.")
    parser.add_argument("--asr-model", default="tiny", help="Modelo faster-whisper (tiny, base, small...).")
    parser.add_argument("--asr-language", default="pt", help="Idioma do ASR (ex.: pt, en). Use 'auto' para detectar.")
    parser.add_argument("--no-asr", action="store_true", help="Desativa ASR.")
    parser.add_argument("--no-prosody", action="store_true", help="Desativa prosódia.")
    parser.add_argument("--no-ocr", action="store_true", help="Desativa OCR do screen share.")
    parser.add_argument("--ocr-lang", default="por+eng", help="Idiomas do Tesseract (ex.: por+eng).")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.webcam and not args.audio and not args.screen and not args.mouse_tracking:
        parser.error("Informe ao menos uma entrada: --webcam, --audio, --screen ou --mouse-tracking.")

    asr_language = None if args.asr_language == "auto" else args.asr_language
    cfg = PipelineConfig(output_dir=args.output)
    cfg.fusion.window_seconds = args.window
    cfg.webcam.sample_fps = args.webcam_fps
    cfg.screen.sample_fps = args.screen_fps
    cfg.screen.enable_ocr = not args.no_ocr
    cfg.screen.ocr_lang = args.ocr_lang
    cfg.audio.asr_model = args.asr_model
    cfg.audio.asr_language = asr_language
    cfg.audio.enable_asr = not args.no_asr
    cfg.audio.enable_prosody = not args.no_prosody
    cfg.mouse.window_seconds = args.window

    report = run_pipeline(
        webcam_video=args.webcam,
        audio_source=args.audio,
        screen_video=args.screen,
        mouse_tracking=args.mouse_tracking,
        config=cfg,
    )

    summary = {
        "report": report.get("report_path"),
        "duration_seconds": report.get("duration_seconds"),
        "counts": report.get("counts"),
        "outputs": report.get("outputs"),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
