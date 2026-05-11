"""Message sanitization for Slack posting."""

import re
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.logger import get_logger

logger = get_logger(__name__)


class MessageSanitizer:
    """Sanitizes messages before posting to Slack."""

    # IMPORTANT:
    # Order matters here.
    # More specific auth patterns MUST come before generic token patterns.
    SENSITIVE_PATTERNS = [
        # Authorization headers
        (
            r"authorization['\"]?\s*[:=]\s*['\"]?(bearer|basic)?\s+[^\s,;]+",
            "authorization=***",
        ),

        # Bearer tokens
        (
            r"Bearer\s+[A-Za-z0-9\-\._~\+/=]+",
            "Bearer ***",
        ),

        # Generic credentials/secrets
        (
            r"token['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)",
            "token=***",
        ),
        (
            r"password['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)",
            "password=***",
        ),
        (
            r"api[_-]?key['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)",
            "api_key=***",
        ),
        (
            r"secret['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)",
            "secret=***",
        ),

        # Slack tokens
        (
            r"xox[baprs]-[A-Za-z0-9-]+",
            "***",
        ),
        (
            r"xoxo-[A-Za-z0-9-]+",
            "***",
        ),

        # Jira issue IDs
        (
            r"(JIRA|PROJ)-\d+",
            "[ISSUE]",
        ),

        # Slack user/channel IDs
        (
            r"\bU[A-Z0-9]{8}\b",
            "[USER_ID]",
        ),
        (
            r"\bC[A-Z0-9]{8}\b",
            "[CHANNEL_ID]",
        ),
    ]

    @staticmethod
    def sanitize_text(text: str) -> str:
        """Sanitize sensitive information from text."""
        if not text:
            return text

        sanitized = text

        for pattern, replacement in MessageSanitizer.SENSITIVE_PATTERNS:
            sanitized = re.sub(
                pattern,
                replacement,
                sanitized,
                flags=re.IGNORECASE,
            )

        return sanitized

    @staticmethod
    def sanitize_dict(data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize sensitive information from dictionary."""
        if not data:
            return data

        sensitive_keys = {
            "token",
            "password",
            "api_key",
            "secret",
            "authorization",
            "jira_token",
            "slack_token",
            "github_token",
            "confluence_token",
        }

        sanitized = {}

        for key, value in data.items():
            normalized_key = key.lower()

            if normalized_key in sensitive_keys:
                sanitized[key] = "***"

            elif isinstance(value, dict):
                sanitized[key] = MessageSanitizer.sanitize_dict(value)

            elif isinstance(value, list):
                sanitized[key] = [
                    MessageSanitizer.sanitize_dict(item)
                    if isinstance(item, dict)
                    else MessageSanitizer.sanitize_text(item)
                    if isinstance(item, str)
                    else item
                    for item in value
                ]

            elif isinstance(value, str):
                sanitized[key] = MessageSanitizer.sanitize_text(value)

            else:
                sanitized[key] = value

        return sanitized

    @staticmethod
    def sanitize_blocks(
        blocks: Optional[List[Dict]],
    ) -> Optional[List[Dict]]:
        """Sanitize Slack block kit blocks."""
        if not blocks:
            return blocks

        return [
            MessageSanitizer._sanitize_block(block)
            for block in blocks
        ]

    @staticmethod
    def _sanitize_block(block: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize a single Slack block."""
        sanitized = {}

        for key, value in block.items():

            if isinstance(value, dict):
                sanitized[key] = MessageSanitizer._sanitize_block(value)

            elif isinstance(value, list):
                sanitized[key] = [
                    MessageSanitizer._sanitize_block(item)
                    if isinstance(item, dict)
                    else MessageSanitizer.sanitize_text(item)
                    if isinstance(item, str)
                    else item
                    for item in value
                ]

            elif isinstance(value, str):
                sanitized[key] = MessageSanitizer.sanitize_text(value)

            else:
                sanitized[key] = value

        return sanitized

    @staticmethod
    def add_timestamp_and_attribution(
        blocks: Optional[List[Dict]],
        source: str = "Sprint Tracking Agent",
    ) -> Optional[List[Dict]]:
        """Add timestamp and source attribution to blocks."""
        if not blocks:
            return blocks

        blocks_copy = [block.copy() for block in blocks]

        blocks_copy.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": (
                            f"_Generated by {source} "
                            f"at {datetime.utcnow().isoformat()}_"
                        ),
                    }
                ],
            }
        )

        return blocks_copy

    @staticmethod
    def sanitize_message(
        text: Optional[str] = None,
        blocks: Optional[List[Dict]] = None,
        add_attribution: bool = True,
        source: str = "Sprint Tracking Agent",
    ) -> Dict[str, Any]:
        """Sanitize complete Slack message."""
        sanitized_text = (
            MessageSanitizer.sanitize_text(text)
            if text
            else None
        )

        sanitized_blocks = MessageSanitizer.sanitize_blocks(blocks)

        if add_attribution and sanitized_blocks:
            sanitized_blocks = (
                MessageSanitizer.add_timestamp_and_attribution(
                    sanitized_blocks,
                    source,
                )
            )

        return {
            "text": sanitized_text,
            "blocks": sanitized_blocks,
        }

    @staticmethod
    def validate_message_safety(
        text: Optional[str] = None,
        blocks: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """Validate that message doesn't contain sensitive data."""
        issues = []

        if text:
            for pattern, _ in MessageSanitizer.SENSITIVE_PATTERNS:
                if re.search(pattern, text, flags=re.IGNORECASE):
                    issues.append(
                        f"Sensitive pattern found in text: {pattern}"
                    )

        if blocks:
            blocks_text = str(blocks)

            for pattern, _ in MessageSanitizer.SENSITIVE_PATTERNS:
                if re.search(pattern, blocks_text, flags=re.IGNORECASE):
                    issues.append(
                        f"Sensitive pattern found in blocks: {pattern}"
                    )

        return {
            "is_safe": len(issues) == 0,
            "issues": issues,
        }