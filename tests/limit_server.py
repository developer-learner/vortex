"""A stand-in model server for context-limit tests.

`pages` maps a GET path to {"status": int, "body": json, "raw": str,
"delay": seconds}; only what a test cares about needs to be given. /ready
always answers 200 and a chat completion always succeeds, so a model served
from here becomes ready whatever its limit pages do.

Used in-process (`LimitServer(pages)`) or as a child process that Vortex can
own and stop: `python tests/limit_server.py <port> <pages.json>`. A child
reads the file once, when it starts, like a real server reads its flags.
"""

from __future__ import annotations

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class LimitServer:
    def __init__(self, pages: dict[str, dict], port: int = 0) -> None:
        self.pages = pages
        self.hits: dict[str, int] = {}
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                if self.path == "/ready":
                    self._send(200, b"{}")
                    return
                if self.path == "/mock/hits":
                    self._send(200, json.dumps(outer.hits).encode())
                    return
                outer.hits[self.path] = outer.hits.get(self.path, 0) + 1
                page = outer.pages.get(self.path)
                if page is None:
                    self._send(404, b'{"detail": "not found"}')
                    return
                time.sleep(page.get("delay", 0))
                raw = page["raw"] if "raw" in page else json.dumps(page.get("body"))
                self._send(page.get("status", 200), raw.encode())

            def do_POST(self) -> None:
                self.rfile.read(int(self.headers.get("Content-Length", "0")))
                self._send(200, json.dumps({
                    "object": "chat.completion",
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": "hi"},
                                 "finish_reason": "stop"}],
                }).encode())

            def _send(self, status: int, data: bytes) -> None:
                try:
                    self.send_response(status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    return  # the reader gave up waiting, as the slow tests intend

            def log_message(self, *args: object) -> None:  # type: ignore[override]
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.server.daemon_threads = True
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()


if __name__ == "__main__":
    LimitServer(json.loads(Path(sys.argv[2]).read_text()), port=int(sys.argv[1])).thread.join()
