from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from typing import Any

from .errors import AladError
from .models import Checkout, VerifyResult

DEFAULT_BASE_URL = "https://api.alad.et"
VERSION = "0.1.0"

# A transport is (method, url, headers, body) -> (status_code, text). Injected
# in tests; the default uses urllib.
Transport = Callable[[str, str, "dict[str, str]", str | None], "tuple[int, str]"]


def _urllib_transport(timeout: float) -> Transport:
    def transport(method: str, url: str, headers: dict[str, str], body: str | None) -> tuple[int, str]:
        data = body.encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)  # noqa: S310
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (trusted base URL)
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8")
        except urllib.error.URLError as e:  # pragma: no cover - network dependent
            raise AladError(f"Network error: {e.reason}") from e

    return transport


def _first_str(m: dict[str, Any], *keys: str) -> str | None:
    for k in keys:
        v = m.get(k)
        if isinstance(v, str) and v:
            return v
    return None


def _object(m: dict[str, Any], *keys: str) -> dict[str, Any]:
    for k in keys:
        v = m.get(k)
        if isinstance(v, dict):
            return v
    return {}


class Alad:
    """Client for the Alad payments API.

    >>> alad = Alad("lk_live_...")
    >>> checkout = alad.create_checkout(amount=250, success_url="https://shop/ok")
    >>> checkout.pay_url
    """

    def __init__(
        self,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        transport: Transport | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("api_key is required")
        if not base_url.startswith(("https://", "http://")):
            raise ValueError("base_url must be an http(s) URL")
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._transport = transport or _urllib_transport(timeout)

    def _request(
        self,
        method: str,
        path: str,
        query: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = self._base_url + path
        if query:
            clean = {k: v for k, v in query.items() if v is not None and v != ""}
            if clean:
                url += "?" + urllib.parse.urlencode({k: str(v) for k, v in clean.items()})

        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
            "User-Agent": f"alad-python/{VERSION}",
        }
        payload = None
        if body is not None:
            headers["Content-Type"] = "application/json"
            payload = json.dumps({k: v for k, v in body.items() if v is not None})

        status, text = self._transport(method, url, headers, payload)

        decoded: dict[str, Any] = {}
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    decoded = parsed
            except json.JSONDecodeError:
                decoded = {}

        if not 200 <= status < 300:
            msg = _first_str(decoded, "msg", "error", "message") or f"HTTP {status}"
            raise AladError(msg, status_code=status, body=decoded)
        return decoded

    def create_checkout(
        self,
        *,
        amount: float | None = None,
        success_url: str | None = None,
        failure_url: str | None = None,
        cancel_url: str | None = None,
        callback_url: str | None = None,
        nonce: str | None = None,
        expires_minutes: int | None = None,
        name: str | None = None,
        phone: str | None = None,
        email: str | None = None,
        items: list[dict[str, Any]] | None = None,
        metadata: dict[str, Any] | None = None,
        settlement_accounts: list[dict[str, Any]] | None = None,
    ) -> Checkout:
        """Create a hosted checkout session. Direct the payer to ``pay_url``."""
        body = {
            "amount": amount,
            "success_url": success_url,
            "failure_url": failure_url,
            "cancel_url": cancel_url,
            "callback_url": callback_url,
            "nonce": nonce,
            "expires_minutes": expires_minutes,
            "name": name,
            "phone": phone,
            "email": email,
            "items": items,
            "metadata": metadata,
            "settlement_accounts": settlement_accounts,
        }
        env = self._request("POST", "/api/v1/checkout/session", body=body)
        data = dict(_object(env, "data"))
        for k in ("order_id", "pay_url"):
            if k not in data and k in env:
                data[k] = env[k]
        return Checkout.from_dict(data)

    def get_checkout(self, token: str) -> Checkout:
        """Fetch a checkout session by its public token or order id."""
        env = self._request("GET", f"/api/v1/checkouts/{urllib.parse.quote(token)}")
        return Checkout.from_dict(_object(env, "checkout", "data"))

    def cancel_checkout(self, token: str) -> Checkout:
        """Cancel an open checkout session."""
        env = self._request("POST", f"/api/v1/checkouts/{urllib.parse.quote(token)}/cancel")
        return Checkout.from_dict(_object(env, "checkout", "data"))

    def confirm_checkout(
        self,
        token: str,
        *,
        payment_method: str | None = None,
        payment_reference: str | None = None,
        phone: str | None = None,
        account_number: str | None = None,
    ) -> Checkout:
        """Submit a payment reference against a session."""
        body = {
            "payment_method": payment_method,
            "payment_reference": payment_reference,
            "phone": phone,
            "account_number": account_number,
        }
        env = self._request("POST", f"/api/v1/checkouts/{urllib.parse.quote(token)}/confirm", body=body)
        return Checkout.from_dict(_object(env, "checkout", "data"))

    def verify(
        self,
        *,
        url: str | None = None,
        bank: str | None = None,
        reference: str | None = None,
        phone: str | None = None,
        account_number: str | None = None,
        settlement_account: str | None = None,
        expected_amount: float | None = None,
    ) -> VerifyResult:
        """Verify a payment at the source. Provide a receipt url, or bank + reference."""
        query = {
            "url": url,
            "bank": bank,
            "reference": reference,
            "phone": phone,
            "account_number": account_number,
            "settlement_account": settlement_account,
            "expected_amount": expected_amount,
        }
        return VerifyResult.from_dict(self._request("GET", "/api/v2/verify", query=query))

    def list_institutions(self) -> list[dict[str, Any]]:
        """List supported banks and wallets."""
        env = self._request("GET", "/api/v1/institutions")
        data = env.get("data")
        return data if isinstance(data, list) else []

    def list_plans(self) -> list[dict[str, Any]]:
        """List public pricing plans."""
        env = self._request("GET", "/api/v1/plans")
        data = env.get("data")
        return data if isinstance(data, list) else []

    def get_status(self) -> dict[str, Any]:
        """Current platform status."""
        return self._request("GET", "/api/v1/status")
