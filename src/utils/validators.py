"""Input validation utilities."""

import re
from typing import List


def validate_jira_url(url: str) -> bool:
    """Validate Jira URL format."""
    pattern = r"^https?://[a-zA-Z0-9-]+\.atlassian\.net/?$"
    return bool(re.match(pattern, url))


def validate_board_id(board_id: str) -> bool:
    """Validate Jira board ID format."""
    # Board IDs are typically uppercase alphanumeric
    pattern = r"^[A-Z0-9]+$"
    return bool(re.match(pattern, board_id))


def validate_board_ids(board_ids: List[str]) -> bool:
    """Validate list of board IDs."""
    return all(validate_board_id(board_id) for board_id in board_ids)


def validate_issue_key(issue_key: str) -> bool:
    """Validate Jira issue key format."""
    # Issue keys are typically BOARD-NUMBER
    pattern = r"^[A-Z0-9]+-\d+$"
    return bool(re.match(pattern, issue_key))


def validate_time_format(time_str: str) -> bool:
    """Validate time format HH:MM."""
    pattern = r"^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$"
    return bool(re.match(pattern, time_str))
