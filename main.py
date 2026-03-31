#!/usr/bin/env python3
"""
Marine Ecosystem Narration Prototype — GSoC 2026 Entry Task

CLI entry point demonstrating Gemini-powered ecosystem narration,
causal analysis, and natural-language command parsing.

Usage:
    python main.py                                    # Interactive mode
    python main.py --mode narrate                     # Generate narration
    python main.py --mode analyze --question "..."    # Causal analysis
    python main.py --mode command --command "..."     # Parse NL command
"""

import argparse
import json
import sys
from pathlib import Path

from src.schemas import EcosystemSnapshot, EcosystemEvents
from src.gemini_client import GeminiNarratorClient
from src.validator import validate_command


# ─── Data Loading ───────────────────────────────────────────────────

DATA_DIR = Path(__file__).parent / "data"


def load_ecosystem_state(path: str = None) -> EcosystemSnapshot:
    """Load ecosystem state from JSON file."""
    file_path = Path(path) if path else DATA_DIR / "ecosystem_state.json"
    with open(file_path) as f:
        data = json.load(f)
    return EcosystemSnapshot(**data)


def load_ecosystem_events(path: str = None) -> EcosystemEvents:
    """Load recent ecosystem events from JSON file."""
    file_path = Path(path) if path else DATA_DIR / "ecosystem_events.json"
    with open(file_path) as f:
        data = json.load(f)
    return EcosystemEvents(**data)


# ─── Display Helpers ────────────────────────────────────────────────

def print_header(title: str):
    """Print a formatted section header."""
    print(f"\n{'━' * 60}")
    print(f"  {title}")
    print(f"{'━' * 60}")


def print_narration(result):
    """Display narration results."""
    print_header("🎙️  ECOSYSTEM NARRATION")
    print(f"\n{result.narration}\n")
    print(f"  🔑 Key Insight: {result.key_observation}")
    print(f"  📊 Confidence: {result.confidence:.0%}")
    if result.data_points_used:
        print(f"  📋 Data points used:")
        for dp in result.data_points_used:
            print(f"     • {dp}")


def print_analysis(result):
    """Display causal analysis results."""
    print_header("🔍 CAUSAL ANALYSIS")
    print(f"\n  📌 OBSERVATION: {result.observation}")
    print(f"  🔴 CAUSE: {result.cause}")
    print(f"  ⚙️  MECHANISM: {result.mechanism}")
    print(f"  🔮 PREDICTION: {result.prediction}")
    print(f"  📊 Confidence: {result.confidence:.0%}")
    if result.data_support:
        print(f"  📋 Supporting data:")
        for dp in result.data_support:
            print(f"     • {dp}")


def print_command(result, is_valid, validation_msg):
    """Display parsed command results."""
    print_header("🐟 COMMAND PARSING RESULT")
    print(f"\n  Action: {result.action}")
    if result.target:
        print(f"  Target: {result.target}")
    if result.parameters:
        print(f"  Parameters: {json.dumps(result.parameters, indent=2)}")
    if result.ecological_impact:
        print(f"  🌊 Ecological Impact: {result.ecological_impact}")
    if result.question:
        print(f"  ❓ Clarification: {result.question}")
    print(f"\n  {'✅' if is_valid else '❌'} Validation: {validation_msg}")


def print_ecosystem_summary(snapshot: EcosystemSnapshot):
    """Print a quick summary of the ecosystem state."""
    print_header("🌊 ECOSYSTEM STATE SUMMARY")
    env = snapshot.environment
    print(f"\n  Biome: {env.current_biome}")
    print(f"  Temperature: {env.water_temperature_celsius}°C"
          f" {'🔴 BLEACHING RISK' if snapshot.is_bleaching_risk else '🟢 Normal'}")
    print(f"  pH: {env.ph_level} | Pollution: {env.pollution_index:.0%}"
          f" | Biodiversity: {env.biodiversity_index:.2f}")
    print(f"\n  Species ({len(snapshot.species)}):")
    for sp in snapshot.species:
        change = ""
        if sp.previous_population is not None:
            diff = sp.population_count - sp.previous_population
            if diff != 0:
                arrow = "↑" if diff > 0 else "↓"
                change = f" ({arrow}{abs(diff)})"
        health_bar = "█" * int(sp.average_health * 10) + "░" * (10 - int(sp.average_health * 10))
        print(f"    {sp.species_name:<20} Pop: {sp.population_count:>5}{change:<6}"
              f"  Health: [{health_bar}] {sp.average_health:.0%}"
              f"  [{sp.dominant_behavior}]")

    if snapshot.stressed_species:
        print(f"\n  ⚠️  Stressed: {', '.join(s.species_name for s in snapshot.stressed_species)}")
    if snapshot.declining_species:
        print(f"  📉 Declining: {', '.join(s.species_name for s in snapshot.declining_species)}")


