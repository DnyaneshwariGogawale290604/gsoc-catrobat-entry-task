# 🐠 Marine Ecosystem Narration Prototype — GSoC 2026 Entry Task

**Project:** Gemini-Powered Ecosystem Narration and Analysis Interface  
**Organization:** International Catrobat Association (Catrobat)  
**Applicant:** Dnyaneshwari Gogawale  
**Task:** [Entry Task — Gemini-Powered Ecosystem Narration](https://aiotsonline.github.io/GSOC/projects/2026/02_gemini_powered_ecosystem_narration/task.html)

---

## Task Requirements

> *"Using a small sample dataset (CSV/JSON with simple events), write a script that produces a 2–4 sentence summary. Include the prompt you would use (or mock) and a README describing how to run the script."*

This prototype **exceeds the minimum requirements** by implementing three modes (narration, causal analysis, NL spawning), structured output via Pydantic schemas, command validation, and 58 unit tests.

---

## Quick Start

### Prerequisites
- Python 3.9+
- A Google Gemini API key ([Get one free](https://aistudio.google.com/apikey))

### Installation

```bash
git clone https://github.com/DnyaneshwariGogawale290604/gsoc-catrobat-entry-task.git
cd gsoc-catrobat-entry-task
pip3 install -r requirements.txt
```

### Set your API key

```bash
export GEMINI_API_KEY="your-api-key-here"
```

### Run the script

```bash
# Generate a 2-4 sentence narration from ecosystem JSON data
python3 main.py --mode narrate

# Interactive mode — try all three features
python3 main.py

# Causal analysis
python3 main.py --mode analyze --question "Why are the clownfish declining?"

# Natural-language command parsing
python3 main.py --mode command --command "Spawn 5 dolphins near the coral reef"
```

### Run tests (no API key needed)

```bash
python3 -m pytest tests/ -v
```

---

## Sample Output (Mock — no API key required)

### Narration Mode
```
🎙️ ECOSYSTEM NARRATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
The coral reef ecosystem is showing signs of thermal stress.
Water temperature has risen to 29.3°C — above the 28°C 
bleaching threshold for many coral species. The sea anemone 
health has declined to 45%, directly impacting the 18 remaining
clownfish that depend on them for shelter. Meanwhile, moray eels 
are exploiting this vulnerability, with successful predation 
events recorded as clownfish lose protective shelter.

🔑 Key Insight: Temperature-driven coral stress is cascading 
   through the food web via symbiotic relationship disruption.
📊 Confidence: 87%
```

### Causal Analysis Mode
```
🔍 CAUSAL ANALYSIS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Question: "Why are the clownfish declining?"

📌 OBSERVATION: Clownfish population dropped from 23 to 18 (-21.7%)
🔴 CAUSE: Water temperature increase (27.1°C → 29.3°C)
⚙️ MECHANISM: Rising temperature → anemone bleaching (health 45%) → 
   shelter loss → increased predation by moray eels
🔮 PREDICTION: Without temperature reduction, clownfish population 
   may drop below 10 within 2 simulation cycles
```

---

## Project Structure

```
entry_task/
├── main.py                    # CLI entry point (interactive + direct modes)
├── requirements.txt           # google-genai, pydantic, flask, pytest
├── README.md                  # This file
├── src/
│   ├── __init__.py
│   ├── schemas.py             # 12 Pydantic models for ecosystem data + Gemini responses
│   ├── prompt_builder.py      # 3-tier prompt assembly (system/context/task)
│   ├── gemini_client.py       # Gemini API integration with structured output
│   └── validator.py           # Command validation: species whitelist, count limits
├── data/
│   ├── ecosystem_state.json   # Sample reef ecosystem: 7 species, env variables, food web
│   └── ecosystem_events.json  # 5 recent simulation events (predation, bleaching, etc.)
└── tests/
    ├── __init__.py
    ├── test_schemas.py        # 19 tests — data model validation
    ├── test_prompt_builder.py # 15 tests — prompt assembly
    └── test_validator.py      # 24 tests — command safety validation
```

## Prompt Used

The prompt follows a **3-tier architecture**:

1. **System Prompt** (persistent persona): Defines "MarineNarrator" — an expert marine biologist narrating for students aged 12-18. Includes strict grounding rules preventing hallucination.

2. **Context Prompt** (per-request state): Dynamically built from ecosystem JSON — species population table, environmental conditions, food web relationships, recent events, and alerts.

3. **Task Prompt** (mode-specific): Instructions for narration, causal analysis, or command parsing.

See `src/prompt_builder.py` for the complete prompt implementation.

## Key Design Decisions

1. **Structured Output (Pydantic):** All Gemini responses are constrained to schemas — no raw text parsing.
2. **Anti-Hallucination:** Low temperature (0.2-0.3), explicit grounding rules, confidence scores.
3. **Command Validation:** Species whitelist, count limits, ecological plausibility warnings.
4. **Delta Detection:** Change-hashing to minimize API calls (only narrate on meaningful changes).

## Tests

```
58 passed in 0.17s ✅
```

All tests run without an API key — they validate schemas, prompts, and validation logic.

---

## License

AGPL-3.0 — consistent with the mARine project license.
