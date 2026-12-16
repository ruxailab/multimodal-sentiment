from __future__ import annotations

import logging
import os
import uuid
from pathlib import Path

from flask import Blueprint, jsonify, request
from pydantic import ValidationError

from schemas.process_task_request import ProcessTaskRequest
from services.assets.download_assets import download_task_assets
from services.data.firebase_imp import FirebaseImp
from services.pipeline.run_architecture_b import run_architecture_b_for_task
from services.study.resolve_task_context import ResolveTaskError, resolve_task_context
from utils.cleanup import remove_work_dir

logger = logging.getLogger(__name__)

pipeline_routes = Blueprint("pipeline_routes", __name__)

_firebase: FirebaseImp | None = None


def _get_firebase() -> FirebaseImp:
    global _firebase
    if _firebase is not None:
        return _firebase
    storage_bucket = os.getenv("FIREBASE_STORAGE_BUCKET")
    if not storage_bucket:
        raise RuntimeError("FIREBASE_STORAGE_BUCKET not set")
    _firebase = FirebaseImp(storage_bucket=storage_bucket)
    return _firebase


@pipeline_routes.route("/process_task", methods=["POST", "OPTIONS"])
def process_task():
    if request.method == "OPTIONS":
        return "", 204

    try:
        payload = ProcessTaskRequest.model_validate(request.get_json(silent=True) or {})
    except ValidationError as exc:
        return jsonify({"error": "Invalid request body", "details": exc.errors()}), 400

    work_root = Path("static/work") / str(uuid.uuid4())
    try:
        firebase = _get_firebase()
        context = resolve_task_context(
            firebase,
            study_id=payload.study_id,
            answers_doc_id=payload.answers_doc_id,
            user_doc_id=payload.user_doc_id,
            task_id=payload.task_id,
        )
        assets = download_task_assets(firebase, context.media, work_root / "assets")
        if not any((assets.webcam, assets.audio, assets.screen, assets.mouse_tracking)):
            return jsonify({"error": "Could not download any media from Storage"}), 412

        result = run_architecture_b_for_task(context, assets)
        return jsonify(result), 200
    except ResolveTaskError as exc:
        return jsonify({"error": str(exc)}), exc.status_code
    except RuntimeError as exc:
        logger.exception("Configuration error")
        return jsonify({"error": str(exc)}), 500
    except Exception:
        logger.exception("Pipeline processing failed")
        return jsonify({"error": "Pipeline processing failed"}), 500
    finally:
        remove_work_dir(work_root)