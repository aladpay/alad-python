from __future__ import annotations

import json
from typing import Any

from .errors import AladError


def parse_webhook(body: str | bytes) -> dict[str, Any]:
    """Parse a webhook request body into a dict.

    Alad does not yet sign webhooks. Treat the payload as a notification and
    confirm the authoritative status with ``Alad.get_checkout`` before fulfilling.
    """
    if isinstance(body, bytes):
        body = body.decode("utf-8")
    try:
        data = json.loads(body)
    except json.JSONDecodeError as e:
        raise AladError(f"Invalid webhook body: {e}") from e
    if not isinstance(data, dict):
        raise AladError("Invalid webhook body: not a JSON object")
    return data


def webhook_is_paid(event: dict[str, Any]) -> bool:
    """Whether a parsed webhook event represents a completed payment."""
    return event.get("status") in ("paid", "completed")
