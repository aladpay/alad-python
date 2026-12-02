from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def _str(m: dict[str, Any], *keys: str) -> str | None:
    for k in keys:
        v = m.get(k)
        if isinstance(v, str) and v:
            return v
    return None


def _num(m: dict[str, Any], *keys: str) -> float:
    for k in keys:
        v = m.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return float(v)
    return 0.0


@dataclass
class Checkout:
    """A hosted checkout session."""

    order_id: str
    token: str
    status: str
    amount: float
    currency: str
    payment_method: str | None
    payment_reference: str | None
    pay_url: str | None
    expires_at: str | None
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def is_paid(self) -> bool:
        return self.status in ("paid", "completed")

    @classmethod
    def from_dict(cls, m: dict[str, Any]) -> Checkout:
        return cls(
            order_id=_str(m, "order_id", "sessionId", "session_id") or "",
            token=_str(m, "token") or "",
            status=_str(m, "status") or "",
            amount=_num(m, "amount", "totalAmount", "total_amount"),
            currency=_str(m, "currency") or "",
            payment_method=_str(m, "payment_method"),
            payment_reference=_str(m, "payment_reference"),
            pay_url=_str(m, "pay_url", "paymentUrl", "payment_url"),
            expires_at=_str(m, "expires_at"),
            raw=m,
        )


@dataclass
class VerifyResult:
    """The outcome of a payment verification."""

    valid: bool
    status: str
    bank: str | None
    cached: bool
    data: dict[str, Any] | None
    error: str | None
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, m: dict[str, Any]) -> VerifyResult:
        return cls(
            valid=m.get("valid") is True,
            status=_str(m, "status") or "",
            bank=_str(m, "bank"),
            cached=m.get("cached") is True,
            data=m.get("data") if isinstance(m.get("data"), dict) else None,
            error=_str(m, "error"),
            raw=m,
        )
