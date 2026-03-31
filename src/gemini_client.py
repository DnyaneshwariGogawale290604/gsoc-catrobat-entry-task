"""
Gemini API client with structured output for marine ecosystem narration.

Uses the google-genai SDK with Pydantic response schemas to ensure
type-safe, validated responses from the Gemini API.
"""

import os
from typing import Optional

from google import genai
from google.genai.types import GenerateContentConfig

from .schemas import (
    EcosystemSnapshot,
    EcosystemEvents,
    NarrationResponse,
    CausalAnalysis,
    SpawnCommand,
)
from .prompt_builder import (
    SYSTEM_PROMPT,
    assemble_narration_prompt,
    assemble_analysis_prompt,
    assemble_command_prompt,
)


class GeminiNarratorClient:
    """Client for generating marine ecosystem narrations via Gemini API."""

    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.0-flash"):
        """
        Initialize the Gemini client.

        Args:
            api_key: Gemini API key. If None, reads from GEMINI_API_KEY env var.
            model: Model name to use for generation.
        """
        key = api_key or os.environ.get("GEMINI_API_KEY")
        if not key:
            raise ValueError(
                "Gemini API key required. Set GEMINI_API_KEY environment variable "
                "or pass api_key parameter."
            )
        self.client = genai.Client(api_key=key)
        self.model = model
        self._last_narration: Optional[str] = None

    def narrate(
        self,
        snapshot: EcosystemSnapshot,
        events: Optional[EcosystemEvents] = None,
    ) -> NarrationResponse:
        """
        Generate a narration of the current ecosystem state.

        Args:
            snapshot: Current ecosystem state snapshot.
            events: Optional recent events for additional context.

        Returns:
            NarrationResponse with narration text, key observation, and confidence.
        """
        prompt = assemble_narration_prompt(snapshot, events, self._last_narration)

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=NarrationResponse,
                temperature=0.3,  # Low temperature for factual accuracy
                max_output_tokens=500,
            ),
        )

        result = response.parsed
        # Store for continuity in next narration
        self._last_narration = result.narration
        return result

    def analyze(
        self,
        snapshot: EcosystemSnapshot,
        question: str,
        events: Optional[EcosystemEvents] = None,
    ) -> CausalAnalysis:
        """
        Perform causal analysis to answer a user's ecological question.

        Args:
            snapshot: Current ecosystem state snapshot.
            question: User's question (e.g., "Why are the clownfish declining?")
            events: Optional recent events for additional context.

        Returns:
            CausalAnalysis with observation, cause, mechanism, and prediction.
        """
        prompt = assemble_analysis_prompt(snapshot, question, events)

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=CausalAnalysis,
                temperature=0.2,  # Very low for precise analytical reasoning
                max_output_tokens=600,
            ),
        )

        return response.parsed

    def parse_command(
        self,
        snapshot: EcosystemSnapshot,
        command: str,
        events: Optional[EcosystemEvents] = None,
    ) -> SpawnCommand:
        """
        Parse a natural-language ecosystem modification command.

        Args:
            snapshot: Current ecosystem state for context.
            command: User's natural language command
                     (e.g., "Spawn 5 dolphins near the reef")
            events: Optional recent events for additional context.

        Returns:
            SpawnCommand with parsed action, target, parameters, and validation.
        """
        prompt = assemble_command_prompt(snapshot, command, events)

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=SpawnCommand,
                temperature=0.1,  # Minimal temperature for precise parsing
                max_output_tokens=400,
            ),
        )

        return response.parsed
