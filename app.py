import os
import string
import random
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

# In-memory store
store = {}

# ❌ REPO SIGNAL FAILURE #1: PORT hardcoded, not read from environment
PORT = 8000
ENV = os.environ.get("ENV", "development")


def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    while True:
        code = "".join(random.choices(chars, k=length))
        if code not in store:
            return code


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        if ENV != "test":
            super().log_message(format, *args)

    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]

        # ❌ FUNCTIONAL FAILURE #1: health check returns 204 instead of required 200
        if path == "/":
            self.send_json(204, {"status": "ok"})
            return

        short_code = path.lstrip("/")
        if short_code in store:
            original_url = store[short_code]
            # ❌ FUNCTIONAL FAILURE #2: redirect uses 200 + body instead of 3xx + Location header
            self.send_json(200, {"url": original_url})
        else:
            self.send_json(404, {"error": "Short code not found"})

    def do_POST(self):
        if self.path == "/shorten":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)

            try:
                data = json.loads(body)
            except (json.JSONDecodeError, ValueError):
                self.send_json(400, {"error": "Invalid JSON"})
                return

            url = data.get("url", "").strip()
            if not url:
                self.send_json(400, {"error": "Missing 'url' field"})
                return

            parsed = urlparse(url)
            if not parsed.scheme or not parsed.netloc:
                self.send_json(400, {"error": "Invalid URL"})
                return

            short_code = generate_short_code()
            store[short_code] = url

            # ❌ FUNCTIONAL FAILURE #3: response key is "code" not "short_code"
            self.send_json(200, {"code": short_code})
        else:
            self.send_json(404, {"error": "Not found"})


if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PORT), Handler)
    print(f"URL Shortener API running on port {PORT} [{ENV} mode]")
    server.serve_forever()
