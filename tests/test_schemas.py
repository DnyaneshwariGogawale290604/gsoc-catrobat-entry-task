"""Tests for Pydantic schema validation."""

import json
import pytest
from pathlib import Path

from src.schemas import (
    EnvironmentState,
    SpeciesState,
    TrophicRelationship,
    EcosystemEvent,
    EcosystemSnapshot,
    EcosystemEvents,
    NarrationResponse,
    CausalAnalysis,
    SpawnCommand,
)


DATA_DIR = Path(__file__).parent.parent / "data"


# ─── Environment State Tests ───────────────────────────────────────


class TestEnvironmentState:
    def test_valid_environment(self):
        env = EnvironmentState(
            water_temperature_celsius=27.5,
            ph_level=8.1,
            pollution_index=0.2,
            biodiversity_index=3.5,
            current_biome="coral_reef",
        )
        assert env.water_temperature_celsius == 27.5
        assert env.current_biome == "coral_reef"

    def test_ph_boundaries(self):
        # Valid boundaries
        EnvironmentState(
            water_temperature_celsius=25, ph_level=0,
            pollution_index=0, biodiversity_index=1, current_biome="test",
        )
        EnvironmentState(
            water_temperature_celsius=25, ph_level=14,
            pollution_index=0, biodiversity_index=1, current_biome="test",
        )

    def test_ph_out_of_range(self):
        with pytest.raises(Exception):
            EnvironmentState(
                water_temperature_celsius=25, ph_level=15,
                pollution_index=0, biodiversity_index=1, current_biome="test",
            )

    def test_pollution_boundaries(self):
        with pytest.raises(Exception):
            EnvironmentState(
                water_temperature_celsius=25, ph_level=7,
                pollution_index=1.5, biodiversity_index=1, current_biome="test",
            )


# ─── Species State Tests ───────────────────────────────────────────


class TestSpeciesState:
    def test_valid_species(self):
        sp = SpeciesState(
            species_name="Clownfish",
            population_count=18,
            previous_population=23,
            average_health=0.62,
            trophic_level=2,
            dominant_behavior="fleeing",
            energy_balance=-0.12,
        )
        assert sp.species_name == "Clownfish"
        assert sp.population_count == 18

    def test_population_change_calculation(self):
        sp = SpeciesState(
            species_name="Test", population_count=18, previous_population=23,
            average_health=0.5, trophic_level=1, dominant_behavior="idle",
            energy_balance=0,
        )
        change = sp.population_change_pct
        assert change is not None
        assert abs(change - (-21.74)) < 0.1

    def test_is_declining(self):
        declining = SpeciesState(
            species_name="Test", population_count=10, previous_population=20,
            average_health=0.5, trophic_level=1, dominant_behavior="idle",
            energy_balance=0,
        )
        assert declining.is_declining is True

        stable = SpeciesState(
            species_name="Test", population_count=20, previous_population=20,
            average_health=0.5, trophic_level=1, dominant_behavior="idle",
            energy_balance=0,
        )
        assert stable.is_declining is False

    def test_is_stressed(self):
        stressed = SpeciesState(
            species_name="Test", population_count=10,
            average_health=0.3, trophic_level=1, dominant_behavior="idle",
            energy_balance=0,
        )
        assert stressed.is_stressed is True

        healthy = SpeciesState(
            species_name="Test", population_count=10,
            average_health=0.8, trophic_level=1, dominant_behavior="idle",
            energy_balance=0.1,
        )
        assert healthy.is_stressed is False

    def test_negative_population_rejected(self):
        with pytest.raises(Exception):
            SpeciesState(
                species_name="Test", population_count=-5,
                average_health=0.5, trophic_level=1, dominant_behavior="idle",
                energy_balance=0,
            )

    def test_trophic_level_boundaries(self):
        with pytest.raises(Exception):
            SpeciesState(
                species_name="Test", population_count=5,
                average_health=0.5, trophic_level=0, dominant_behavior="idle",
                energy_balance=0,
            )


# ─── Ecosystem Snapshot Tests ──────────────────────────────────────


class TestEcosystemSnapshot:
    def test_load_sample_data(self):
        """Test that sample data file loads and validates correctly."""
        with open(DATA_DIR / "ecosystem_state.json") as f:
            data = json.load(f)
        snapshot = EcosystemSnapshot(**data)
        assert len(snapshot.species) == 7
        assert snapshot.environment.current_biome == "coral_reef"

    def test_bleaching_risk_detection(self):
        snapshot = EcosystemSnapshot(
            timestamp=100,
            environment=EnvironmentState(
                water_temperature_celsius=29.0, ph_level=8,
                pollution_index=0.1, biodiversity_index=3, current_biome="reef",
            ),
            species=[],
        )
        assert snapshot.is_bleaching_risk is True

        snapshot_safe = EcosystemSnapshot(
            timestamp=100,
            environment=EnvironmentState(
                water_temperature_celsius=26.0, ph_level=8,
                pollution_index=0.1, biodiversity_index=3, current_biome="reef",
            ),
            species=[],
        )
        assert snapshot_safe.is_bleaching_risk is False

    def test_stressed_species_detection(self):
        """Test that stressed species are correctly identified."""
        with open(DATA_DIR / "ecosystem_state.json") as f:
            data = json.load(f)
        snapshot = EcosystemSnapshot(**data)
        stressed = snapshot.stressed_species
        stressed_names = [s.species_name for s in stressed]
        # Sea Anemone (health 0.45) and Staghorn Coral (health 0.38) should be stressed
        assert "Sea Anemone" in stressed_names
        assert "Staghorn Coral" in stressed_names


class TestEcosystemEvents:
    def test_load_sample_events(self):
        """Test that sample events file loads correctly."""
        with open(DATA_DIR / "ecosystem_events.json") as f:
            data = json.load(f)
        events = EcosystemEvents(**data)
        assert len(events.events) == 5

    def test_critical_events_filter(self):
        with open(DATA_DIR / "ecosystem_events.json") as f:
            data = json.load(f)
        events = EcosystemEvents(**data)
        critical = events.critical_events
        assert len(critical) >= 1
        assert all(e.severity == "critical" for e in critical)


# ─── Response Schema Tests ──────────────────────────────────────────


class TestNarrationResponse:
    def test_valid_narration(self):
        nr = NarrationResponse(
            narration="The reef shows signs of stress...",
            key_observation="Coral bleaching detected",
            confidence=0.87,
            data_points_used=["temp: 29.3°C"],
        )
        assert nr.confidence == 0.87

    def test_confidence_bounds(self):
        with pytest.raises(Exception):
            NarrationResponse(
                narration="Test",
                key_observation="Test",
                confidence=1.5,
            )


class TestSpawnCommand:
    def test_valid_spawn(self):
        cmd = SpawnCommand(
            action="spawn",
            target="Dolphin",
            parameters={"count": 5, "location": "reef_zone"},
        )
        assert cmd.action == "spawn"
        assert cmd.target == "Dolphin"

    def test_clarify_action(self):
        cmd = SpawnCommand(
            action="clarify",
            question="Which type of turtle? Green or Hawksbill?",
        )
        assert cmd.action == "clarify"
        assert cmd.question is not None

    def test_invalid_action(self):
        with pytest.raises(Exception):
            SpawnCommand(action="destroy")
