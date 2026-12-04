"""Local chat-completions recorder with a bounded, explicit transport timeout."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import time
import urllib.error
import urllib.request
from pathlib import Path


def serve(output, port, limit, timeout):
    output.mkdir(parents=True, exist_ok=False)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    count = 0

    def save(name, value):
        (output / name).write_text(json.dumps(value, indent=2) + "\n")

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            nonlocal count
            if self.path != "/v1/chat/completions" or count >= limit:
                self.send_error(429, "Local call budget or endpoint restriction")
                return
            count += 1
            key = f"{count:02d}"
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            save(key + "_request.json", body)
            body.update(model="qwen3-8b-local", temperature=0, stream=False,
                        chat_template_kwargs={"enable_thinking": False})
            body["max_tokens"] = min(body.get("max_tokens", 8192), 8192)
            save(key + "_forwarded.json", body)
            request = urllib.request.Request("http://127.0.0.1:18841/v1/chat/completions",
                data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            start = time.monotonic()
            try:
                with opener.open(request, timeout=timeout) as response:
                    data, status = response.read(), response.status
                save(key + "_backend.json", json.loads(data))
            except urllib.error.HTTPError as exc:
                data, status = exc.read(), exc.code
                (output / (key + "_error.txt")).write_bytes(data)
            except (OSError, ValueError) as exc:
                data, status = json.dumps({"error": str(exc)}).encode(), 504
                save(key + "_error.json", {"error": str(exc)})
            save(key + "_status.json", dict(http_status=status, seconds=time.monotonic()-start))
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            try:
                self.wfile.write(data)
            except BrokenPipeError:
                pass

    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--port", type=int, default=18842)
    p.add_argument("--limit", type=int, default=24)
    p.add_argument("--timeout", type=int, default=600)
    a = p.parse_args()
    serve(a.output, a.port, a.limit, a.timeout)
