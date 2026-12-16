from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from services.data.firebase_service import FirebaseService


class ResolveTaskError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True, slots=True)
class TaskMediaUrls:
    webcam_record_url: str | None
    audio_record_url: str | None
    screen_record_url: str | None
    browser_tracking_url: str | None

    @property
    def modalities_present(self) -> dict[str, bool]:
        return {
            "webcam": bool(self.webcam_record_url),
            "audio": bool(self.audio_record_url),
            "screen": bool(self.screen_record_url),
            "mouse_tracking": bool(self.browser_tracking_url),
        }

    def has_any_modality(self) -> bool:
        return any(self.modalities_present.values())


@dataclass(frozen=True, slots=True)
class ResolvedTaskContext:
    study_id: str
    answers_doc_id: str
    user_doc_id: str
    task_id: str
    media: TaskMediaUrls
    raw_task: dict[str, Any]


def resolve_task_context(
    firebase: FirebaseService,
    *,
    study_id: str,
    answers_doc_id: str,
    user_doc_id: str,
    task_id: str,
) -> ResolvedTaskContext:
    study = firebase.get_document("tests", study_id)
    if study is None:
        raise ResolveTaskError("Study not found", 404)

    linked_answers = study.get("answersDocId") or study.get("answers_doc_id")
    if linked_answers and linked_answers != answers_doc_id:
        raise ResolveTaskError("study_id does not match answers_doc_id", 400)

    answer = firebase.get_document("answers", answers_doc_id)
    if answer is None:
        raise ResolveTaskError("Answer document not found", 404)

    task_answers = answer.get("taskAnswers") or {}
    evaluator = task_answers.get(user_doc_id)
    if not evaluator:
        raise ResolveTaskError("Evaluator not found in taskAnswers", 404)

    normalized_task_id = str(task_id)
    tasks = evaluator.get("tasks") or {}
    task = tasks.get(normalized_task_id)
    if not task:
        raise ResolveTaskError("Task not found for the given user_doc_id/task_id", 404)

    media = TaskMediaUrls(
        webcam_record_url=task.get("webcamRecordURL") or task.get("videoRecordURL"),
        audio_record_url=task.get("audioRecordURL"),
        screen_record_url=task.get("screenRecordURL"),
        browser_tracking_url=task.get("browserTrackingURL"),
    )
    if not media.has_any_modality():
        raise ResolveTaskError("No media URLs available for this task", 412)

    return ResolvedTaskContext(
        study_id=study_id,
        answers_doc_id=answers_doc_id,
        user_doc_id=user_doc_id,
        task_id=normalized_task_id,
        media=media,
        raw_task=task,
    )