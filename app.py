from __future__ import annotations

import logging
import os

import coloredlogs
from dotenv import load_dotenv
from flask import Flask
from flask_cors import CORS

load_dotenv()

from routes.pipeline_routes import pipeline_routes

app = Flask(__name__)

cors_origins = os.environ.get("CORS_ORIGINS", "http://localhost:8080")
origins = [o.strip() for o in cors_origins.split(",") if o.strip()]

CORS(
    app,
    resources={r"/*": {"origins": origins}},
    supports_credentials=True,
)

app.register_blueprint(pipeline_routes)

app.config["DEBUG"] = os.environ.get("FLASK_DEBUG", "false").lower() == "true"


@app.route("/hello", methods=["GET"])
def hello_world():
    return {"message": "Multimodal Sentiment API"}, 200


if __name__ == "__main__":
    coloredlogs.install(
        level="INFO",
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    logging.getLogger(__name__).info("Starting Multimodal Sentiment API")
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)