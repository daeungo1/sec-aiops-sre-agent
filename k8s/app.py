"""Synthetic shop service. ROLE selects order, payment, recommend, loadgen or modelgen."""
import json, os, socket, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROLE = os.environ.get("ROLE", "order")
RELEASE = os.environ.get("RELEASE", "unknown")
PAYMENT_URL = os.environ.get("PAYMENT_URL", "http://payment-api:8080/pay")
MODEL_ENDPOINT = os.environ.get("MODEL_ENDPOINT", "")
MODEL_DEPLOYMENT = os.environ.get("MODEL_DEPLOYMENT", "recommend-model")
MAX_TOKENS = int(os.environ.get("MAX_TOKENS", "64"))
BURST = int(os.environ.get("BURST", "1"))
INTERVAL = float(os.environ.get("INTERVAL", "1"))
_token = {"value": None, "expires": 0}


def log(**fields):
    print(json.dumps({"service": ROLE, "release": RELEASE, **fields}, ensure_ascii=False), flush=True)


def model_token():
    """AKS workload identity: exchange the service account token for an Entra token. No key is stored."""
    if time.time() > _token["expires"] - 300:
        with open(os.environ["AZURE_FEDERATED_TOKEN_FILE"], encoding="utf-8") as f:
            assertion = f.read()
        body = urllib.parse.urlencode({
            "grant_type": "client_credentials",
            "client_id": os.environ["AZURE_CLIENT_ID"],
            "client_assertion": assertion,
            "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
            "scope": "https://cognitiveservices.azure.com/.default",
        }).encode()
        url = f"{os.environ['AZURE_AUTHORITY_HOST']}{os.environ['AZURE_TENANT_ID']}/oauth2/v2.0/token"
        with urllib.request.urlopen(url, body, timeout=10) as r:
            token = json.load(r)
        _token.update(value=token["access_token"], expires=time.time() + token["expires_in"])
    return _token["value"]


def call_model():
    """Returns (status, error, fields for the log)."""
    body = json.dumps({"messages": [{"role": "user", "content": "Suggest one accessory for a phone."}],
                       "max_completion_tokens": MAX_TOKENS}).encode()
    request = urllib.request.Request(
        f"{MODEL_ENDPOINT}/openai/deployments/{MODEL_DEPLOYMENT}/chat/completions?api-version=2025-04-01-preview",
        body, {"Authorization": f"Bearer {model_token()}", "Content-Type": "application/json"})
    fields = {"model_deployment": MODEL_DEPLOYMENT}
    try:
        with urllib.request.urlopen(request, timeout=30) as r:
            fields["tokens"] = json.load(r)["usage"]["total_tokens"]
            return 200, None, fields
    except urllib.error.HTTPError as exc:
        try:
            message = json.load(exc)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            message = exc.reason
        fields |= {"upstream_status": exc.code, "retry_after": exc.headers.get("retry-after")}
        return 429 if exc.code == 429 else 502, f"model call failed: {message[:300]}", fields


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        start, status, error, extra = time.time(), 200, None, {}
        if self.path == "/healthz":
            return self.reply(200, {"ok": True})
        try:
            if ROLE == "order":
                urllib.request.urlopen(PAYMENT_URL, timeout=2).read()
            elif ROLE == "recommend":
                status, error, extra = call_model()
        except (urllib.error.URLError, socket.timeout, OSError) as exc:
            status, error = 500, f"{'payment' if ROLE == 'order' else 'model'} call failed: {exc}"
            if ROLE == "order":
                extra = {"payment_url": PAYMENT_URL}
        self.reply(status, {"service": ROLE, "error": error})
        log(level="error" if error else "info", route=self.path, status=status,
            ms=round((time.time() - start) * 1000), error=error, **extra)

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def get(url):
    try:
        urllib.request.urlopen(url, timeout=35).read()
    except Exception:
        pass  # The called service logs the failure.


def generate(url):
    with ThreadPoolExecutor(BURST) as pool:
        while True:
            list(pool.map(get, [url] * BURST))
            time.sleep(INTERVAL)


if __name__ == "__main__":
    if ROLE == "loadgen":
        sys.exit(generate("http://order-api:8080/orders"))
    if ROLE == "modelgen":
        sys.exit(generate("http://recommend-api:8080/recommend"))
    log(level="info", msg="started")
    ThreadingHTTPServer(("", 8080), Handler).serve_forever()
