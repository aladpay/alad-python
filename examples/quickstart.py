"""Minimal end-to-end example for the Alad Python SDK.

Run with:  ALAD_API_KEY=lk_live_... python examples/quickstart.py
"""

from __future__ import annotations

import os

from alad import Alad, parse_webhook, webhook_is_paid

alad = Alad(os.environ.get("ALAD_API_KEY", "lk_live_..."))

# 1. Create a hosted checkout and send the payer to pay_url.
checkout = alad.create_checkout(
    amount=250,  # ETB
    success_url="https://shop.example/success",
    callback_url="https://shop.example/webhooks/alad",
    name="Abebe",
    phone="0911000000",
)
print("Pay URL:", checkout.pay_url)
print("Order:", checkout.order_id, "status:", checkout.status)

# 2. Later, confirm status (poll or from your webhook).
latest = alad.get_checkout(checkout.token)
print("Latest status:", latest.status, "paid:", latest.is_paid)

# 3. Verify a bank reference directly.
result = alad.verify(bank="cbe", reference="FT25ABC123")
print("Verify:", result.status, "valid:", result.valid)


# 4. In your web handler, parse the webhook body Alad POSTs to callback_url:
def handle_webhook(raw_body: str) -> None:
    event = parse_webhook(raw_body)
    if webhook_is_paid(event):
        print("Fulfil order", event.get("order_id"))
