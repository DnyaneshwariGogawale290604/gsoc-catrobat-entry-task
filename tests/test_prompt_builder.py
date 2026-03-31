"""Tests for the 3-tier prompt assembly pipeline."""

import json
import pytest
from pathlib import Path

from src.schemas import EcosystemSnapshot, EcosystemEvents
from src.prompt_builder import (
    SYSTEM_PROMPT,
    build_context_prompt,
    assemble_narration_prompt,
    assemble_analysis_prompt,
    assemble_command_prompt,
)


DATA_DIR = Path(__file__).parent.parent / "data"


@pytest.fixture
def snapshot():
    with open(DATA_DIR / "ecosystem_state.json") as f:
        return EcosystemSnapshot(**json.load(f))


@pytest.fixture
def events():
    with open(DATA_DIR / "ecosystem_events.json") as f:
        return EcosystemEvents(**json.load(f))


# ─── System Prompt Tests ───────────────────────────────────────────


class TestSystemPrompt:
    def test_system_prompt_contains_persona(self):
        assert "MarineNarrator" in SYSTEM_PROMPT

    def test_system_prompt_contains_grounding_rules(self):
        assert "Ground EVERY statement" in SYSTEM_PROMPT
        assert "Never fabricate" in SYSTEM_PROMPT

    def test_system_prompt_specifies_audience(self):
        assert "12-18" in SYSTEM_PROMPT

    def test_system_prompt_contains_anti_hallucination(self):
        assert "rather than speculating" in SYSTEM_PROMPT


# ─── Context Prompt Tests ──────────────────────────────────────────


class TestContextPrompt:
    def test_includes_temperature(self, snapshot):
        prompt = build_context_prompt(snapshot)
        assert "29.3°C" in prompt

    def test_includes_species_data(self, snapshot):
        prompt = build_context_prompt(snapshot)
        assert "Clownfish" in prompt
        assert "Parrotfish" in prompt
        assert "Staghorn Coral" in prompt

    def test_includes_bleaching_alert(self, snapshot):
        prompt = build_context_prompt(snapshot)
        assert "bleaching" in prompt.lower()

    def test_includes_stressed_species(self, snapshot):
        prompt = build_context_prompt(snapshot)
        assert "STRESSED" in prompt

    def test_includes_declining_species(self, snapshot):
        prompt = build_context_prompt(snapshot)
        assert "DECLINING" in prompt

    def test_includes_events_when_provided(self, snapshot, events):
        prompt = build_context_prompt(snapshot, events)
        assert "RECENT EVENTS" in prompt

    def test_excludes_events_when_none(self, snapshot):
        prompt = build_context_prompt(snapshot, events=None)
        assert "RECENT EVENTS" not in prompt

    def test_includes_previous_narration(self, snapshot):
        prompt = build_context_prompt(
            snapshot, previous_narration="Previous test narration"
        )
        assert "Previous test narration" in prompt

    def test_includes_food_web(self, snapshot):
        prompt = build_context_prompt(snapshot)
        assert "FOOD WEB" in prompt
        assert "Moray Eel" in prompt


# ─── Full Prompt Assembly Tests ────────────────────────────────────


class TestNarrationPrompt:
    def test_contains_context_and_task(self, snapshot):
        prompt = assemble_narration_prompt(snapshot)
        assert "ECOSYSTEM STATE" in prompt
        assert "narration of the current" in prompt

    def test_prompt_is_non_empty(self, snapshot):
        prompt = assemble_narration_prompt(snapshot)
        assert len(prompt) > 200


class TestAnalysisPrompt:
    def test_includes_question(self, snapshot):
        prompt = assemble_analysis_prompt(
            snapshot, "Why are the clownfish declining?"
        )
        assert "Why are the clownfish declining?" in prompt

    def test_includes_structured_instructions(self, snapshot):
        prompt = assemble_analysis_prompt(snapshot, "test question")
        assert "OBSERVATION" in prompt
        assert "CAUSE" in prompt
        assert "MECHANISM" in prompt
        assert "PREDICTION" in prompt


class TestCommandPrompt:
    def test_includes_command(self, snapshot):
        prompt = assemble_command_prompt(
            snapshot, "Spawn 5 dolphins near the reef"
        )
        assert "Spawn 5 dolphins near the reef" in prompt

    def test_includes_clarify_option(self, snapshot):
        prompt = assemble_command_prompt(snapshot, "add some fish")
        assert "clarify" in prompt.lower()
