"""Tests for sprint state manager."""

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.models import Issue, IssueStatus, Sprint, SprintHealth, SprintState
from src.state_manager.sprint_state_manager import SprintStateManager


class TestSprintStateManagerInitialization:
    """Test state manager initialization."""

    def test_state_manager_creation(self, tmp_path):
        """Test creating a state manager."""
        manager = SprintStateManager(str(tmp_path / "state"))
        assert manager.state_storage_path.exists()

    def test_state_manager_creates_directory(self, tmp_path):
        """Test that state manager creates storage directory."""
        state_path = tmp_path / "state" / "nested" / "path"
        manager = SprintStateManager(str(state_path))
        assert state_path.exists()


class TestSprintStatePersistence:
    """Test sprint state persistence."""

    def test_save_sprint_state(self, tmp_path):
        """Test saving sprint state."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        manager.save_sprint_state(sprint, "TEST")

        # Verify file was created
        state_file = tmp_path / "TEST_1_state.json"
        assert state_file.exists()

    def test_save_sprint_state_with_issues(self, tmp_path):
        """Test saving sprint state with issues."""
        manager = SprintStateManager(str(tmp_path))

        issue = Issue(
            key="TEST-1",
            summary="Test issue",
            status=IssueStatus.IN_PROGRESS,
            assignee="john",
            story_points=5,
            issue_type="Story",
            created_date=datetime.utcnow(),
            updated_date=datetime.utcnow(),
            status_changed_date=datetime.utcnow(),
        )

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
            issues=[issue],
        )

        manager.save_sprint_state(sprint, "TEST")

        # Load and verify
        state_file = tmp_path / "TEST_1_state.json"
        with open(state_file) as f:
            state = json.load(f)

        assert len(state["issues"]) == 1
        assert state["issues"][0]["key"] == "TEST-1"

    def test_save_sprint_state_with_health(self, tmp_path):
        """Test saving sprint state with health metrics."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        health = SprintHealth(
            sprint_id="1",
            board_id="TEST",
            health_score=80,
            classification="Green",
            completion_percentage=75.0,
        )

        manager.save_sprint_state(sprint, "TEST", health)

        # Load and verify
        state_file = tmp_path / "TEST_1_state.json"
        with open(state_file) as f:
            state = json.load(f)

        assert len(state["health_history"]) == 1
        assert state["health_history"][0]["health_score"] == 80


class TestSprintStateLoading:
    """Test sprint state loading."""

    def test_load_sprint_state_success(self, tmp_path):
        """Test loading sprint state."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        manager.save_sprint_state(sprint, "TEST")
        state = manager.load_sprint_state("1", "TEST")

        assert state is not None
        assert state["sprint_id"] == "1"
        assert state["sprint_name"] == "Sprint 1"

    def test_load_sprint_state_not_found(self, tmp_path):
        """Test loading non-existent sprint state."""
        manager = SprintStateManager(str(tmp_path))
        state = manager.load_sprint_state("999", "TEST")
        assert state is None

    def test_load_sprint_state_corrupted(self, tmp_path):
        """Test loading corrupted state file."""
        manager = SprintStateManager(str(tmp_path))

        # Create corrupted state file
        state_file = tmp_path / "TEST_1_state.json"
        with open(state_file, "w") as f:
            f.write("invalid json {")

        state = manager.load_sprint_state("1", "TEST")
        assert state is None


class TestSprintStateValidation:
    """Test sprint state validation."""

    def test_validate_state_success(self, tmp_path):
        """Test validating valid state."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        manager.save_sprint_state(sprint, "TEST")
        state = manager.load_sprint_state("1", "TEST")

        assert state is not None
        assert manager._validate_state(state)

    def test_validate_state_missing_field(self, tmp_path):
        """Test validating state with missing field."""
        manager = SprintStateManager(str(tmp_path))

        invalid_state = {
            "version": "1.0",
            "timestamp": datetime.utcnow().isoformat(),
            # Missing sprint_id
            "board_id": "TEST",
        }

        assert not manager._validate_state(invalid_state)

    def test_validate_state_invalid_version(self, tmp_path):
        """Test validating state with invalid version."""
        manager = SprintStateManager(str(tmp_path))

        invalid_state = {
            "version": "2.0",  # Wrong version
            "timestamp": datetime.utcnow().isoformat(),
            "sprint_id": "1",
            "board_id": "TEST",
            "sprint_name": "Sprint 1",
            "sprint_state": "ACTIVE",
            "start_date": datetime.utcnow().isoformat(),
            "end_date": (datetime.utcnow() + timedelta(days=14)).isoformat(),
            "issues": [],
        }

        assert not manager._validate_state(invalid_state)


