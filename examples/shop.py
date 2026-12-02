"""Example shop: a tiny web app that takes payments through Alad.

Routes
  GET  /                  product page with a "Pay" button
  POST /checkout          creates a hosted checkout and redirects to Alad
  GET  /success           where Alad sends the payer back
  POST /webhooks/alad     Alad's callback; re-checks the session before fulfilling
  GET  /verify?bank=cbe&reference=FT...   verify a transfer reference

Run:
  pip install alad
  ALAD_API_KEY=lk_test_... PUBLIC_URL=https://your-tunnel.example python examples/shop.py

Uses only the standard library besides the SDK.
"""

from __future__ import annotations

import html
import json
import os
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from alad import DEFAULT_BASE_URL, Alad, AladError, parse_webhook

PORT = int(os.environ.get("PORT", "8000"))
PUBLIC_URL = os.environ.get("PUBLIC_URL", f"http://localhost:{PORT}").rstrip("/")
alad = Alad(
    os.environ.get("ALAD_API_KEY", "lk_test_replace_me"),
    base_url=os.environ.get("ALAD_BASE_URL", DEFAULT_BASE_URL),
)

PRODUCT = {"name": "Habesha coffee, 500g", "price": 250.0}
PAID_ORDERS: set[str] = set()  # use your database in a real app

PAGE = """<!doctype html><meta charset="utf-8"><title>Alad example shop</title>
<body style="font-family:system-ui;max-width:32rem;margin:4rem auto">
<h1>{name}</h1><p>{price:.2f} ETB</p>
<form method="post" action="/checkout"><button>Pay with Alad</button></form>
</body>"""


class Shop(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        url = urlparse(self.path)
        if url.path == "/":
            self._send(200, PAGE.format(**PRODUCT), "text/html")
        elif url.path == "/success":
            order = html.escape(parse_qs(url.query).get("order_id", [""])[0])
            self._send(200, f"<p>Thanks! Order {order} is being confirmed.</p>", "text/html")
        elif url.path == "/verify":
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                r = alad.verify(bank=q.get("bank"), reference=q.get("reference"), url=q.get("url"))
                self._json(200, {"valid": r.valid, "status": r.status, "bank": r.bank, "data": r.data})
            except AladError as e:
                self._json(e.status_code or 502, {"error": e.message})
        else:
            self._send(404, "not found", "text/plain")

    def do_POST(self) -> None:
        if self.path == "/checkout":
            try:
                checkout = alad.create_checkout(
                    amount=PRODUCT["price"],
                    items=[{"name": PRODUCT["name"], "quantity": 1, "price": PRODUCT["price"]}],
                    success_url=f"{PUBLIC_URL}/success",
                    cancel_url=f"{PUBLIC_URL}/",
                    callback_url=f"{PUBLIC_URL}/webhooks/alad",
                    nonce=uuid.uuid4().hex,  # idempotency key
                )
            except AladError as e:
                self._send(502, f"Could not start checkout: {html.escape(e.message)}", "text/plain")
                return
            self.send_response(303)
            self.send_header("Location", checkout.pay_url or "/")
            self.end_headers()
        elif self.path == "/webhooks/alad":
            body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            try:
                event = parse_webhook(body)
                # Webhooks are unsigned: always re-check with the API before fulfilling.
                ref = event.get("order_id") or event.get("sessionId") or ""
                checkout = alad.get_checkout(str(ref))
            except AladError as e:
                self._json(400, {"error": e.message})
                return
            if checkout.is_paid and checkout.order_id not in PAID_ORDERS:
                PAID_ORDERS.add(checkout.order_id)
                print(f"fulfil order {checkout.order_id}: {checkout.amount} {checkout.currency}")
            self._json(200, {"received": True})
        else:
            self._send(404, "not found", "text/plain")

    def _json(self, status: int, obj: object) -> None:
        self._send(status, json.dumps(obj), "application/json")

    def _send(self, status: int, body: str, ctype: str) -> None:
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{ctype}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    print(f"Example shop on http://localhost:{PORT}")
    ThreadingHTTPServer(("", PORT), Shop).serve_forever()
