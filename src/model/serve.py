"""Serve the model over SageMaker's HTTP contract (GET /ping, POST /invocations).

Adapted from src/serve.py in rav94/sagemaker-ai-signal-to-action-workshop (MIT).
"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import joblib

from train import MODEL_FILE, VERSION_FILE

MAX_BODY_BYTES = 16_384
MAX_TEXT_CHARS = 2_000


def classify(model, version, payload):
    text = payload.get("text") if isinstance(payload, dict) else None
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT_CHARS:
        raise ValueError(f"text must be a non-empty string of at most {MAX_TEXT_CHARS} characters")
    probabilities = model.predict_proba([text])[0]
    best = int(probabilities.argmax())
    return {"category": str(model.classes_[best]), "score": float(probabilities[best]), "modelVersion": version}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.reply(200, {"status": "ok"}) if self.path == "/ping" else self.reply(404, {"error": "unknown route"})

    def do_POST(self):
        if self.path != "/invocations":
            return self.reply(404, {"error": "unknown route"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= MAX_BODY_BYTES:
                raise ValueError("body is empty or too large")
            self.connection.settimeout(5)
            result = classify(self.server.model, self.server.version, json.loads(self.rfile.read(size)))
        except (ValueError, RecursionError, TimeoutError) as error:
            return self.reply(400, {"error": str(error) or "invalid request"})
        self.reply(200, result)

    def log_message(self, *args):
        """Keep request text out of the logs."""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", default="/opt/ml/model")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args(argv)
    folder = Path(args.model_dir)
    with ThreadingHTTPServer(("0.0.0.0", args.port), Handler) as server:
        server.model = joblib.load(folder / MODEL_FILE)
        server.version = (folder / VERSION_FILE).read_text(encoding="utf-8").strip()
        print(f"serving release {server.version}")
        server.serve_forever()
