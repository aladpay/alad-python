from __future__ import annotations

from typing import Any


class AladError(Exception):
    """Raised for API errors (non-2xx responses) and transport failures."""

    def __init__(self, message: str, status_code: int = 0, body: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.body = body or {}

    def __str__(self) -> str:
        if self.status_code:
            return f"AladError({self.status_code}): {self.message}"
        return f"AladError: {self.message}"
