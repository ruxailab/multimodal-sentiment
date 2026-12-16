from __future__ import annotations

import subprocess
from pathlib import Path

import cv2


def has_video_stream(path: str | Path) -> bool:
    """Return whether the container has a video stream.

    Audio-only ``.webm`` files (microphone recordings) have no video stream.
    Opening them with ``cv2.VideoCapture`` makes OpenCV fall through to the
    image-sequence backend.
    """
    try:
        proc = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_type",
                "-of",
                "csv=p=0",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except FileNotFoundError:
        return True
    return proc.returncode == 0 and proc.stdout.strip().startswith("video")


def open_video_capture(path: str | Path) -> cv2.VideoCapture:
    """Open a video file with FFmpeg, skipping the image-sequence backend.

    ``CAP_ANY`` also probes ``CV_IMAGES``. ``icvExtractPattern`` asserts
    ``number < max_number`` (1e9) when the filename stem is a long integer,
    such as an epoch-millisecond id (``1796914804731.webm``).
    """
    path_str = str(path)
    if hasattr(cv2, "CAP_FFMPEG"):
        return cv2.VideoCapture(path_str, cv2.CAP_FFMPEG)
    return cv2.VideoCapture(path_str)
