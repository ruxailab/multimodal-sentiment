from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import coloredlogs
import firebase_admin
from firebase_admin import credentials, firestore, storage

from services.data.firebase_service import FirebaseService

logger = logging.getLogger(__name__)


class FirebaseImp(FirebaseService):
    def __init__(self, storage_bucket: str) -> None:
        self.storage_bucket = storage_bucket
        self._initialize_app()
        coloredlogs.install(
            level="INFO",
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
        self.db = firestore.client()
        self.storage_client = storage.bucket()

    def _initialize_app(self) -> None:
        use_storage_emulator = os.getenv("USE_STORAGE_EMULATOR", "").lower() == "true"
        use_firestore_emulator = os.getenv("USE_FIRESTORE_EMULATOR", "").lower() == "true"
        emulator_host = os.getenv("FIREBASE_EMULATOR_HOST", "localhost")

        if use_storage_emulator:
            storage_port = os.getenv("STORAGE_EMULATOR_PORT", "9199")
            os.environ["STORAGE_EMULATOR_HOST"] = f"http://{emulator_host}:{storage_port}"

        if use_firestore_emulator:
            firestore_port = os.getenv("FIRESTORE_EMULATOR_PORT", "8080")
            os.environ["FIRESTORE_EMULATOR_HOST"] = f"{emulator_host}:{firestore_port}"

        options: dict[str, Any] = {"storageBucket": self.storage_bucket}

        if use_storage_emulator or use_firestore_emulator:
            options["projectId"] = os.getenv("FIREBASE_PROJECT_ID", "demo-project")

        if not firebase_admin._apps:
            cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
            if cred_path and Path(cred_path).is_file():
                cred = credentials.Certificate(cred_path)
                firebase_admin.initialize_app(cred, options)
            else:
                firebase_admin.initialize_app(options=options)

    def get_document(self, collection: str, document_id: str) -> dict[str, Any] | None:
        ref = self.db.collection(collection).document(document_id)
        snap = ref.get()
        if not snap.exists:
            return None
        data = snap.to_dict() or {}
        data["_id"] = snap.id
        return data

    def download_blob_to_file(self, storage_path: str, local_path: Path) -> Path:
        logger.info("Downloading gs://%s/%s -> %s", self.storage_bucket, storage_path, local_path)
        local_path.parent.mkdir(parents=True, exist_ok=True)
        blob = self.storage_client.blob(storage_path)
        blob.download_to_filename(str(local_path))
        return local_path