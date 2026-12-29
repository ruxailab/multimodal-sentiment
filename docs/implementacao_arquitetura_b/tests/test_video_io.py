import shutil
import subprocess
from pathlib import Path

import pytest

from arquitetura_b.pipeline import _video_duration

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is required")


def _write_audio_webm(path: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=0.3",
            "-c:a",
            "libopus",
            "-vn",
            str(path),
        ],
        check=True,
        capture_output=True,
    )


def _write_video_webm(path: Path) -> None:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=32x32:d=0.4",
            "-c:v",
            "libvpx",
            "-an",
            str(path),
        ],
        check=True,
        capture_output=True,
    )


def test_audio_only_numeric_webm_skips_image_sequence_backend(tmp_path: Path, capfd: pytest.CaptureFixture[str]):
    path = tmp_path / "1796914804725.webm"
    _write_audio_webm(path)

    assert _video_duration(path) is None

    captured = capfd.readouterr()
    assert "icvExtractPattern" not in captured.err
    assert "CV_IMAGES" not in captured.err


def test_numeric_video_webm_duration_without_image_sequence_warning(tmp_path: Path, capfd: pytest.CaptureFixture[str]):
    path = tmp_path / "1796914804731.webm"
    _write_video_webm(path)

    duration = _video_duration(path)

    assert duration is not None
    assert duration > 0
    captured = capfd.readouterr()
    assert "icvExtractPattern" not in captured.err
    assert "CV_IMAGES" not in captured.err