# ─── Interactive Mode ───────────────────────────────────────────────

def interactive_mode(client: GeminiNarratorClient, snapshot: EcosystemSnapshot,
                     events: EcosystemEvents):
    """Run interactive mode with menu."""
    print_ecosystem_summary(snapshot)

    while True:
        print(f"\n{'─' * 40}")
        print("  Choose an action:")
        print("  [1] 🎙️  Generate Narration")
        print("  [2] 🔍 Ask a Question (Causal Analysis)")
        print("  [3] 🐟 Natural-Language Command")
        print("  [4] 🌊 View Ecosystem State")
        print("  [q] Quit")
        print(f"{'─' * 40}")

        choice = input("\n  > ").strip().lower()

        if choice == "1":
            print("\n  ⏳ Generating narration...")
            try:
                result = client.narrate(snapshot, events)
                print_narration(result)
            except Exception as e:
                print(f"  ❌ Error: {e}")

        elif choice == "2":
            question = input("  ❓ Your question: ").strip()
            if question:
                print("\n  ⏳ Analyzing...")
                try:
                    result = client.analyze(snapshot, question, events)
                    print_analysis(result)
                except Exception as e:
                    print(f"  ❌ Error: {e}")

        elif choice == "3":
            command = input("  💬 Your command: ").strip()
            if command:
                print("\n  ⏳ Parsing command...")
                try:
                    result = client.parse_command(snapshot, command, events)
                    is_valid, msg = validate_command(result, snapshot)
                    print_command(result, is_valid, msg)
                except Exception as e:
                    print(f"  ❌ Error: {e}")

        elif choice == "4":
            print_ecosystem_summary(snapshot)

        elif choice == "q":
            print("\n  👋 Goodbye!")
            break

        else:
            print("  Please choose 1-4 or q to quit.")


# ─── CLI Entry Point ───────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Marine Ecosystem Narration Prototype — GSoC 2026 Entry Task",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                                              # Interactive
  python main.py --mode narrate                               # Narration
  python main.py --mode analyze -q "Why is coral bleaching?"  # Analysis
  python main.py --mode command -c "Add 5 dolphins"           # Command
        """,
    )
    parser.add_argument(
        "--mode", choices=["narrate", "analyze", "command", "interactive"],
        default="interactive",
        help="Operation mode (default: interactive)",
    )
    parser.add_argument(
        "--question", "-q", type=str,
        help="Question for causal analysis mode",
    )
    parser.add_argument(
        "--command", "-c", type=str,
        help="Natural-language command for command mode",
    )
    parser.add_argument(
        "--data", type=str,
        help="Path to custom ecosystem state JSON file",
    )
    parser.add_argument(
        "--events", type=str,
        help="Path to custom events JSON file",
    )
    parser.add_argument(
        "--api-key", type=str,
        help="Gemini API key (or set GEMINI_API_KEY env variable)",
    )

    args = parser.parse_args()

    # Load data
    snapshot = load_ecosystem_state(args.data)
    events = load_ecosystem_events(args.events)

    # Initialize client
    try:
        client = GeminiNarratorClient(api_key=args.api_key)
    except ValueError as e:
        print(f"❌ {e}")
        sys.exit(1)

    print("\n🐠 Marine Ecosystem Narration Prototype")
    print("   GSoC 2026 Entry Task — Catrobat / mARine\n")

    if args.mode == "interactive":
        interactive_mode(client, snapshot, events)

    elif args.mode == "narrate":
        print("⏳ Generating narration...")
        result = client.narrate(snapshot, events)
        print_narration(result)

    elif args.mode == "analyze":
        if not args.question:
            args.question = input("❓ Enter your question: ").strip()
        print("⏳ Analyzing...")
        result = client.analyze(snapshot, args.question, events)
        print_analysis(result)

    elif args.mode == "command":
        if not args.command:
            args.command = input("💬 Enter your command: ").strip()
        print("⏳ Parsing command...")
        result = client.parse_command(snapshot, args.command, events)
        is_valid, msg = validate_command(result, snapshot)
        print_command(result, is_valid, msg)


if __name__ == "__main__":
    main()
