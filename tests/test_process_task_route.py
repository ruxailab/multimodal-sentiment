from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from app import app
from services.assets.download_assets import DownloadedTaskAssets
from services.study.resolve_task_context import ResolvedTaskContext, TaskMediaUrls


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


@patch("routes.pipeline_routes._get_firebase")
@patch("routes.pipeline_routes.run_architecture_b_for_task")
@patch("routes.pipeline_routes.download_task_assets")
@patch("routes.pipeline_routes.resolve_task_context")
def test_process_task_success(
    mock_resolve,
    mock_download,
    mock_run,
    mock_get_firebase,
    client,
):
    media = TaskMediaUrls("u1", "u2", None, None)
    mock_resolve.return_value = ResolvedTaskContext(
        study_id="s",
        answers_doc_id="a",
        user_doc_id="u",
        task_id="0",
        media=media,
        raw_task={},
    )
    work = Path("/tmp/fake")
    mock_download.return_value = DownloadedTaskAssets(
        work_dir=work,
        webcam=work / "w.webm",
        audio=None,
        screen=None,
        mouse_tracking=None,
    )
    mock_run.return_value = {
        "study_id": "s",
        "answers_doc_id": "a",
        "user_doc_id": "u",
        "task_id": "0",
        "modalities_present": media.modalities_present,
        "duration_seconds": 1.0,
        "counts": {"fused_windows": 1},
        "report": {"architecture": "Multimodal Sentiment"},
        "fused_timeline": [],
    }

    resp = client.post(
        "/process_task",
        json={
            "study_id": "s",
            "answers_doc_id": "a",
            "user_doc_id": "u",
            "task_id": "0",
        },
    )
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["report"]["architecture"] == "Multimodal Sentiment"
    assert body["study_id"] == "s"


def test_process_task_validation_error(client):
    resp = client.post("/process_task", json={"study_id": "only"})
    assert resp.status_code == 400