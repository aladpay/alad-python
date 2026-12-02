# alad-python

Official Python client for the [Alad](https://alad.et) payments API — hosted
checkout and payment verification for Ethiopian banks and wallets.

No runtime dependencies; Python 3.10+.

```bash
pip install alad
```

## Usage

```python
from alad import Alad

alad = Alad("lk_live_...")  # your API key

checkout = alad.create_checkout(
    amount=250,  # ETB
    success_url="https://shop.example/success",
    callback_url="https://shop.example/webhooks/alad",
    name="Abebe",
    phone="0911000000",
)
print("Send the payer to:", checkout.pay_url)
```

Point at a sandbox with `Alad(key, base_url="https://sandbox.api.alad.et")`.

## API

| Method | Description |
|---|---|
| `create_checkout(**params)` | Create a hosted checkout; redirect to `checkout.pay_url`. |
| `get_checkout(token)` | Fetch a session by token or order id. |
| `cancel_checkout(token)` | Cancel an open session. |
| `confirm_checkout(token, **params)` | Submit a payment reference. |
| `verify(bank=..., reference=...)` / `verify(url=...)` | Verify a payment at the source. |
| `list_institutions()` | Supported banks and wallets. |
| `list_plans()` | Public pricing plans. |
| `get_status()` | Platform status. |

Non-2xx responses raise `alad.AladError` (`status_code`, `message`, `body`).

## Webhooks

```python
from alad import parse_webhook, webhook_is_paid

event = parse_webhook(request_body)
if webhook_is_paid(event):
    checkout = alad.get_checkout(event["order_id"])  # webhooks are unsigned: re-check
    if checkout.is_paid:
        fulfil(checkout.order_id)
```

## Examples

- [`examples/quickstart.py`](examples/quickstart.py) — create, fetch and verify in a script.
- [`examples/shop.py`](examples/shop.py) — a small web shop (stdlib `http.server`) with a pay
  button, success page, webhook handler and a `/verify` endpoint.

```bash
ALAD_API_KEY=lk_test_... PUBLIC_URL=https://your-tunnel.example python examples/shop.py
```

## License

MIT
