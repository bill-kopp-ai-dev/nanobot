#!/usr/bin/env python3
"""Synthetic OpenAI-compatible provider fixture for the Percival WebUI rehearsal.

Plan 10 (docs/plans/10-2026-12-11-percival-user-machine-install.md), Fase 1.

The fixture answers the chat-completions call of the rehearsal with a fixed
synthetic answer, in the streaming and non-streaming shapes of the OpenAI
compatibility contract. It never talks to a real provider, holds no real
credential and answers nothing but the rehearsal question.

It is started as a disposable container inside the rehearsal Engine, on the
same user-defined network as the gateway, under the alias "provider".
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANSWER = "synthetic-provider-answer"
PORT = int(os.environ.get("PROVIDER_PORT", "8080"))


class Handler(BaseHTTPRequestHandler):
    """Minimal chat-completions endpoint with no external dependency."""

    protocol_version = "HTTP/1.1"

    def _json(self, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        self._json({"object": "list", "data": [{"id": "smoke-model", "object": "model"}]})

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            request = json.loads(raw or b"{}")
        except ValueError:
            request = {}
        model = str(request.get("model") or "smoke-model")
        if request.get("stream"):
            self._stream(model)
            return
        self._json({
            "id": "chatcmpl-percival-smoke",
            "object": "chat.completion",
            "created": 1700000000,
            "model": model,
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": ANSWER},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7},
        })

    def _stream(self, model: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        chunks = [
            {
                "id": "chatcmpl-percival-smoke",
                "object": "chat.completion.chunk",
                "created": 1700000000,
                "model": model,
                "choices": [{
                    "index": 0,
                    "delta": {"role": "assistant", "content": ANSWER},
                    "finish_reason": None,
                }],
            },
            {
                "id": "chatcmpl-percival-smoke",
                "object": "chat.completion.chunk",
                "created": 1700000000,
                "model": model,
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7},
            },
        ]
        for chunk in chunks:
            self.wfile.write(b"data: " + json.dumps(chunk).encode("utf-8") + b"\n\n")
            self.wfile.flush()
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()

    def log_message(self, *args: object) -> None:
        """Keep the rehearsal log free of per-request noise."""


def main() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.serve_forever()


if __name__ == "__main__":
    main()
