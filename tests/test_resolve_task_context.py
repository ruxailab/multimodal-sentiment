from __future__ import annotations

from typing import Any

import pytest

from services.data.firebase_service import FirebaseService
from services.study.resolve_task_context import ResolveTaskError, resolve_task_context


class FakeFirebase(FirebaseService):
    def __init__(self, store: dict[tuple[str, str], dict[str, Any]]) -> None:
        self._store = store

    def get_document(self, collection: str, document_id: str) -> dict[str, Any] | None:
        return self._store.get((collection, document_id))

    def download_blob_to_file(self, storage_path: str, local_path):  # noqa: ANN001
        raise NotImplementedError


def _sample_store() -> dict[tuple[str, str], dict[str, Any]]:
    return {
        ("tests", "study-1"): {"answersDocId": "answer-1"},
        ("answers", "answer-1"): {
            "taskAnswers": {
                "user-1": {
                    "tasks": {
                        "0": {
                            "webcamRecordURL": "https://x/o/w%2Fcam.webm?alt=media",
                            "audioRecordURL": "https://x/o/w%2Faud.webm?alt=media",
                            "screenRecordURL": None,
                            "browserTrackingURL": "https://x/o/w%2Fmouse.ndjson?alt=media",
                        }
                    }
                }
            }
        },
    }


def test_resolve_task_context_success():
    fb = FakeFirebase(_sample_store())
    ctx = resolve_task_context(
        fb,
        study_id="study-1",
        answers_doc_id="answer-1",
        user_doc_id="user-1",
        task_id="0",
    )
    assert ctx.task_id == "0"
    assert ctx.media.modalities_present["webcam"] is True
    assert ctx.media.modalities_present["screen"] is False


def test_resolve_task_context_mismatch():
    fb = FakeFirebase(_sample_store())
    with pytest.raises(ResolveTaskError) as exc:
        resolve_task_context(
            fb,
            study_id="study-1",
            answers_doc_id="wrong",
            user_doc_id="user-1",
            task_id="0",
        )
    assert exc.value.status_code == 400