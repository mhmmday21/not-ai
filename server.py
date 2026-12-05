"""NOT AI endpoint for deployment behind an HTTPS reverse proxy."""

import hmac
import json
import os
from collections import deque
from time import monotonic
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import URLError
from urllib.request import Request, urlopen

MAX_BODY = 16_384
MAX_QUESTION = 2_000
MAX_REQUESTS_PER_MINUTE = 12


def answer(question, api_key, model):
    payload = {
        "model": model,
        "input": question,
        "instructions": "Sorunun dilinde, saat ekranına uygun, kısa bir yanıt ver.",
        "max_output_tokens": 500,
        "store": False,
    }
    request = Request(
        "https://api.openai.com/v1/responses",
        data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=25) as response:
        result = json.load(response)

    text = "\n".join(
        part["text"]
        for item in result["output"]
        if item["type"] == "message"
        for part in item["content"]
        if part["type"] == "output_text"
    ).strip()
    if not text:
        raise ValueError("Empty model response")
    return text


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(8)

    def do_GET(self):
        if self.path == "/health":
            return self.respond(200, {"status": "ok"})
        self.respond(404, {"error": "Adres bulunamadı."})

    def log_message(self, format, *args):
        pass

    def respond(self, status, payload):
        data = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/ask":
            return self.respond(404, {"error": "Adres bulunamadı."})
        supplied = self.headers.get("Authorization", "").encode()
        if not hmac.compare_digest(supplied, self.server.authorization):
            return self.respond(401, {"error": "Erişim kodu geçersiz."})
        if self.headers.get_content_type() != "application/json":
            return self.respond(415, {"error": "JSON bekleniyor."})

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY:
                return self.respond(413, {"error": "İstek boyutu geçersiz."})
            body = json.loads(self.rfile.read(length))
            question = body.get("question") if isinstance(body, dict) else None
        except (ValueError, OSError):
            return self.respond(400, {"error": "İstek okunamadı."})

        if not isinstance(question, str) or not 0 < len(question.strip()) <= MAX_QUESTION:
            return self.respond(400, {"error": "Soru 1–2000 karakter olmalı."})
        now = monotonic()
        requests = self.server.recent_requests
        while requests and now - requests[0] >= 60:
            requests.popleft()
        if len(requests) >= MAX_REQUESTS_PER_MINUTE:
            return self.respond(429, {"error": "Çok fazla istek. Bir dakika sonra tekrar dene."})
        requests.append(now)

        try:
            result = answer(question.strip(), self.server.api_key, self.server.model)
        except (URLError, OSError, ValueError, KeyError, TypeError):
            return self.respond(502, {"error": "Yapay zekâ hizmeti yanıt veremedi."})
        self.respond(200, {"answer": result})


def main():
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    token = os.environ.get("NOT_AI_TOKEN", "").strip()
    model = os.environ.get("OPENAI_MODEL", "").strip()
    if not api_key or len(token) < 32 or not model:
        raise SystemExit("OPENAI_API_KEY, OPENAI_MODEL ve en az 32 karakterlik NOT_AI_TOKEN gerekli.")
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8787"))
    with HTTPServer((host, port), Handler) as server:
        server.recent_requests = deque()
        server.authorization = f"Bearer {token}".encode()
        server.api_key = api_key
        server.model = model
        server.serve_forever()


if __name__ == "__main__":
    main()