class TestStateChangeTracking:
    """Test state change tracking."""

    def test_record_state_change(self, tmp_path):
        """Test recording state change."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        manager.save_sprint_state(sprint, "TEST")
        manager.record_state_change(
            "1",
            "TEST",
            "health_degradation",
            {"from_score": 80, "to_score": 70},
        )

        state = manager.load_sprint_state("1", "TEST")
        assert len(state["state_changes"]) == 1
        assert state["state_changes"][0]["change_type"] == "health_degradation"

    def test_get_state_changes(self, tmp_path):
        """Test getting state changes."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        manager.save_sprint_state(sprint, "TEST")

        # Record multiple changes
        for i in range(5):
            manager.record_state_change(
                "1",
                "TEST",
                f"change_{i}",
                {"index": i},
            )

        changes = manager.get_state_changes("1", "TEST", limit=3)
        assert len(changes) == 3


class TestStateHistory:
    """Test state history tracking."""

    def test_get_state_history(self, tmp_path):
        """Test getting state history."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        # Save state with health multiple times
        for i in range(5):
            health = SprintHealth(
                sprint_id="1",
                board_id="TEST",
                health_score=80 - (i * 5),
                classification="Green",
                completion_percentage=75.0 - (i * 5),
            )
            manager.save_sprint_state(sprint, "TEST", health)

        history = manager.get_state_history("1", "TEST", limit=3)
        assert len(history) == 3
        assert history[0]["health_score"] == 80
        assert history[-1]["health_score"] == 60


class TestStateManagement:
    """Test state management operations."""

    def test_delete_sprint_state(self, tmp_path):
        """Test deleting sprint state."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        manager.save_sprint_state(sprint, "TEST")
        state_file = tmp_path / "TEST_1_state.json"
        assert state_file.exists()

        manager.delete_sprint_state("1", "TEST")
        assert not state_file.exists()

    def test_list_sprint_states(self, tmp_path):
        """Test listing sprint states."""
        manager = SprintStateManager(str(tmp_path))

        # Create multiple sprints
        for board_id in ["TEST", "PROJ"]:
            for sprint_id in ["1", "2"]:
                sprint = Sprint(
                    id=sprint_id,
                    name=f"Sprint {sprint_id}",
                    board_id=board_id,
                    start_date=datetime.utcnow(),
                    end_date=datetime.utcnow() + timedelta(days=14),
                    state=SprintState.ACTIVE,
                )
                manager.save_sprint_state(sprint, board_id)

        # List all states
        all_states = manager.list_sprint_states()
        assert len(all_states) == 4

        # List states for specific board
        test_states = manager.list_sprint_states("TEST")
        assert len(test_states) == 2
        assert all(s["board_id"] == "TEST" for s in test_states)

    def test_atomic_write(self, tmp_path):
        """Test atomic write to prevent corruption."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        manager.save_sprint_state(sprint, "TEST")

        # Verify no temp files left
        temp_files = list(tmp_path.glob("*.tmp"))
        assert len(temp_files) == 0


class TestMultiSprintState:
    """Test managing multiple sprints."""

    def test_multiple_sprints_independent_state(self, tmp_path):
        """Test that multiple sprints have independent state."""
        manager = SprintStateManager(str(tmp_path))

        # Create two sprints
        sprint1 = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        sprint2 = Sprint(
            id="2",
            name="Sprint 2",
            board_id="TEST",
            start_date=datetime.utcnow() + timedelta(days=14),
            end_date=datetime.utcnow() + timedelta(days=28),
            state=SprintState.FUTURE,
        )

        # Save both
        manager.save_sprint_state(sprint1, "TEST")
        manager.save_sprint_state(sprint2, "TEST")

        # Load and verify independence
        state1 = manager.load_sprint_state("1", "TEST")
        state2 = manager.load_sprint_state("2", "TEST")

        assert state1["sprint_id"] == "1"
        assert state2["sprint_id"] == "2"
        assert state1["sprint_state"] == "ACTIVE"
        assert state2["sprint_state"] == "FUTURE"

    def test_multiple_boards_independent_state(self, tmp_path):
        """Test that multiple boards have independent state."""
        manager = SprintStateManager(str(tmp_path))

        sprint = Sprint(
            id="1",
            name="Sprint 1",
            board_id="TEST",
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=14),
            state=SprintState.ACTIVE,
        )

        # Save same sprint for different boards
        manager.save_sprint_state(sprint, "TEST")
        manager.save_sprint_state(sprint, "PROJ")

        # Verify both exist
        state_test = manager.load_sprint_state("1", "TEST")
        state_proj = manager.load_sprint_state("1", "PROJ")

        assert state_test is not None
        assert state_proj is not None
        assert state_test["board_id"] == "TEST"
        assert state_proj["board_id"] == "PROJ"
