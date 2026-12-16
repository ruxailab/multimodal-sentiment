from __future__ import annotations

from urllib.parse import unquote


def extract_storage_path_from_url(url: str | None) -> str | None:
    """Extract a Firebase Storage object path from a download URL."""
    if not url or not isinstance(url, str):
        return None
    try:
        encoded = url.split("/o/", 1)[1].split("?", 1)[0]
        return unquote(encoded)
    except (IndexError, ValueError):
        return None


def filename_from_storage_path(storage_path: str) -> str:
    return storage_path.split("/")[-1] if storage_path else "asset"