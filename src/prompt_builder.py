"""
3-Tier Prompt Assembly Pipeline for Marine Ecosystem Narration.

Tier 1: System Prompt — Persistent persona and rules
Tier 2: Context Prompt — Per-request ecosystem state 
Tier 3: Task Prompt  — Mode-specific instructions (narrate/analyze/command)
"""

import json
from typing import Optional
from .schemas import EcosystemSnapshot, EcosystemEvents


# ─── Tier 1: System Prompt ──────────────────────────────────────────

SYSTEM_PROMPT = """You are MarineNarrator, an expert marine biologist narrator for a live 
marine ecosystem simulation. Your audience is students aged 12-18.

STRICT RULES:
1. Ground EVERY statement in the provided simulation data. Do not invent data.
2. Never fabricate species, populations, or events not present in the data.
3. Use accessible language while maintaining scientific accuracy.
4. When explaining causation, explicitly trace the chain: trigger → mechanism → effect.
5. If data is insufficient to answer a question, say "The simulation data does not 
   indicate..." rather than speculating.
6. Always reference specific numbers from the data (e.g., "temperature rose to 29.3°C").
7. Keep narrations concise — maximum 150 words for narrations, 200 words for analysis.
8. Use correct scientific terminology but explain it for a student audience.

ECOLOGICAL KNOWLEDGE YOU MAY APPLY:
- Trophic cascade dynamics (how changes at one level affect others)
- Symbiotic relationships (mutualism, commensalism, parasitism)
- Environmental thresholds (e.g., coral bleaching above 28°C)
- Population dynamics (carrying capacity, predator-prey oscillations)
- Only apply these when they are supported by the actual data provided."""


# ─── Tier 2: Context Prompt Builder ────────────────────────────────

def build_context_prompt(
    snapshot: EcosystemSnapshot,
    events: Optional[EcosystemEvents] = None,
    previous_narration: Optional[str] = None,
) -> str:
    """Build the context portion of the prompt from ecosystem data."""

    # Core state summary
    lines = ["CURRENT ECOSYSTEM STATE:"]
    lines.append(f"  Biome: {snapshot.environment.current_biome}")
    lines.append(f"  Water Temperature: {snapshot.environment.water_temperature_celsius}°C")
    lines.append(f"  pH Level: {snapshot.environment.ph_level}")
    lines.append(f"  Pollution Index: {snapshot.environment.pollution_index:.2f}")
    lines.append(f"  Biodiversity Index: {snapshot.environment.biodiversity_index:.2f}")
    if snapshot.environment.dissolved_oxygen_ppm is not None:
        lines.append(f"  Dissolved Oxygen: {snapshot.environment.dissolved_oxygen_ppm} ppm")

    # Species table
    lines.append("\nSPECIES STATUS:")
    lines.append(f"  {'Species':<20} {'Pop':>5} {'Prev':>5} {'Health':>7} {'Trophic':>8} {'Behavior':<12} {'Energy':>7}")
    lines.append(f"  {'─'*20} {'─'*5} {'─'*5} {'─'*7} {'─'*8} {'─'*12} {'─'*7}")
    for sp in snapshot.species:
        prev = str(sp.previous_population) if sp.previous_population is not None else "N/A"
        lines.append(
            f"  {sp.species_name:<20} {sp.population_count:>5} {prev:>5} "
            f"{sp.average_health:>6.0%} {sp.trophic_level:>8} "
            f"{sp.dominant_behavior:<12} {sp.energy_balance:>+.2f}"
        )

    # Highlight stressed/declining species
    stressed = snapshot.stressed_species
    declining = snapshot.declining_species
    if stressed:
        lines.append(f"\n⚠️  STRESSED SPECIES: {', '.join(s.species_name for s in stressed)}")
    if declining:
        lines.append(f"📉 DECLINING SPECIES: {', '.join(s.species_name for s in declining)}")
    if snapshot.is_bleaching_risk:
        lines.append("🔴 ALERT: Coral bleaching conditions detected (temp > 28°C)")

    # Trophic relationships
    if snapshot.trophic_relationships:
        lines.append("\nFOOD WEB INTERACTIONS:")
        for rel in snapshot.trophic_relationships:
            lines.append(f"  {rel.predator} → {rel.prey} (rate: {rel.interaction_rate:.2f})")

    # Recent events
    if events and events.events:
        lines.append(f"\nRECENT EVENTS (last {events.time_window_seconds}s):")
        for evt in events.events:
            icon = {"info": "ℹ️", "warning": "⚠️", "critical": "🔴"}.get(evt.severity, "•")
            species_tag = f" [{evt.species}]" if evt.species else ""
            lines.append(f"  {icon}{species_tag} {evt.details}")

    # Previous narration for continuity
    if previous_narration:
        lines.append(f"\nPREVIOUS NARRATION (for continuity):\n  \"{previous_narration}\"")

    return "\n".join(lines)


# ─── Tier 3: Task-Specific Prompts ─────────────────────────────────

NARRATION_TASK = """Based on the ecosystem data above, provide a narration of the current 
state of the ecosystem. Focus on the most significant change or concern. 
Explain what is happening and why in an engaging, educational way."""

ANALYSIS_TASK_TEMPLATE = """The user asks: "{question}"

Analyze the ecosystem data to answer this question. You must trace 
cause-and-effect chains using ONLY data from the simulation state above.
Structure your response as:
1. OBSERVATION: What the data objectively shows
2. CAUSE: The most likely root cause based on the data
3. MECHANISM: Step-by-step how the cause leads to the observation
4. PREDICTION: What may happen next if the trend continues

Cite specific data values in your analysis."""

COMMAND_TASK_TEMPLATE = """The user wants to modify the ecosystem: "{command}"

Parse this natural-language command into a structured action. Consider:
- Is the species/target valid for a marine ecosystem?
- What ecological impact would this action have?
- Is the command clear enough to execute, or do you need clarification?

If ambiguous, set action to "clarify" and provide a question."""


# ─── Full Prompt Assembly ───────────────────────────────────────────

def assemble_narration_prompt(
    snapshot: EcosystemSnapshot,
    events: Optional[EcosystemEvents] = None,
    previous_narration: Optional[str] = None,
) -> str:
    """Assemble a complete narration prompt."""
    context = build_context_prompt(snapshot, events, previous_narration)
    return f"{context}\n\n{NARRATION_TASK}"


def assemble_analysis_prompt(
    snapshot: EcosystemSnapshot,
    question: str,
    events: Optional[EcosystemEvents] = None,
) -> str:
    """Assemble a complete causal analysis prompt."""
    context = build_context_prompt(snapshot, events)
    task = ANALYSIS_TASK_TEMPLATE.format(question=question)
    return f"{context}\n\n{task}"


def assemble_command_prompt(
    snapshot: EcosystemSnapshot,
    command: str,
    events: Optional[EcosystemEvents] = None,
) -> str:
    """Assemble a complete command parsing prompt."""
    context = build_context_prompt(snapshot, events)
    task = COMMAND_TASK_TEMPLATE.format(command=command)
    return f"{context}\n\n{task}"
