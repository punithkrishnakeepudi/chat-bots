"""Web dashboard chatbot. Run: python3 dashboard.py, then open http://localhost:8000"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from llm import DEFAULT_PROVIDER, LENGTHS, MODES, PROVIDERS, ask

PAGE = Path(__file__).with_name("index.html")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        if self.path == "/":
            self._send(200, (PAGE.read_text().replace("{{PROVIDER}}", DEFAULT_PROVIDER)
                       .replace("{{OPENROUTER_MODEL}}", PROVIDERS["openrouter"]["model"])
                       .replace("{{NVIDIA_MODEL}}", PROVIDERS["nvidia"]["model"])), "text/html; charset=utf-8")
        else:
            self._send(404, '{"error": "not found"}')

    def do_POST(self):
        if self.path != "/chat":
            return self._send(404, '{"error": "not found"}')
        try:
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            history, length, mode = req["history"], req.get("length", "medium"), req.get("mode", "normal")
            provider = req.get("provider", DEFAULT_PROVIDER)
            if length not in LENGTHS or mode not in MODES or provider not in PROVIDERS or not isinstance(history, list):
                raise ValueError("bad request")
            self._send(200, json.dumps(ask(history, length, mode, provider)))
        except Exception as e:
            self._send(500, json.dumps({"error": str(e)}))


if __name__ == "__main__":
    print(f"Dashboard running at http://localhost:8000  (default provider: {DEFAULT_PROVIDER})")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
