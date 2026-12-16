from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class FirebaseService(ABC):
    @abstractmethod
    def get_document(self, collection: str, document_id: str) -> dict[str, Any] | None:
        pass

    @abstractmethod
    def download_blob_to_file(self, storage_path: str, local_path: Path) -> Path:
        pass