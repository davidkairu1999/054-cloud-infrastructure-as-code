import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        healthy = self.path in {"/", "/health"}
        body = json.dumps(
            {"service": os.environ["P100_SERVICE"], "version": "1.0.0", "status": "ok"}
            if healthy
            else {"error": "not found"}
        ).encode()
        self.send_response(200 if healthy else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format, *_args):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8000), Handler).serve_forever(poll_interval=0.1)
