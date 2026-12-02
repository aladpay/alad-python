from __future__ import annotations

import json

import pytest

from alad import Alad, AladError, parse_webhook, webhook_is_paid


class FakeTransport:
    def __init__(self, status: int, response: dict) -> None:
        self.status = status
        self.response = json.dumps(response)
        self.method = None
        self.url = None
        self.headers = None
        self.body = None

    def __call__(self, method, url, headers, body):
        self.method, self.url, self.headers, self.body = method, url, headers, body
        return self.status, self.response


def test_create_checkout_maps_fields():
    t = FakeTransport(
        201,
        {
            "success": True,
            "order_id": "LK123",
            "pay_url": "https://pay.alad.et/LK123",
            "data": {
                "sessionId": "LK123",
                "token": "tok_1",
                "paymentUrl": "https://pay.alad.et/LK123",
                "totalAmount": 250,
                "currency": "ETB",
            },
        },
    )
    alad = Alad("lk_test_key", transport=t)
    co = alad.create_checkout(amount=250, success_url="https://x/ok")
    assert co.order_id == "LK123"
    assert co.token == "tok_1"
    assert co.pay_url == "https://pay.alad.et/LK123"
    assert co.amount == 250
    assert co.currency == "ETB"
    assert t.method == "POST"
    assert t.headers["Authorization"] == "Bearer lk_test_key"


def test_verify_hits_v2():
    t = FakeTransport(200, {"valid": True, "status": "valid", "bank": "cbe", "data": {"amount": 100}})
    alad = Alad("lk_test_key", transport=t)
    r = alad.verify(bank="cbe", reference="FT123")
    assert r.valid is True
    assert r.status == "valid"
    assert r.bank == "cbe"
    assert "/api/v2/verify" in t.url
    assert "reference=FT123" in t.url


def test_api_error():
    t = FakeTransport(401, {"error": True, "msg": "invalid or missing API key"})
    alad = Alad("lk_test_key", transport=t)
    with pytest.raises(AladError) as exc:
        alad.list_institutions()
    assert exc.value.status_code == 401
    assert exc.value.message == "invalid or missing API key"


def test_webhook():
    event = parse_webhook('{"order_id":"LK1","status":"paid","amount":250}')
    assert event["order_id"] == "LK1"
    assert webhook_is_paid(event) is True
