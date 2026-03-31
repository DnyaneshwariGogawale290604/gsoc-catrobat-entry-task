"""
Command validation and species whitelist for natural-language spawning.

Ensures that LLM-parsed commands are ecologically valid and safe
before they are sent to the simulation engine for execution.
"""

from typing import Tuple, Optional
from .schemas import SpawnCommand, EcosystemSnapshot


# Species that exist in the mARine simulation and can be spawned
SPECIES_WHITELIST = {
    # Fish
    "clownfish", "parrotfish", "moray eel", "angelfish", "butterflyfish",
    "damselfish", "goby", "wrasse", "surgeonfish", "lionfish",
    "seahorse", "pufferfish", "triggerfish", "grouper", "barracuda",
    # Marine mammals
    "dolphin", "bottlenose dolphin", "whale shark",
    # Invertebrates
    "sea anemone", "sea urchin", "starfish", "sea cucumber",
    "octopus", "jellyfish", "crab", "lobster", "shrimp",
    # Corals & plants
    "staghorn coral", "brain coral", "table coral", "fan coral",
    "seagrass", "kelp", "zooplankton", "phytoplankton",
    # Reptiles
    "green sea turtle", "hawksbill turtle",
    # Sharks & rays
    "reef shark", "manta ray", "stingray",
}

# Environmental variables that can be modified
ENVIRONMENT_VARIABLES = {
    "water_temperature", "temperature",
    "ph_level", "ph",
    "pollution", "pollution_index",
    "light_intensity", "light",
    "current_speed", "current",
    "dissolved_oxygen", "oxygen",
}

# Maximum spawn counts to prevent simulation instability
MAX_SPAWN_COUNTS = {
    "default": 20,
    "zooplankton": 1000,
    "phytoplankton": 1000,
    "coral": 50,
}


def validate_command(
    command: SpawnCommand,
    snapshot: Optional[EcosystemSnapshot] = None,
) -> Tuple[bool, str]:
    """
    Validate a parsed spawn command for safety and ecological plausibility.

    Args:
        command: The parsed SpawnCommand from Gemini.
        snapshot: Optional current ecosystem state for context-aware validation.

    Returns:
        Tuple of (is_valid, message). If invalid, message explains why.
    """
    # Clarification requests are always valid (they're asking for more info)
    if command.action == "clarify":
        if not command.question:
            return False, "Clarification requested but no question provided."
        return True, f"Clarification needed: {command.question}"

    # Must have a target for non-clarify actions
    if not command.target:
        return False, "No target species or variable specified."

    # Validate based on action type
    if command.action == "spawn":
        return _validate_spawn(command, snapshot)
    elif command.action == "remove":
        return _validate_remove(command, snapshot)
    elif command.action == "modify_environment":
        return _validate_env_modify(command, snapshot)
    else:
        return False, f"Unknown action type: {command.action}"


def _validate_spawn(
    command: SpawnCommand,
    snapshot: Optional[EcosystemSnapshot],
) -> Tuple[bool, str]:
    """Validate a spawn action."""
    target_lower = command.target.lower()

    # Check species whitelist
    if target_lower not in SPECIES_WHITELIST:
        # Try fuzzy matching
        suggestions = _fuzzy_match_species(target_lower)
        if suggestions:
            return False, (
                f"Unknown species '{command.target}'. "
                f"Did you mean: {', '.join(suggestions)}?"
            )
        return False, (
            f"Unknown species '{command.target}'. "
            f"This species is not available in the simulation."
        )

    # Check spawn count
    params = command.parameters or {}
    count = params.get("count", 1)

    max_count = MAX_SPAWN_COUNTS.get(target_lower, MAX_SPAWN_COUNTS["default"])
    if count > max_count:
        return False, (
            f"Cannot spawn {count} {command.target}. "
            f"Maximum allowed: {max_count}."
        )

    if count <= 0:
        return False, "Spawn count must be positive."

    # Context-aware warnings (not errors — still valid but flagged)
    warnings = []
    if snapshot:
        # Check if adding predators to a stressed ecosystem
        existing = next(
            (s for s in snapshot.species
             if s.species_name.lower() == target_lower),
            None,
        )
        if snapshot.is_bleaching_risk and target_lower in {
            "staghorn coral", "brain coral", "table coral", "fan coral"
        }:
            warnings.append(
                "⚠️ Warning: Spawning coral during bleaching conditions "
                "may result in immediate health decline."
            )

    msg = f"✅ Valid: Spawn {count} {command.target}"
    if command.parameters and "location" in command.parameters:
        msg += f" at {command.parameters['location']}"
    if warnings:
        msg += "\n" + "\n".join(warnings)
    if command.validation_notes:
        msg += f"\n📝 Note: {command.validation_notes}"

    return True, msg


def _validate_remove(
    command: SpawnCommand,
    snapshot: Optional[EcosystemSnapshot],
) -> Tuple[bool, str]:
    """Validate a remove action."""
    target_lower = command.target.lower()

    if target_lower not in SPECIES_WHITELIST:
        return False, f"Unknown species '{command.target}'."

    # Check if species exists in current simulation
    if snapshot:
        existing = next(
            (s for s in snapshot.species
             if s.species_name.lower() == target_lower),
            None,
        )
        if not existing or existing.population_count == 0:
            return False, (
                f"Cannot remove {command.target}: "
                f"species not present in the current ecosystem."
            )

    return True, f"✅ Valid: Remove {command.target} from ecosystem"


def _validate_env_modify(
    command: SpawnCommand,
    snapshot: Optional[EcosystemSnapshot],
) -> Tuple[bool, str]:
    """Validate an environment modification action."""
    target_lower = command.target.lower().replace(" ", "_")

    if target_lower not in ENVIRONMENT_VARIABLES:
        return False, (
            f"Unknown environment variable '{command.target}'. "
            f"Available: {', '.join(sorted(ENVIRONMENT_VARIABLES))}"
        )

    params = command.parameters or {}
    if "value" not in params:
        return False, "Environment modification requires a 'value' parameter."

    return True, f"✅ Valid: Set {command.target} to {params['value']}"


def _fuzzy_match_species(query: str, max_results: int = 3) -> list[str]:
    """Simple fuzzy matching for species names."""
    matches = []
    for species in SPECIES_WHITELIST:
        # Check if query is a substring or shares significant characters
        if query in species or species in query:
            matches.append(species.title())
        elif len(set(query) & set(species)) / max(len(set(query)), 1) > 0.6:
            matches.append(species.title())

    return matches[:max_results]
