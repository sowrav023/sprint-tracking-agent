"""Data sanitization utilities."""

import re
from typing import Any, Dict


def sanitize_dict(data: Dict[str, Any]) -> Dict[str, Any]:
    """Sanitize sensitive keys in a dictionary."""
    sensitive_keys = {"token", "password", "api_key", "secret", "authorization", "jira_token", "slack_token"}
    sanitized = {}

    for key, value in data.items():
        if key.lower() in sensitive_keys:
            sanitized[key] = "***"
        elif isinstance(value, dict):
            sanitized[key] = sanitize_dict(value)
        elif isinstance(value, list):
            sanitized[key] = [sanitize_dict(item) if isinstance(item, dict) else item for item in value]
        else:
            sanitized[key] = value

    return sanitized


def sanitize_data(data: str) -> str:
    """Sanitize sensitive information from string data."""
    patterns = [
        (r"token['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)", "token=***"),
        (r"password['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)", "password=***"),
        (r"api[_-]?key['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)", "api_key=***"),
        (r"authorization['\"]?\s*[:=]\s*['\"]?([^'\"}\s]+)", "authorization=***"),
        (r"Bearer\s+[^\s]+", "Bearer ***"),
        (r"xoxb-[^\s]+", "xoxb-***"),
        (r"xoxp-[^\s]+", "xoxp-***"),
    ]

    sanitized = data
    for pattern, replacement in patterns:
        sanitized = re.sub(pattern, replacement, sanitized, flags=re.IGNORECASE)

    return sanitized
