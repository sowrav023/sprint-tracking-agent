
"""Microsoft Teams Workflows webhook client."""

from __future__ import annotations

import time
from typing import Any, Dict
from urllib.parse import urlparse

import requests

from src.logger import get_logger

logger = get_logger(__name__)


class TeamsAPIError(Exception):
    """Base Teams API exception."""


class TeamsRateLimitError(TeamsAPIError):
    """Raised when Teams webhook rate limit is reached."""

    def __init__(self, retry_after: int = 1):
        self.retry_after = retry_after
        super().__init__(
            f"Teams rate limit reached; retry after {retry_after}s"
        )


class TeamsClient:
    """Client for Microsoft Teams Workflows webhooks."""

    DEFAULT_TIMEOUT = 30
    MAX_RETRIES = 2
    INITIAL_DELAY = 1
    MAX_DELAY = 4

    def __init__(
        self,
        webhook_url: str,
        timeout: int = DEFAULT_TIMEOUT,
    ):
        if not isinstance(webhook_url, str) or not webhook_url.strip():
            raise ValueError("Teams webhook URL is required")

        parsed_url = urlparse(webhook_url.strip())

        if parsed_url.scheme != "https" or not parsed_url.netloc:
            raise ValueError("Teams webhook URL must use HTTPS")

        self.webhook_url = webhook_url.strip()
        self.timeout = timeout

        logger.info("Initialized Teams webhook client")

    def post_payload(
        self,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Send a JSON payload to the Teams workflow."""

        if not isinstance(payload, dict) or not payload:
            raise ValueError("Payload must be a non-empty dictionary")

        delay = self.INITIAL_DELAY

        for attempt in range(self.MAX_RETRIES + 1):
            try:
                response = requests.post(
                    self.webhook_url,
                    json=payload,
                    headers={
                        "Content-Type": "application/json",
                    },
                    timeout=self.timeout,
                )

                if response.status_code == 429:
                    retry_after = response.headers.get(
                        "Retry-After",
                        "1",
                    )

                    try:
                        retry_after = max(1, int(retry_after))
                    except (TypeError, ValueError):
                        retry_after = 1

                    if attempt >= self.MAX_RETRIES:
                        raise TeamsRateLimitError(retry_after)

                    logger.warning(
                        "Teams webhook rate limited; retrying",
                        attempt=attempt + 1,
                    )

                    time.sleep(retry_after)
                    continue

                if response.status_code >= 500:
                    if attempt >= self.MAX_RETRIES:
                        raise TeamsAPIError(
                            f"Teams server error: HTTP {response.status_code}"
                        )

                    logger.warning(
                        "Teams server error; retrying",
                        attempt=attempt + 1,
                        status_code=response.status_code,
                    )

                    time.sleep(delay)
                    delay = min(delay * 2, self.MAX_DELAY)
                    continue

                if not 200 <= response.status_code < 300:
                    raise TeamsAPIError(
                        f"Teams webhook rejected request: HTTP {response.status_code}"
                    )

                return {
                    "success": True,
                    "status_code": response.status_code,
                }

            except TeamsRateLimitError:
                raise

            except TeamsAPIError:
                raise

            except requests.RequestException as exc:
                # Avoid exposing the secret webhook URL in exception text.
                raise TeamsAPIError(
                    f"Teams webhook request failed: {type(exc).__name__}"
                ) from None

        raise TeamsAPIError("Teams webhook request failed after retries")

    def send_adaptive_card(
        self,
        card: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Send an Adaptive Card through a Teams workflow."""

        if not isinstance(card, dict):
            raise ValueError("Adaptive Card must be a dictionary")

        if card.get("type") != "AdaptiveCard":
            raise ValueError("Card type must be AdaptiveCard")

        payload = {
            "type": "message",
            "attachments": [
                {
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "contentUrl": None,
                    "content": card,
                }
            ],
        }

        return self.post_payload(payload)
