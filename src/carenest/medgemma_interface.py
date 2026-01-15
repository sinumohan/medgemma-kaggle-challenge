from __future__ import annotations

import hashlib
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional

from .agents import (
    PHYSICAL_RED_FLAGS,
    clinical_risk_assessment_agent,
    intent_routing_agent,
    mental_health_first_response_agent,
    triage_and_escalation_agent,
    care_plan_summary_agent,
)
from .schemas import (
    CarePlanSummary,
    CaregiverInput,
    ClinicalRiskOutput,
    MentalHealthOutput,
    RiskLevel,
    RoutingDecision,
    TriageOutput,
)
from .text import normalize_text


SIMULATION_NOTICE = "Simulation mode — production would use MedGemma weights"


@dataclass
class MedGemmaRun:
    routing: RoutingDecision
    clinical: Optional[ClinicalRiskOutput]
    mental: Optional[MentalHealthOutput]
    triage: TriageOutput
    summary: CarePlanSummary
    logs: List[str]


@dataclass
class LightweightOpenModelScorer:
    """
    A tiny deterministic "open model" surrogate:
    - linear keyword scoring (no external deps)
    - used only to conservatively *escalate* risk, never to down-rank
    """

    # Positive weights → more risk.
    weights: dict[str, float] = field(
        default_factory=lambda: {
            # clinical-ish
            "chest pain": 4.0,
            "shortness of breath": 4.0,
            "unresponsive": 6.0,
            "seizure": 6.0,
            "stroke": 6.0,
            "severe bleeding": 6.0,
            "head injury": 4.0,
            "fall": 2.0,
            "fever": 2.0,
            "confused": 2.0,
            "dizzy": 1.5,
            # mental-ish
            "suicidal": 6.0,
            "self harm": 6.0,
            "want to die": 6.0,
            "wants to die": 6.0,
            "violent": 6.0,
            "can't be calmed": 4.0,
            "panic": 2.0,
            "hopeless": 2.0,
            "crying": 1.5,
            "agitated": 1.5,
        }
    )

    def score(self, text: str) -> float:
        t = (text or "").lower()
        total = 0.0
        for k, w in self.weights.items():
            if k in t:
                total += w
        return total

    def suggest_level(self, score: float) -> RiskLevel:
        if score >= 6.0:
            return RiskLevel.high
        if score >= 2.0:
            return RiskLevel.moderate
        return RiskLevel.low


