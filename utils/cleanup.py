from __future__ import annotations

import logging
import shutil
from pathlib import Path

logger = logging.getLogger(__name__)


def remove_work_dir(work_dir: Path) -> None:
    if not work_dir.exists():
        return
    try:
        shutil.rmtree(work_dir)
        logger.info("Removed work dir %s", work_dir)
    except OSError as exc:
        logger.warning("Failed to remove work dir %s: %s", work_dir, exc)