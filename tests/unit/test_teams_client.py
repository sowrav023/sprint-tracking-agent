
"""Unit tests for Microsoft Teams webhook client."""

import pytest
import responses

from unittest.mock import patch

from src.teams_integration.teams_client import (
    TeamsAPIError,
    TeamsClient,
    TeamsRateLimitError,
)


WEBHOOK_URL = (
    "https://example.webhook.office.com/webhook/test"
)


@pytest.fixture
def client():
    return TeamsClient(
        webhook_url=WEBHOOK_URL,
        timeout=5,
    )


def test_client_initialization(client):
    assert client.timeout == 5
    assert client.webhook_url == WEBHOOK_URL


@pytest.mark.parametrize(
    "url",
    [
        "",
        "invalid-url",
        "http://example.com/webhook",
    ],
)
def test_invalid_webhook_url_raises(url):
    with pytest.raises(ValueError):
        TeamsClient(webhook_url=url)


@responses.activate
def test_post_payload_success(client):
    responses.add(
        responses.POST,
        WEBHOOK_URL,
        status=200,
    )

    result = client.post_payload(
        {"text": "Sprint update"}
    )

    assert result["success"] is True
    assert result["status_code"] == 200


@responses.activate
def test_post_payload_http_400_raises(client):
    responses.add(
        responses.POST,
        WEBHOOK_URL,
        status=400,
    )

    with pytest.raises(TeamsAPIError):
        client.post_payload({"text": "Invalid"})


@responses.activate
def test_post_payload_retries_on_server_error(client):
    responses.add(
        responses.POST,
        WEBHOOK_URL,
        status=500,
    )
    responses.add(
        responses.POST,
        WEBHOOK_URL,
        status=200,
    )

    with patch(
        "src.teams_integration.teams_client.time.sleep"
    ):
        result = client.post_payload(
            {"text": "Retry test"}
        )

    assert result["success"] is True
    assert len(responses.calls) == 2


@responses.activate
def test_post_payload_rate_limit_exhausted(client):
    for _ in range(client.MAX_RETRIES + 1):
        responses.add(
            responses.POST,
            WEBHOOK_URL,
            status=429,
            headers={"Retry-After": "1"},
        )

    with patch(
        "src.teams_integration.teams_client.time.sleep"
    ):
        with pytest.raises(TeamsRateLimitError):
            client.post_payload(
                {"text": "Rate limit test"}
            )

    assert len(responses.calls) == client.MAX_RETRIES + 1


def test_send_adaptive_card_invalid_type(client):
    with pytest.raises(ValueError):
        client.send_adaptive_card(
            {"type": "InvalidCard"}
        )


@responses.activate
def test_send_adaptive_card_success(client):
    responses.add(
        responses.POST,
        WEBHOOK_URL,
        status=200,
    )

    card = {
        "type": "AdaptiveCard",
        "version": "1.4",
        "body": [
            {
                "type": "TextBlock",
                "text": "Sprint update",
            }
        ],
    }

    result = client.send_adaptive_card(card)

    assert result["success"] is True

    import json

    sent_payload = json.loads(
        responses.calls[0].request.body
    )

    assert sent_payload["type"] == "message"
    assert (
        sent_payload["attachments"][0]["content"]
        == card
    )


def test_empty_payload_raises(client):
    with pytest.raises(ValueError):
        client.post_payload({})
