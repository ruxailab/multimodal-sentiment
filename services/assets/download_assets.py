from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from services.assets.storage_paths import extract_storage_path_from_url, filename_from_storage_path
from services.data.firebase_service import FirebaseService
from services.study.resolve_task_context import TaskMediaUrls


@dataclass(frozen=True, slots=True)
class DownloadedTaskAssets:
    work_dir: Path
    webcam: Path | None
    audio: Path | None
    screen: Path | None
    mouse_tracking: Path | None


def _download_url(
    firebase: FirebaseService,
    url: str | None,
    folder: Path,
) -> Path | None:
    if not url:
        return None
    storage_path = extract_storage_path_from_url(url)
    if not storage_path:
        return None
    local = folder / filename_from_storage_path(storage_path)
    return firebase.download_blob_to_file(storage_path, local)


def download_task_assets(
    firebase: FirebaseService,
    media: TaskMediaUrls,
    work_dir: Path,
) -> DownloadedTaskAssets:
    work_dir.mkdir(parents=True, exist_ok=True)
    return DownloadedTaskAssets(
        work_dir=work_dir,
        webcam=_download_url(firebase, media.webcam_record_url, work_dir / "webcam"),
        audio=_download_url(firebase, media.audio_record_url, work_dir / "audio"),
        screen=_download_url(firebase, media.screen_record_url, work_dir / "screen"),
        mouse_tracking=_download_url(
            firebase,
            media.browser_tracking_url,
            work_dir / "mouse_tracking",
        ),
    )