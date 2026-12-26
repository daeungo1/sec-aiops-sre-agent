"""Synthetic shop service. ROLE selects order, payment, recommend, loadgen or modelgen."""
import json, os, queue, re, secrets, socket, sys, threading, time, urllib.error, urllib.parse, urllib.request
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
SLOW_MS = int(os.environ.get("SLOW_MS", "0"))
TELEMETRY = dict(p.split("=", 1) for p in os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING", "").split(";") if "=" in p)
_spans = queue.Queue(5000)
_token = {"value": None, "expires": 0}


def log(**fields):
    print(json.dumps({"service": ROLE, "release": RELEASE, **fields}, ensure_ascii=False), flush=True)


def span(kind, trace, parent, span_id, name, start, code, target=""):
    """Queues one request or dependency for Application Insights. Tracing never delays or breaks a response."""
    if not TELEMETRY:
        return
    ms = round((time.time() - start) * 1000)
    data = {"ver": 2, "id": span_id, "name": name, "success": code < 400,
            "duration": f"00:{ms // 60000:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"}
    data |= {"responseCode": str(code)} if kind == "Request" else {"resultCode": str(code), "type": "HTTP", "target": target, "data": name}
    try:
        _spans.put_nowait({
            "name": f"Microsoft.ApplicationInsights.{kind}", "iKey": TELEMETRY["InstrumentationKey"],
            "time": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(start)) + f".{int(start % 1 * 1000):03}Z",
            "tags": {"ai.cloud.role": f"{ROLE}-api", "ai.cloud.roleInstance": socket.gethostname(), "ai.application.ver": RELEASE,
                     "ai.operation.id": trace, "ai.operation.parentId": parent},
            "data": {"baseType": "RequestData" if kind == "Request" else "RemoteDependencyData", "baseData": data}})
    except queue.Full:
        pass


def send_spans():
    while True:
        batch = [_spans.get()]
        time.sleep(5)
        while len(batch) < 500 and not _spans.empty():
            batch.append(_spans.get())
        try:
            url = TELEMETRY["IngestionEndpoint"].rstrip("/") + "/v2.1/track"
            urllib.request.urlopen(urllib.request.Request(url, json.dumps(batch).encode(), {"Content-Type": "application/json"}), timeout=10).read()
        except (urllib.error.URLError, OSError) as exc:
            log(level="warning", msg=f"telemetry not sent: {exc}")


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
        # W3C trace context: the caller's span is the parent of this request.
        caller = re.fullmatch(r"00-([0-9a-f]{32})-([0-9a-f]{16})-\w\w", self.headers.get("traceparent", ""))
        trace, parent = caller.groups() if caller else (secrets.token_hex(16), "")
        request_id, call_id = secrets.token_hex(8), secrets.token_hex(8)
        time.sleep(SLOW_MS / 1000)
        try:
            if ROLE == "order":
                call = urllib.request.Request(PAYMENT_URL, headers={"traceparent": f"00-{trace}-{call_id}-01"})
                urllib.request.urlopen(call, timeout=2).read()
            elif ROLE == "recommend":
                status, error, extra = call_model()
        except (urllib.error.URLError, socket.timeout, OSError) as exc:
            status, error = 500, f"{'payment' if ROLE == 'order' else 'model'} call failed: {exc}"
            if ROLE == "order":
                extra = {"payment_url": PAYMENT_URL}
        if ROLE != "payment":
            target = urllib.parse.urlparse(PAYMENT_URL if ROLE == "order" else MODEL_ENDPOINT).netloc
            span("RemoteDependency", trace, request_id, call_id, f"GET {PAYMENT_URL}" if ROLE == "order" else f"POST {MODEL_DEPLOYMENT}",
                 start, extra.get("upstream_status", status), target)
        self.reply(status, {"service": ROLE, "error": error})
        span("Request", trace, parent, request_id, f"GET {self.path}", start, status)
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
    if TELEMETRY:
        threading.Thread(target=send_spans, daemon=True).start()
    ThreadingHTTPServer(("", 8080), Handler).serve_forever()