@dataclass
class MedGemmaInterface:
    """
    Simulation-first interface that mirrors "MedGemma reasoning" without requiring weights.

    Under the hood:
    - deterministic templates (prompt selection is logged)
    - rule-based reasoning (existing agent heuristics)
    - lightweight open model surrogate (deterministic linear scorer)

    Logs always include:
      "Simulation mode — production would use MedGemma weights"
    """

    enable_lightweight_open_model: bool = True
    scorer: LightweightOpenModelScorer = field(default_factory=LightweightOpenModelScorer)
    logs: List[str] = field(default_factory=list)

    def clear_logs(self) -> None:
        self.logs.clear()

    def _log(self, msg: str) -> None:
        self.logs.append(msg)

    def _template(self, name: str) -> None:
        # Make templates "real" (and therefore not dead weight): load deterministically and log a short fingerprint.
        p = Path("prompts") / f"{name}.md"
        if p.exists():
            content = p.read_text(encoding="utf-8")
            digest = hashlib.sha256(content.encode("utf-8")).hexdigest()[:10]
            first_line = (content.strip().splitlines() or [""])[0][:80]
            self._log(f"Template: {p.as_posix()} (deterministic, sha256[:10]={digest})")
            if first_line:
                self._log(f"Template preview: {first_line}")
        else:
            self._log(f"Template: prompts/{name}.md (missing; using built-in deterministic rules)")

    def _notice(self) -> None:
        self._log(SIMULATION_NOTICE)

    def run(self, x: CaregiverInput) -> MedGemmaRun:
        self.clear_logs()
        self._notice()

        # Routing is "Gemini in production" in your design, but we keep it deterministic here.
        self._template("router")
        routing = intent_routing_agent(x)
        routing.rationale.append(SIMULATION_NOTICE)

        clinical: Optional[ClinicalRiskOutput] = None
        mental: Optional[MentalHealthOutput] = None

        if routing.needs_clinical:
            self._template("clinical")
            clinical = clinical_risk_assessment_agent(x)
            self._maybe_escalate_clinical(x, clinical)

        if routing.needs_mental:
            self._template("mental")
            mental = mental_health_first_response_agent(x)
            self._maybe_escalate_mental(x, mental)

        self._template("triage")
        triage = triage_and_escalation_agent(x=x, routing=routing, clinical=clinical, mental=mental)
        triage.safety_notes.append(SIMULATION_NOTICE)
        triage.rationale.append(SIMULATION_NOTICE)

        self._template("summary")
        summary = care_plan_summary_agent(x=x, routing=routing, clinical=clinical, mental=mental, triage=triage)
        summary.decision_trace.append(SIMULATION_NOTICE)

        return MedGemmaRun(routing=routing, clinical=clinical, mental=mental, triage=triage, summary=summary, logs=list(self.logs))

    def _maybe_escalate_clinical(self, x: CaregiverInput, out: ClinicalRiskOutput) -> None:
        self._notice()
        if not self.enable_lightweight_open_model:
            self._log("Lightweight open model: disabled")
            out.safety_notes.append(SIMULATION_NOTICE)
            return

        # Deterministic scoring from observations/notes.
        text = normalize_text([x.free_text_notes, " ".join(x.physical_observations)])
        score = self.scorer.score(text)
        suggested = self.scorer.suggest_level(score)
        self._log(f"Lightweight open model: linear keyword scorer (deterministic), score={score:.2f}, suggests={suggested.value}")

        # Never de-escalate. Only bump up if suggested is higher.
        if suggested == RiskLevel.high and out.risk_level != RiskLevel.high:
            out.risk_level = RiskLevel.high
            out.risk_signals.append("Lightweight open model suggests high risk → conservative escalation.")
        elif suggested == RiskLevel.moderate and out.risk_level == RiskLevel.low:
            out.risk_level = RiskLevel.moderate
            out.risk_signals.append("Lightweight open model suggests moderate risk → conservative escalation.")

        out.safety_notes.append(SIMULATION_NOTICE)

    def _maybe_escalate_mental(self, x: CaregiverInput, out: MentalHealthOutput) -> None:
        self._notice()
        if not self.enable_lightweight_open_model:
            self._log("Lightweight open model: disabled")
            out.safety_notes.append(SIMULATION_NOTICE)
            return

        text = normalize_text([x.free_text_notes, " ".join(x.mental_behavioral_observations)])
        score = self.scorer.score(text)
        suggested = self.scorer.suggest_level(score)
        self._log(f"Lightweight open model: linear keyword scorer (deterministic), score={score:.2f}, suggests={suggested.value}")

        if suggested == RiskLevel.high and out.distress_level != RiskLevel.high:
            out.distress_level = RiskLevel.high
            out.escalation_triggers.append("Lightweight open model suggests high distress → conservative escalation.")
        elif suggested == RiskLevel.moderate and out.distress_level == RiskLevel.low:
            out.distress_level = RiskLevel.moderate
            out.distress_signals.append("Lightweight open model suggests moderate distress → conservative escalation.")

        # If clinical red flags appear in free text, mention safety.
        if any(flag in (x.free_text_notes or "").lower() for flag in PHYSICAL_RED_FLAGS):
            out.safety_notes.append("Possible physical red-flag language present; ensure clinical escalation is considered.")

        out.safety_notes.append(SIMULATION_NOTICE)


