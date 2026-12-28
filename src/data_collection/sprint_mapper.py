
"""Convert Jira sprint and issue dictionaries into domain models."""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from src.logger import get_logger
from src.models import (
    Issue,
    IssuePriority,
    IssueStatus,
    IssueType,
    Sprint,
    SprintState,
)

logger = get_logger(__name__)


def _parse_datetime(value: Optional[str], field_name: str) -> datetime:
    """Parse Jira ISO datetime strings safely."""

    if not value:
        raise ValueError(f"Missing required Jira date: {field_name}")

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        # Keep timestamps timezone-aware and consistent.
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed

    except (ValueError, TypeError) as exc:
        raise ValueError(
            f"Invalid Jira date for {field_name}: {value}"
        ) from exc


def _parse_optional_datetime(value: Optional[str]) -> datetime:
    """Parse optional issue dates, falling back to current UTC."""

    if not value:
        return datetime.now(timezone.utc)

    try:
        return _parse_datetime(value, "issue date")
    except ValueError:
        logger.warning("Invalid optional Jira issue date")
        return datetime.now(timezone.utc)


def _map_status(value: Any) -> IssueStatus:
    """Map Jira workflow status to supported domain status."""

    if isinstance(value, IssueStatus):
        return value

    normalized = str(value or "").strip()

    try:
        return IssueStatus(normalized)
    except ValueError:
        logger.warning(
            "Unknown Jira issue status; defaulting to TODO",
            jira_status=normalized,
        )
        return IssueStatus.TODO


def _map_priority(value: Any) -> IssuePriority:
    """Map Jira priority to supported domain priority."""

    if isinstance(value, IssuePriority):
        return value

    try:
        return IssuePriority(str(value or "Medium"))
    except ValueError:
        logger.warning(
            "Unknown Jira priority; defaulting to MEDIUM",
            jira_priority=str(value),
        )
        return IssuePriority.MEDIUM


def _map_issue_type(value: Any) -> IssueType:
    """Map Jira issue type to supported domain issue type."""

    if isinstance(value, IssueType):
        return value

    normalized = str(value or "Task").strip()

    # Map Jira Feature to the domain Story type.
    if normalized.lower() == "feature":
        return IssueType.STORY

    try:
        return IssueType(normalized)
    except ValueError:
        logger.warning(
            "Unsupported Jira issue type; defaulting to TASK",
            jira_issue_type=normalized,
        )
        return IssueType.TASK


def map_jira_issue(
    data: Dict[str, Any],
    sprint_id: str,
) -> Issue:
    """Convert one normalized Jira issue dictionary into an Issue."""

    assignee = data.get("assignee")

    if not assignee or str(assignee).strip().lower() in {
        "unassigned",
        "none",
        "null",
    }:
        assignee = None

    story_points = data.get("story_points") or 0

    try:
        story_points = int(float(story_points))
    except (ValueError, TypeError):
        story_points = 0

    created = _parse_optional_datetime(data.get("created"))
    updated = _parse_optional_datetime(data.get("updated"))

    return Issue(
        key=str(data.get("key") or ""),
        id=str(data.get("key") or ""),
        summary=str(data.get("summary") or ""),
        status=_map_status(data.get("status")),
        priority=_map_priority(data.get("priority")),
        issue_type=_map_issue_type(data.get("issue_type")),
        assignee=assignee,
        sprint_id=str(sprint_id),
        story_points=story_points,
        labels=data.get("labels") or [],
        created_date=created,
        updated_date=updated,
        status_changed_date=updated,
    )


def map_jira_sprint(
    sprint_data: Dict[str, Any],
    board_id: str,
    issue_data: Optional[list] = None,
) -> Sprint:
    """Convert Jira sprint metadata and issues into a Sprint model."""

    if not sprint_data:
        raise ValueError("Jira sprint data cannot be empty")

    sprint_id = str(sprint_data.get("id") or "")

    if not sprint_id:
        raise ValueError("Jira sprint ID is missing")

    start_date = _parse_datetime(
        sprint_data.get("startDate"),
        "startDate",
    )

    end_date = _parse_datetime(
        sprint_data.get("endDate"),
        "endDate",
    )

    issues = [
        map_jira_issue(issue, sprint_id)
        for issue in (issue_data or [])
    ]

    return Sprint(
        id=sprint_id,
        name=str(sprint_data.get("name") or f"Sprint {sprint_id}"),
        board_id=str(board_id),
        start_date=start_date,
        end_date=end_date,
        state=SprintState(
            str(sprint_data.get("state") or "ACTIVE")
        ),
        goal=sprint_data.get("goal"),
        issues=issues,
    )
