"""Sprint state manager for persistence and tracking."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from src.logger import get_logger
from src.models import Sprint, SprintHealth

logger = get_logger(__name__)


class SprintStateManager:
    """Manages sprint state persistence and tracking."""

    STATE_VERSION = "1.0"

    def __init__(self, state_storage_path: str):
        """Initialize state manager."""
        self.state_storage_path = Path(state_storage_path)
        self.state_storage_path.mkdir(parents=True, exist_ok=True)

    def _get_state_file(self, sprint_id: Union[str, int], board_id: Union[str, int]) -> Path:
        """Get state file path for a sprint."""
        return self.state_storage_path / f"{board_id}_{sprint_id}_state.json"

    @staticmethod
    def _enum_name(value: Any) -> Any:
        """Return enum name if enum, else raw value."""
        return value.name if hasattr(value, "name") else value

    @staticmethod
    def _enum_value(value: Any) -> Any:
        """Return enum value if enum, else raw value."""
        return value.value if hasattr(value, "value") else value

    @staticmethod
    def _dt(value: Any) -> Optional[str]:
        """Safely serialize datetime."""
        return value.isoformat() if value else None

    def save_sprint_state(
        self,
        sprint: Sprint,
        board_id: str,
        health: Optional[SprintHealth] = None,
    ) -> None:
        """Save sprint state to storage."""
        try:
            state_file = self._get_state_file(sprint.id, board_id)

            existing_state = self._load_state_file(state_file) if state_file.exists() else {}
            health_history = existing_state.get("health_history", [])
            state_changes = existing_state.get("state_changes", [])

            if health:
                health_history.append(
                    {
                        "timestamp": datetime.utcnow().isoformat(),
                        "health_score": health.health_score,
                        "classification": health.classification,
                        "completion_percentage": health.completion_percentage,
                    }
                )

            state = {
                "version": self.STATE_VERSION,
                "timestamp": datetime.utcnow().isoformat(),
                "sprint_id": sprint.id,
                "board_id": board_id,
                "sprint_name": sprint.name,
                "sprint_state": self._enum_name(sprint.state),
                "start_date": self._dt(sprint.start_date),
                "end_date": self._dt(sprint.end_date),
                "goal": getattr(sprint, "goal", None),
                "issues": [
                    {
                        "key": issue.key,
                        "summary": issue.summary,
                        "status": self._enum_value(issue.status),
                        "assignee": issue.assignee,
                        "story_points": issue.story_points,
                        "issue_type": self._enum_value(issue.issue_type),
                        "priority": self._enum_value(getattr(issue, "priority", None)),
                        "labels": getattr(issue, "labels", []),
                        "created_date": self._dt(getattr(issue, "created_date", None)),
                        "updated_date": self._dt(getattr(issue, "updated_date", None)),
                        "status_changed_date": self._dt(getattr(issue, "status_changed_date", None)),
                        "blocked_reason": getattr(issue, "blocked_reason", None),
                    }
                    for issue in getattr(sprint, "issues", [])
                ],
                "health_history": health_history[-100:],
                "state_changes": state_changes,
            }

            temp_file = state_file.with_suffix(".tmp")
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2)

            temp_file.replace(state_file)

            logger.info(
                "Saved sprint state",
                sprint_id=sprint.id,
                board_id=board_id,
                issues_count=len(getattr(sprint, "issues", [])),
            )

        except Exception as e:
            logger.error(
                "Failed to save sprint state",
                sprint_id=getattr(sprint, "id", "unknown"),
                board_id=board_id,
                error=str(e),
            )
            raise

    def load_sprint_state(
        self, sprint_id: Union[str, int], board_id: Union[str, int]
    ) -> Optional[Dict[str, Any]]:
        """Load sprint state from storage."""
        try:
            state_file = self._get_state_file(sprint_id, board_id)

            if not state_file.exists():
                logger.info("No saved state found", sprint_id=sprint_id, board_id=board_id)
                return None

            state = self._load_state_file(state_file)

            if not self._validate_state(state):
                logger.warning("Invalid state file, reinitializing", sprint_id=sprint_id, board_id=board_id)
                return None

            logger.info(
                "Loaded sprint state",
                sprint_id=sprint_id,
                board_id=board_id,
                issues_count=len(state.get("issues", [])),
            )
            return state

        except Exception as e:
            logger.error(
                "Failed to load sprint state",
                sprint_id=sprint_id,
                board_id=board_id,
                error=str(e),
            )
            return None

    def _load_state_file(self, state_file: Path) -> Dict[str, Any]:
        """Load state file from disk."""
        with open(state_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _validate_state(self, state: Dict[str, Any]) -> bool:
        """Validate state structure."""
        required_fields = [
            "version",
            "timestamp",
            "sprint_id",
            "board_id",
            "sprint_name",
            "sprint_state",
            "start_date",
            "end_date",
            "issues",
        ]

        for field in required_fields:
            if field not in state:
                logger.warning("Missing required field in state", field=field)
                return False

        version = state.get("version")
        if not version or str(version).split(".")[0] != self.STATE_VERSION.split(".")[0]:
            logger.warning("State version mismatch", version=version)
            return False

        try:
            datetime.fromisoformat(state.get("timestamp", ""))
        except (ValueError, TypeError):
            logger.warning("Invalid timestamp in state")
            return False

        if not isinstance(state.get("issues"), list):
            logger.warning("Issues is not a list")
            return False

        return True

    def record_state_change(
        self,
        sprint_id: Union[str, int],
        board_id: Union[str, int],
        change_type: str,
        details: Dict[str, Any],
    ) -> None:
        """Record a state change event."""
        try:
            state_file = self._get_state_file(sprint_id, board_id)
            state = self._load_state_file(state_file) if state_file.exists() else {}

            state_changes = state.get("state_changes", [])
            state_changes.append(
                {
                    "timestamp": datetime.utcnow().isoformat(),
                    "change_type": change_type,
                    "details": details,
                }
            )

            state["state_changes"] = state_changes[-1000:]

            temp_file = state_file.with_suffix(".tmp")
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2)
            temp_file.replace(state_file)

        except Exception as e:
            logger.error(
                "Failed to record state change",
                sprint_id=sprint_id,
                board_id=board_id,
                error=str(e),
            )

    def get_state_history(
        self,
        sprint_id: Union[str, int],
        board_id: Union[str, int],
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Get health history for a sprint."""
        try:
            state_file = self._get_state_file(sprint_id, board_id)
            if not state_file.exists():
                return []

            state = self._load_state_file(state_file)
            history = state.get("health_history", [])

            if not limit or len(history) <= limit:
                return history

            if limit == 1:
                return [history[0]]

            if limit == 2:
                return [history[0], history[-1]]

            step = (len(history) - 1) / (limit - 1)
            sampled = [history[round(i * step)] for i in range(limit)]

            return sampled

        except Exception as e:
            logger.error(
                "Failed to get state history",
                sprint_id=sprint_id,
                board_id=board_id,
                error=str(e),
            )
            return []

    def get_state_changes(
        self,
        sprint_id: Union[str, int],
        board_id: Union[str, int],
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Get state changes for a sprint."""
        try:
            state_file = self._get_state_file(sprint_id, board_id)
            if not state_file.exists():
                return []

            state = self._load_state_file(state_file)
            changes = state.get("state_changes", [])

            return changes[-limit:]

        except Exception as e:
            logger.error(
                "Failed to get state changes",
                sprint_id=sprint_id,
                board_id=board_id,
                error=str(e),
            )
            return []

    def delete_sprint_state(self, sprint_id: Union[str, int], board_id: Union[str, int]) -> None:
        """Delete sprint state file."""
        try:
            state_file = self._get_state_file(sprint_id, board_id)
            if state_file.exists():
                state_file.unlink()
        except Exception as e:
            logger.error(
                "Failed to delete sprint state",
                sprint_id=sprint_id,
                board_id=board_id,
                error=str(e),
            )

    def list_sprint_states(self, board_id: Optional[str] = None) -> List[Dict[str, str]]:
        """List all saved sprint states."""
        try:
            states = []

            for state_file in self.state_storage_path.glob("*_state.json"):
                try:
                    state = self._load_state_file(state_file)
                    file_board_id = state.get("board_id")

                    if board_id and file_board_id != board_id:
                        continue

                    states.append(
                        {
                            "sprint_id": state.get("sprint_id"),
                            "board_id": file_board_id,
                            "sprint_name": state.get("sprint_name"),
                            "timestamp": state.get("timestamp"),
                        }
                    )
                except Exception:
                    continue

            return states

        except Exception as e:
            logger.error("Failed to list sprint states", error=str(e))
            return []

    def save_alert(self, alert: "Alert") -> None:
        """Save alert to audit trail."""
        try:
            audit_path = self.state_storage_path.parent / "audit"
            audit_path.mkdir(parents=True, exist_ok=True)

            alert_file = audit_path / f"{alert.sprint_id}_alerts.json"

            alerts = []
            if alert_file.exists():
                with open(alert_file, "r", encoding="utf-8") as f:
                    alerts = json.load(f)

            alerts.append(
                {
                    "alert_id": alert.alert_id,
                    "sprint_id": alert.sprint_id,
                    "board_id": alert.board_id,
                    "alert_type": self._enum_value(alert.alert_type),
                    "severity": self._enum_value(alert.severity),
                    "timestamp": alert.timestamp.isoformat(),
                    "issue_key": alert.issue_key,
                    "message": alert.message,
                    "recommended_action": alert.recommended_action,
                    "owner": alert.owner,
                    "affected_issues": alert.affected_issues,
                    "context": alert.context,
                    "resolved": alert.resolved,
                    "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
                }
            )

            temp_file = alert_file.with_suffix(".tmp")
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(alerts[-1000:], f, indent=2)

            temp_file.replace(alert_file)

        except Exception as e:
            logger.error("Failed to save alert", sprint_id=alert.sprint_id, error=str(e))

    def get_recent_alerts(self, sprint_id: str, hours: int = 4) -> List["Alert"]:
        """Get recent alerts for a sprint."""
        try:
            from src.models import Alert, AlertSeverity, AlertType

            audit_path = self.state_storage_path.parent / "audit"
            alert_file = audit_path / f"{sprint_id}_alerts.json"

            if not alert_file.exists():
                return []

            with open(alert_file, "r", encoding="utf-8") as f:
                alert_data = json.load(f)

            cutoff_time = datetime.utcnow() - timedelta(hours=hours)
            recent_alerts = []

            for data in alert_data:
                try:
                    alert_time = datetime.fromisoformat(data["timestamp"])
                    if alert_time >= cutoff_time:
                        recent_alerts.append(
                            Alert(
                                alert_id=data["alert_id"],
                                sprint_id=data["sprint_id"],
                                board_id=data["board_id"],
                                alert_type=AlertType(data["alert_type"]),
                                severity=AlertSeverity(data["severity"]),
                                timestamp=alert_time,
                                issue_key=data.get("issue_key"),
                                message=data["message"],
                                recommended_action=data["recommended_action"],
                                owner=data.get("owner"),
                                affected_issues=data.get("affected_issues", []),
                                context=data.get("context", {}),
                                resolved=data.get("resolved", False),
                                resolved_at=datetime.fromisoformat(data["resolved_at"])
                                if data.get("resolved_at")
                                else None,
                            )
                        )
                except Exception:
                    continue

            return recent_alerts

        except Exception as e:
            logger.error("Failed to get recent alerts", sprint_id=sprint_id, error=str(e))
            return []