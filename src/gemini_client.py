import os
from typing import Optional

from google import genai
from google.genai.types import GenerateContentConfig

from .schemas import (
    EcosystemSnapshot, EcosystemEvents,
    NarrationResponse, CausalAnalysis, SpawnCommand,
)
from .prompt_builder import (
    SYSTEM_PROMPT,
    assemble_narration_prompt,
    assemble_analysis_prompt,
    assemble_command_prompt,
)


class GeminiNarratorClient:

    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.0-flash"):
        key = api_key or os.environ.get("GEMINI_API_KEY")
        if not key:
            raise ValueError(
                "Gemini API key required. Set GEMINI_API_KEY environment variable "
                "or pass api_key parameter."
            )
        self.client = genai.Client(api_key=key)
        self.model = model
        self._last_narration: Optional[str] = None

    def narrate(self, snapshot: EcosystemSnapshot,
                events: Optional[EcosystemEvents] = None) -> NarrationResponse:
        prompt = assemble_narration_prompt(snapshot, events, self._last_narration)

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=NarrationResponse,
                temperature=0.3,
                max_output_tokens=500,
            ),
        )

        result = response.parsed
        self._last_narration = result.narration
        return result

    def analyze(self, snapshot: EcosystemSnapshot, question: str,
                events: Optional[EcosystemEvents] = None) -> CausalAnalysis:
        prompt = assemble_analysis_prompt(snapshot, question, events)

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=CausalAnalysis,
                temperature=0.2,
                max_output_tokens=600,
            ),
        )

        return response.parsed

    def parse_command(self, snapshot: EcosystemSnapshot, command: str,
                      events: Optional[EcosystemEvents] = None) -> SpawnCommand:
        prompt = assemble_command_prompt(snapshot, command, events)

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_schema=SpawnCommand,
                temperature=0.1,
                max_output_tokens=400,
            ),
        )

        return response.parsed
