from __future__ import annotations

from pydantic import BaseModel, Field


class ProcessTaskRequest(BaseModel):
    study_id: str = Field(..., min_length=1, description="Firestore tests/{study_id}")
    answers_doc_id: str = Field(..., min_length=1, description="Firestore answers document id")
    user_doc_id: str = Field(
        ...,
        min_length=1,
        description="Key under answers.taskAnswers (evaluator / cooperator id)",
    )
    task_id: str = Field(
        ...,
        min_length=1,
        description='Task index key in taskAnswers[user].tasks, e.g. "0"',
    )