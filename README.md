# CareNest Assist (MedGemma Impact Challenge)

CareNest Assist is an **agentic, human-in-the-loop elder care decision support system** designed to be powered by **MedGemma** for safe clinical reasoning and conservative escalation.

## Motivation & problem statement

Elder care environments rely heavily on caregivers who are not clinically trained to observe, interpret, and respond to residents’ physical and mental health changes. Early warning signs—subtle changes in breathing, mobility, mood, or behavior—are often ambiguous and easy to miss, leading to delayed escalation and preventable harm.

At the same time, deploying fully autonomous medical AI systems is unsafe, unethical, and impractical in real-world care settings.

CareNest Assist addresses this gap by helping caregivers:
- **Interpret observations safely**
- **Identify potential clinical and mental health risk signals**
- **Decide appropriate next steps and escalation paths**

…without diagnosing, prescribing, or replacing medical professionals.

## Core idea

CareNest Assist is an **agentic workflow** designed to:
- **Support caregiver judgment, not override it**
- **Separate medical reasoning from control flow**
- **Escalate conservatively under uncertainty**

The system transforms unstructured caregiver observations into structured, explainable guidance while keeping humans firmly in control.

## Why MedGemma?

Healthcare AI requires:
- **Medical domain grounding**
- **Safety-first reasoning**
- **Explicit handling of uncertainty**

Generic LLMs are not optimized for this.

MedGemma is used as the core medical reasoning engine in CareNest Assist for:
- Interpreting clinical observations (e.g., symptoms, caregiver-reported changes)
- Recognizing mental and emotional distress patterns
- Synthesizing multi-signal risk assessments
- Supporting safe escalation decisions

The system is explicitly designed so that its medical intelligence depends on **MedGemma**, not generic LLM behavior.

## System overview

### Inputs (from caregivers)
- Resident demographics (optional)
- Known conditions (optional)
- Physical observations
- Mental/behavioral observations
- Free-text notes
- Caregiver concern flag

### Outputs (to caregivers)
- Risk signal highlights + missing info flags
- Conservative escalation recommendation
- Caregiver-friendly checklist
- SBAR-style handover notes
- Decision trace (explainability)

## High-level flow

- **(1) Intent routing**: determine whether to run clinical assessment, mental health assessment, or both
- **(2) Clinical risk assessment** (non-diagnostic): detect physical risk signals + missing info
- **(3) Mental health first-response** (non-diagnostic): detect distress cues + supportive actions + escalation triggers
- **(4) Triage & escalation**: combine signals, default conservatively
- **(5) Care plan summary**: checklist + handover notes + trace

## Agentic architecture

- **Intent Routing Agent**: non-diagnostic routing with explainable rationale
- **Clinical Risk Assessment Agent**: physical risk signals + missing data flags + risk level
- **Mental Health First-Response Agent**: distress signals + supportive actions + escalation triggers
- **Triage & Escalation Agent**: conservative escalation recommendation + immediate actions
- **Care Plan Summary Agent**: caregiver checklist + SBAR handover notes + decision trace

## Human-in-the-loop design (CareNest Assist is not autonomous)

Key safeguards:
- **No diagnoses**
- **No treatment recommendations**
- **No medication advice**
- **Caregiver always makes the final decision**

The system’s role is to support attention, reasoning, and escalation—not to replace clinical judgment.

## Implementation notes

### Repo structure
- `src/carenest/`: core logic (schemas, agents, `MedGemmaInterface`)
- `prompts/`: deterministic “template prompts” used for logging/fingerprinting
- `scenarios/`: synthetic scenario set for scenario-based testing
- `scripts/`: CLI runner

### Simulation mode (current)

This repo currently runs in **simulation mode** via `MedGemmaInterface`:
- **Deterministic templates** (loaded and fingerprinted from `prompts/*.md`)
- **Rule-based reasoning** (conservative heuristics)
- **Lightweight open model surrogate** (tiny deterministic keyword scorer that can only *escalate*, never de-escalate)

All runs log:
**“Simulation mode — production would use MedGemma weights”**

### Run locally

Simulation mode is **stdlib-only** (no required installs). Optionally create a venv:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 scripts/run_scenarios.py --show-trace --show-handover
```

### Run the notebook

Open `CareNest_Assist_Demo.ipynb` and run all cells. It will:
- Load synthetic scenarios (`scenarios/scenarios.json`)
- Run the full pipeline
- Show a simple results dashboard (table + scenario “cards”)

## Impact & future work

CareNest Assist demonstrates how MedGemma-powered agentic systems can meaningfully improve elder care workflows by:
- Reducing missed early warning signs
- Supporting non-clinical caregivers
- Encouraging timely escalation
- Preserving human control

Future extensions include:
- Longitudinal resident monitoring
- Caregiver feedback loops
- Policy-based escalation tuning
- Integration into real elder care platforms

## Conclusion

CareNest Assist shows how MedGemma can be used responsibly to build human-centered, agentic healthcare systems that are safe, explainable, and impactful.

By combining medical reasoning with conservative system design and explicit human oversight, this project aligns closely with the goals of the MedGemma Impact Challenge and highlights MedGemma’s potential to improve real-world healthcare decision support.

## License

CC BY 4.0 (see `LICENSE`).


