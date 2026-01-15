from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Literal


class RiskLevel(str, Enum):
    low = "low"
    moderate = "moderate"
    high = "high"


class EscalationLevel(str, Enum):
    monitor = "monitor"
    contact_clinical = "contact_clinical"
    urgent = "urgent"
    emergency = "emergency"


ResidentSex = Literal["female", "male", "intersex", "unknown"]


@dataclass
class CaregiverInput:
    """Caregiver-provided observations (non-diagnostic)."""

    resident_age: Optional[int] = None
    resident_sex: Optional[ResidentSex] = None
    known_conditions: List[str] = field(default_factory=list)

    physical_observations: List[str] = field(default_factory=list)
    mental_behavioral_observations: List[str] = field(default_factory=list)
    free_text_notes: str = ""

    caregiver_concern_flag: bool = False

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "CaregiverInput":
        age = d.get("resident_age", None)
        if age is not None:
            try:
                age = int(age)
            except Exception:
                age = None
            if age is not None and (age < 0 or age > 130):
                age = None

        sex = d.get("resident_sex", None)
        if sex is not None:
            sex = str(sex).lower()
            if sex not in ("female", "male", "intersex", "unknown"):
                sex = "unknown"

        def _list(key: str) -> List[str]:
            v = d.get(key, [])
            if v is None:
                return []
            if isinstance(v, list):
                return [str(x) for x in v if str(x).strip()]
            return [str(v)]

        return CaregiverInput(
            resident_age=age,
            resident_sex=sex,  # type: ignore[arg-type]
            known_conditions=_list("known_conditions"),
            physical_observations=_list("physical_observations"),
            mental_behavioral_observations=_list("mental_behavioral_observations"),
            free_text_notes=str(d.get("free_text_notes", "") or ""),
            caregiver_concern_flag=bool(d.get("caregiver_concern_flag", False)),
        )


@dataclass
class RoutingDecision:
    """Explainable, non-medical routing decision."""

    needs_clinical: bool
    needs_mental: bool
    rationale: List[str] = field(default_factory=list)


@dataclass
class ClinicalRiskOutput:
    risk_level: RiskLevel
    risk_signals: List[str] = field(default_factory=list)
    missing_data_flags: List[str] = field(default_factory=list)
    safety_notes: List[str] = field(default_factory=list)


@dataclass
class MentalHealthOutput:
    distress_level: RiskLevel
    distress_signals: List[str] = field(default_factory=list)
    supportive_actions: List[str] = field(default_factory=list)
    escalation_triggers: List[str] = field(default_factory=list)
    safety_notes: List[str] = field(default_factory=list)


@dataclass
class TriageOutput:
    escalation_level: EscalationLevel
    rationale: List[str] = field(default_factory=list)
    immediate_actions: List[str] = field(default_factory=list)
    handoff_recommendations: List[str] = field(default_factory=list)
    safety_notes: List[str] = field(default_factory=list)


@dataclass
class CarePlanSummary:
    caregiver_checklist: List[str] = field(default_factory=list)
    handover_notes: str = ""
    decision_trace: List[str] = field(default_factory=list)


