"""Sprint health calculation utilities."""

from __future__ import annotations

from typing import Optional

from src.models import SprintHealth


class HealthCalculator:
    """Calculate sprint health metrics."""

    GREEN_THRESHOLD = 80
    YELLOW_THRESHOLD = 65

    def __init__(
        self,
        historical_velocity: Optional[float] = 0.0,
        green_threshold: int = GREEN_THRESHOLD,
        yellow_threshold: int = YELLOW_THRESHOLD,
    ):
        """Initialize calculator."""

        self.historical_velocity = float(historical_velocity or 0.0)

        self.green_threshold = green_threshold
        self.yellow_threshold = yellow_threshold

    def _safe_count(
        self,
        value,
    ) -> int:
        """Safely count items."""

        if value is None:
            return 0

        if isinstance(value, int):
            return value

        try:
            return len(value)
        except TypeError:
            return 0

    def _classify_health(
        self,
        score: int,
    ) -> str:
        """Classify sprint health."""

        if score >= self.green_threshold:
            return "Green"

        if score >= self.yellow_threshold:
            return "Yellow"

        return "Red"

    def _calculate_completion_percentage(
        self,
        sprint,
    ) -> float:
        """Calculate completion percentage."""

        completion = getattr(
            sprint,
            "completion_percentage",
            None,
        )

        if completion is not None:
            if callable(completion):
                completion = completion()

            return float(completion)

        issues = getattr(
            sprint,
            "issues",
            [],
        )

        if not issues:
            return 0.0

        total = len(issues)
        completed = 0

        for issue in issues:
            status = getattr(
                issue,
                "status",
                "",
            )

            status = str(
                getattr(
                    status,
                    "value",
                    status,
                )
            ).lower()

            if status in (
                "done",
                "closed",
                "resolved",
            ):
                completed += 1

        return (completed / total) * 100

    def _calculate_velocity_trend(
        self,
        sprint,
    ) -> float:
        """Calculate velocity trend."""

        current_velocity = None

        for field in (
            "completed_story_points",
            "completed_points",
            "story_points_completed",
            "velocity",
            "completed_issues",
        ):
            value = getattr(
                sprint,
                field,
                None,
            )

            if value is not None:
                if callable(value):
                    value = value()

                current_velocity = value
                break

        current_velocity = float(current_velocity or 0)

        historical = float(self.historical_velocity or 0)

        if historical <= 0:
            return 0.0

        trend = ((current_velocity - historical) / historical) * 100

        return round(
            trend,
            2,
        )

    def _calculate_workload_balance(
        self,
        workloads,
    ) -> float:
        """Calculate workload balance."""

        # Support Sprint object directly
        if hasattr(workloads, "issues"):
            issues = getattr(
                workloads,
                "issues",
                [],
            )

            assignee_totals = {}

            for issue in issues:
                assignee = getattr(
                    issue,
                    "assignee",
                    None,
                )

                if not assignee:
                    continue

                story_points = getattr(
                    issue,
                    "story_points",
                    1,
                ) or 1

                assignee_totals.setdefault(
                    assignee,
                    0,
                )

                assignee_totals[assignee] += story_points

            values = list(assignee_totals.values())

        else:
            if not workloads:
                return 1.0

            values = []

            for item in workloads:

                # numeric workloads
                if isinstance(item, (int, float)):
                    values.append(float(item))
                    continue

                # dict workloads
                if isinstance(item, dict):
                    extracted = None

                    for key in (
                        "assigned_issues",
                        "points",
                        "story_points",
                        "workload",
                    ):
                        value = item.get(key)

                        if isinstance(value, (int, float)):
                            extracted = float(value)
                            break

                        if hasattr(value, "__len__") and not isinstance(
                            value,
                            (str, bytes),
                        ):
                            try:
                                extracted = float(len(value))
                                break
                            except TypeError:
                                pass

                    if extracted is not None:
                        values.append(extracted)

                    continue

                # generic collections
                try:
                    values.append(float(len(item)))
                    continue
                except TypeError:
                    pass

                # object workloads
                extracted = None

                for attr in (
                    "assigned_issues",
                    "points",
                    "story_points",
                    "workload",
                ):
                    value = getattr(
                        item,
                        attr,
                        None,
                    )

                    if isinstance(value, (int, float)):
                        extracted = float(value)
                        break

                    if hasattr(value, "__len__") and not isinstance(
                        value,
                        (str, bytes),
                    ):
                        try:
                            extracted = float(len(value))
                            break
                        except TypeError:
                            pass

                if extracted is not None:
                    values.append(extracted)

        if len(values) < 2:
            return 1.0

        maximum = max(values)
        minimum = min(values)

        if maximum == minimum:
            return 1.0

        if maximum <= 0:
            return 0.0

        balance = minimum / maximum

        return round(balance, 2)

    def _calculate_spillover_risk(
        self,
        completion_pct: float,
        velocity_trend: float = 0.0,
        days_remaining: int = 0,
    ) -> str:
        """Calculate spillover risk."""

        adjusted = completion_pct + (velocity_trend * 0.2)

        if days_remaining <= 2:
            adjusted -= 10

        if adjusted >= 75:
            return "Low"

        if adjusted >= 45:
            return "Medium"

        return "High"

    def _calculate_completion_probability(
        self,
        completion_pct: float,
        velocity_trend: float = 0.0,
        days_remaining: int = 0,
    ) -> float:
        """Calculate completion probability."""

        probability = completion_pct + (velocity_trend * 0.2)

        if days_remaining <= 2:
            probability -= 10

        return max(
            0.0,
            min(100.0, probability),
        )

    def calculate_health_score(
        self,
        sprint,
    ) -> int:
        """Calculate overall health score."""

        completion = int(self._calculate_completion_percentage(sprint))

        blocked_raw = getattr(
            sprint,
            "blocked_issues",
            None,
        )

        if blocked_raw is None:
            blocked_raw = getattr(
                sprint,
                "blocked_issue_count",
                None,
            )

        if blocked_raw is None:
            blocked_raw = getattr(
                sprint,
                "blocked_count",
                [],
            )

        blocked_count = self._safe_count(blocked_raw)

        # fallback detection from issue statuses
        if blocked_count == 0:
            issues = getattr(
                sprint,
                "issues",
                [],
            )

            for issue in issues:
                status = str(
                    getattr(
                        getattr(issue, "status", ""),
                        "value",
                        getattr(issue, "status", ""),
                    )
                ).lower()

                if "block" in status:
                    blocked_count += 1

        score = completion - (blocked_count * 30)

        return max(
            0,
            min(100, score),
        )

    def calculate_health(
        self,
        sprint,
    ) -> SprintHealth:
        """Calculate sprint health."""

        completion_pct = self._calculate_completion_percentage(sprint)

        velocity_trend = self._calculate_velocity_trend(sprint)

        workload_balance = self._calculate_workload_balance(sprint)

        days_remaining = getattr(
            sprint,
            "days_remaining",
            0,
        )

        if callable(days_remaining):
            days_remaining = days_remaining()

        score = self.calculate_health_score(sprint)

        classification = self._classify_health(score)

        spillover_risk = self._calculate_spillover_risk(
            completion_pct=completion_pct,
            velocity_trend=velocity_trend,
            days_remaining=days_remaining,
        )

        completion_probability = self._calculate_completion_probability(
            completion_pct=completion_pct,
            velocity_trend=velocity_trend,
            days_remaining=days_remaining,
        )

        blocked_raw = getattr(
            sprint,
            "blocked_issues",
            None,
        )

        if blocked_raw is None:
            blocked_raw = getattr(
                sprint,
                "blocked_issue_count",
                None,
            )

        if blocked_raw is None:
            blocked_raw = getattr(
                sprint,
                "blocked_count",
                [],
            )

        blocked_count = self._safe_count(blocked_raw)

        # fallback detection from issue statuses
        if blocked_count == 0:
            issues = getattr(
                sprint,
                "issues",
                [],
            )

            for issue in issues:
                status = str(
                    getattr(
                        getattr(issue, "status", ""),
                        "value",
                        getattr(issue, "status", ""),
                    )
                ).lower()

                if "block" in status:
                    blocked_count += 1

        stagnant_count = self._safe_count(
            getattr(
                sprint,
                "stagnant_issues",
                [],
            )
        )

        overdue_count = self._safe_count(
            getattr(
                sprint,
                "overdue_issues",
                [],
            )
        )

        unassigned_count = self._safe_count(
            getattr(
                sprint,
                "unassigned_issues",
                [],
            )
        )

        risk_count = self._safe_count(
            getattr(
                sprint,
                "risk_issues",
                [],
            )
        )

        return SprintHealth(
            sprint_id=str(
                getattr(
                    sprint,
                    "id",
                    "",
                )
            ),
            board_id=str(
                getattr(
                    sprint,
                    "board_id",
                    "",
                )
            ),
            health_score=int(score),
            completion_percentage=float(completion_pct),
            classification=classification,
            velocity_trend=float(velocity_trend),
            blocked_issues_count=int(blocked_count),
            stagnant_issues_count=max(
                int(stagnant_count),
                int(risk_count),
            ),
            overdue_issues_count=int(overdue_count),
            unassigned_issues_count=int(unassigned_count),
            team_workload_balance=float(workload_balance),
            scope_creep_percentage=0.0,
            spillover_risk=spillover_risk,
            completion_probability=float(completion_probability),
        )

    def get_health_summary(
        self,
        metrics: SprintHealth,
    ) -> str:
        """Generate health summary."""

        return (
            f"Sprint Health: "
            f"{metrics.classification} "
            f"(Score: {metrics.health_score})"
        )