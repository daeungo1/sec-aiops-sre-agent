"""Synthetic shop service. ROLE selects order, payment or loadgen."""
import json, os, socket, sys, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROLE = os.environ.get("ROLE", "order")
RELEASE = os.environ.get("RELEASE", "unknown")
PAYMENT_URL = os.environ.get("PAYMENT_URL", "http://payment-api:8080/pay")


def log(**fields):
    print(json.dumps({"service": ROLE, "release": RELEASE, **fields}), flush=True)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        start, status, error = time.time(), 200, None
        if self.path == "/healthz":
            return self.reply(200, {"ok": True})
        if ROLE == "order":
            try:
                urllib.request.urlopen(PAYMENT_URL, timeout=2).read()
            except (urllib.error.URLError, socket.timeout, OSError) as exc:
                status, error = 500, f"payment call failed: {exc}"
        self.reply(status, {"service": ROLE, "error": error})
        log(level="error" if error else "info", route=self.path, status=status,
            ms=round((time.time() - start) * 1000), error=error, payment_url=PAYMENT_URL if error else None)

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def loadgen():
    while True:
        try:
            urllib.request.urlopen("http://order-api:8080/orders", timeout=5).read()
        except Exception:
            pass
        time.sleep(1)


if __name__ == "__main__":
    if ROLE == "loadgen":
        sys.exit(loadgen())
    log(level="info", msg="started")
    ThreadingHTTPServer(("", 8080), Handler).serve_forever()
