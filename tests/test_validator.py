"""Tests for command validation and species whitelist."""

import json
import pytest
from pathlib import Path

from src.schemas import SpawnCommand, EcosystemSnapshot
from src.validator import (
    validate_command,
    SPECIES_WHITELIST,
    ENVIRONMENT_VARIABLES,
)


DATA_DIR = Path(__file__).parent.parent / "data"


@pytest.fixture
def snapshot():
    with open(DATA_DIR / "ecosystem_state.json") as f:
        return EcosystemSnapshot(**json.load(f))


# ─── Spawn Validation Tests ────────────────────────────────────────


class TestSpawnValidation:
    def test_valid_spawn(self, snapshot):
        cmd = SpawnCommand(
            action="spawn",
            target="Dolphin",
            parameters={"count": 5, "location": "reef_zone"},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is True
        assert "Valid" in msg

    def test_invalid_species(self, snapshot):
        cmd = SpawnCommand(
            action="spawn",
            target="Unicorn Fish From Mars",
            parameters={"count": 1},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is False
        assert "Unknown species" in msg

    def test_excessive_count(self, snapshot):
        cmd = SpawnCommand(
            action="spawn",
            target="Clownfish",
            parameters={"count": 500},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is False
        assert "Maximum" in msg

    def test_zero_count(self, snapshot):
        cmd = SpawnCommand(
            action="spawn",
            target="Clownfish",
            parameters={"count": 0},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is False

    def test_negative_count(self, snapshot):
        cmd = SpawnCommand(
            action="spawn",
            target="Clownfish",
            parameters={"count": -3},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is False

    def test_default_count(self, snapshot):
        """Spawn command without explicit count defaults to 1."""
        cmd = SpawnCommand(
            action="spawn",
            target="Seahorse",
            parameters={},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is True

    def test_coral_bleaching_warning(self, snapshot):
        """Spawning coral during bleaching conditions should show warning."""
        cmd = SpawnCommand(
            action="spawn",
            target="Staghorn Coral",
            parameters={"count": 5},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is True  # Valid but with warning
        assert "bleaching" in msg.lower()

    def test_zooplankton_high_count_allowed(self, snapshot):
        """Zooplankton should allow much higher counts."""
        cmd = SpawnCommand(
            action="spawn",
            target="Zooplankton",
            parameters={"count": 500},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is True


# ─── Remove Validation Tests ──────────────────────────────────────


class TestRemoveValidation:
    def test_remove_existing_species(self, snapshot):
        cmd = SpawnCommand(action="remove", target="Clownfish")
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is True

    def test_remove_unknown_species(self, snapshot):
        cmd = SpawnCommand(action="remove", target="Unknown Fish")
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is False


# ─── Environment Modification Tests ───────────────────────────────


class TestEnvironmentValidation:
    def test_valid_env_modify(self, snapshot):
        cmd = SpawnCommand(
            action="modify_environment",
            target="temperature",
            parameters={"value": 26.0},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is True

    def test_invalid_env_variable(self, snapshot):
        cmd = SpawnCommand(
            action="modify_environment",
            target="gravity",
            parameters={"value": 9.8},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is False
        assert "Unknown environment variable" in msg

    def test_missing_value_param(self, snapshot):
        cmd = SpawnCommand(
            action="modify_environment",
            target="temperature",
            parameters={},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is False
        assert "value" in msg.lower()


# ─── Clarification Tests ──────────────────────────────────────────


class TestClarificationValidation:
    def test_valid_clarification(self):
        cmd = SpawnCommand(
            action="clarify",
            question="Which type of turtle? Green or Hawksbill?",
        )
        is_valid, msg = validate_command(cmd)
        assert is_valid is True
        assert "Clarification" in msg

    def test_clarification_without_question(self):
        cmd = SpawnCommand(action="clarify")
        is_valid, msg = validate_command(cmd)
        assert is_valid is False


# ─── Edge Cases ─────────────────────────────────────────────────


class TestEdgeCases:
    def test_no_target(self, snapshot):
        cmd = SpawnCommand(action="spawn", target=None)
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is False
        assert "No target" in msg

    def test_case_insensitive_species(self, snapshot):
        """Species matching should be case-insensitive."""
        cmd = SpawnCommand(
            action="spawn",
            target="CLOWNFISH",
            parameters={"count": 3},
        )
        is_valid, msg = validate_command(cmd, snapshot)
        assert is_valid is True

    def test_species_whitelist_completeness(self):
        """Verify whitelist has a reasonable number of species."""
        assert len(SPECIES_WHITELIST) >= 20

    def test_environment_variables_completeness(self):
        """Verify environment variables cover key properties."""
        assert "temperature" in ENVIRONMENT_VARIABLES
        assert "ph" in ENVIRONMENT_VARIABLES or "ph_level" in ENVIRONMENT_VARIABLES
        assert "pollution" in ENVIRONMENT_VARIABLES or "pollution_index" in ENVIRONMENT_VARIABLES
