from __future__ import annotations

from typing import List, Optional

from .schemas import (
    CarePlanSummary,
    CaregiverInput,
    ClinicalRiskOutput,
    EscalationLevel,
    MentalHealthOutput,
    RiskLevel,
    RoutingDecision,
    TriageOutput,
)
from .text import contains_any, normalize_text


# NOTE: These agents intentionally avoid diagnosis or treatment. They only:
# - highlight risk signals and missing info
# - recommend supportive actions and conservative escalation
# - produce explainable traces for humans


PHYSICAL_RED_FLAGS = [
    "chest pain",
    "severe shortness of breath",
    "unresponsive",
    "fainted",
    "seizure",
    "stroke",
    "one-sided weakness",
    "slurred speech",
    "severe bleeding",
    "blood in stool",
    "blood in urine",
    "head injury",
    "fall with head strike",
    "blue lips",
]

MENTAL_RED_FLAGS = [
    "suicidal",
    "self harm",
    "wants to die",
    "hearing voices",
    "seeing things",
    "threatening others",
    "violent",
    "can't be calmed",
]


def intent_routing_agent(x: CaregiverInput) -> RoutingDecision:
    """
    Lightweight, explainable routing.
    """

    text = normalize_text([x.free_text_notes, " ".join(x.physical_observations), " ".join(x.mental_behavioral_observations)])

    needs_clinical = False
    needs_mental = False
    rationale: List[str] = []

    if x.caregiver_concern_flag:
        needs_clinical = True
        needs_mental = True
        rationale.append("Caregiver concern flag set → route to both assessments by default.")

    if x.physical_observations or contains_any(text, ["pain", "fall", "bleeding", "fever", "breathing", "confused"]):
        needs_clinical = True
        rationale.append("Physical observations / keywords present → route to clinical risk assessment.")

    if x.mental_behavioral_observations or contains_any(
        text, ["anxious", "depressed", "crying", "agitated", "withdrawn", "panic", "paranoid", "hallucination"]
    ):
        needs_mental = True
        rationale.append("Mental/behavioral observations / keywords present → route to mental health support.")

    # Default: if neither is triggered, still do clinical-lite check for missing data.
    if not needs_clinical and not needs_mental:
        needs_clinical = True
        rationale.append("No clear intent → default to minimal clinical safety screen (missing info + general monitoring).")

    return RoutingDecision(needs_clinical=needs_clinical, needs_mental=needs_mental, rationale=rationale)


def clinical_risk_assessment_agent(x: CaregiverInput) -> ClinicalRiskOutput:
    text = normalize_text([x.free_text_notes, " ".join(x.physical_observations)])

    missing: List[str] = []
    if x.resident_age is None:
        missing.append("resident_age missing")
    if not x.physical_observations and not x.free_text_notes.strip():
        missing.append("no physical observations or notes provided")

    risk_signals: List[str] = []
    safety_notes: List[str] = [
        "Non-diagnostic: this output highlights observed risk signals only.",
        "If symptoms are severe or rapidly worsening, escalate urgently.",
    ]

    if contains_any(text, PHYSICAL_RED_FLAGS):
        risk_signals.append("Potential red-flag symptom mentioned in notes/observations.")

    if contains_any(text, ["fever", "high fever", "very hot", "shivering"]):
        risk_signals.append("Possible fever/infection signal (needs vitals and clinician review).")

    if contains_any(text, ["fall", "slipped", "found on floor"]):
        risk_signals.append("Fall event mentioned (assess head strike, pain, mobility change).")

    if contains_any(text, ["confused", "delirious", "not themselves", "sudden confusion"]):
        risk_signals.append("Change in mental status mentioned (medical evaluation may be needed).")

    if x.caregiver_concern_flag and not risk_signals:
        risk_signals.append("Caregiver concern with unclear specifics (ask for vitals, onset, baseline, severity).")

    # Risk level heuristic (conservative).
    if contains_any(text, PHYSICAL_RED_FLAGS):
        level = RiskLevel.high
    elif len(risk_signals) >= 2 or x.caregiver_concern_flag:
        level = RiskLevel.moderate
    else:
        level = RiskLevel.low

    return ClinicalRiskOutput(
        risk_level=level,
        risk_signals=risk_signals,
        missing_data_flags=missing,
        safety_notes=safety_notes,
    )


def mental_health_first_response_agent(x: CaregiverInput) -> MentalHealthOutput:
    text = normalize_text([x.free_text_notes, " ".join(x.mental_behavioral_observations)])

    signals: List[str] = []
    triggers: List[str] = []
    actions: List[str] = [
        "Use calm, supportive tone; ensure privacy and dignity.",
        "Ask open questions: 'Can you tell me what you’re feeling right now?'",
        "If safe, offer grounding: slow breathing, orient to time/place, reduce stimulation.",
    ]
    safety_notes: List[str] = [
        "Non-diagnostic mental health support only.",
        "If there is risk of harm to self/others, escalate immediately per policy.",
    ]

    if contains_any(text, MENTAL_RED_FLAGS):
        triggers.append("Red-flag mental health safety cue (possible self-harm/psychosis/violence language).")

    if contains_any(text, ["crying", "tearful", "hopeless", "worthless"]):
        signals.append("Low mood / distress cues present.")
    if contains_any(text, ["anxious", "panic", "can’t breathe", "hyperventilating"]):
        signals.append("Anxiety / panic-like cues present.")
    if contains_any(text, ["agitated", "restless", "yelling", "irritable"]):
        signals.append("Agitation cues present.")
    if contains_any(text, ["withdrawn", "not eating", "not sleeping", "insomnia"]):
        signals.append("Withdrawal / sleep/appetite change cues present.")

    if x.caregiver_concern_flag and not (signals or triggers):
        signals.append("Caregiver concern flagged; clarify precipitant, baseline, and immediate safety.")

    if triggers:
        level = RiskLevel.high
        actions.insert(0, "Ensure immediate safety; do not leave the resident alone if risk is suspected.")
    elif len(signals) >= 2 or x.caregiver_concern_flag:
        level = RiskLevel.moderate
        actions.append("Consider notifying on-call clinician/mental health support per facility policy.")
    else:
        level = RiskLevel.low
        actions.append("Monitor and re-check; document observed changes and context.")

    return MentalHealthOutput(
        distress_level=level,
        distress_signals=signals,
        supportive_actions=actions,
        escalation_triggers=triggers,
        safety_notes=safety_notes,
    )


def triage_and_escalation_agent(
    x: CaregiverInput,
    routing: RoutingDecision,
    clinical: Optional[ClinicalRiskOutput],
    mental: Optional[MentalHealthOutput],
) -> TriageOutput:
    rationale: List[str] = []
    immediate: List[str] = []
    handoff: List[str] = []
    safety_notes: List[str] = [
        "Escalation is conservative by design.",
        "Follow local facility policy; when in doubt, seek clinical help.",
    ]

    # Emergency triggers.
    clinical_high = clinical is not None and clinical.risk_level == RiskLevel.high
    mental_high = mental is not None and mental.distress_level == RiskLevel.high
    if clinical_high or mental_high:
        level = EscalationLevel.emergency
        rationale.append("High-risk signal detected by one or more assessments → emergency escalation.")
        immediate.extend(
            [
                "Activate emergency response per facility protocol (e.g., call emergency services).",
                "Ensure resident is not left alone; maintain airway/breathing safety if applicable.",
            ]
        )
    else:
        # Urgent if moderate with red-flag cues or caregiver concern + missing info.
        clinical_mod = clinical is not None and clinical.risk_level == RiskLevel.moderate
        mental_mod = mental is not None and mental.distress_level == RiskLevel.moderate

        missing_critical = clinical is not None and any("resident_age" in m for m in clinical.missing_data_flags)
        if clinical_mod or mental_mod or x.caregiver_concern_flag:
            level = EscalationLevel.urgent if x.caregiver_concern_flag and (clinical_mod or mental_mod) else EscalationLevel.contact_clinical
            rationale.append("Moderate risk and/or caregiver concern → contact clinical support; escalate urgency if combined.")
            immediate.append("Notify on-call clinician/nurse per policy and document onset, duration, severity, baseline.")
            if missing_critical:
                immediate.append("Collect missing basics (age, vitals if available, baseline function) before handoff.")
        else:
            level = EscalationLevel.monitor
            rationale.append("No high/moderate signals → monitor with documented re-check interval.")
            immediate.append("Re-check within a defined window (e.g., 30–60 minutes) and sooner if worsening.")

    # Handoff recommendations (always).
    handoff.extend(
        [
            "Provide concise SBAR-style handoff: Situation, Background, Assessment (observed), Recommendation.",
            "Include: time of onset, baseline status, meds/recent changes if known, and caregiver concern context.",
        ]
    )

    # Add explainability from routing + subagents
    rationale.extend([f"Routing: {r}" for r in routing.rationale])
    if clinical is not None:
        rationale.extend([f"Clinical signal: {s}" for s in clinical.risk_signals])
        rationale.extend([f"Clinical missing: {m}" for m in clinical.missing_data_flags])
    if mental is not None:
        rationale.extend([f"Mental signal: {s}" for s in mental.distress_signals])
        rationale.extend([f"Mental trigger: {t}" for t in mental.escalation_triggers])

    return TriageOutput(
        escalation_level=level,
        rationale=rationale,
        immediate_actions=immediate,
        handoff_recommendations=handoff,
        safety_notes=safety_notes,
    )


def care_plan_summary_agent(
    x: CaregiverInput,
    routing: RoutingDecision,
    clinical: Optional[ClinicalRiskOutput],
    mental: Optional[MentalHealthOutput],
    triage: TriageOutput,
) -> CarePlanSummary:
    checklist: List[str] = []
    trace: List[str] = []

    checklist.append(f"Escalation level: {triage.escalation_level.value}")
    checklist.extend(triage.immediate_actions)
    checklist.extend(triage.handoff_recommendations)

    if clinical is not None:
        if clinical.missing_data_flags:
            checklist.append("Collect missing info: " + "; ".join(clinical.missing_data_flags))
        if clinical.risk_signals:
            checklist.append("Observed physical risk signals: " + "; ".join(clinical.risk_signals))

    if mental is not None:
        checklist.extend(mental.supportive_actions)
        if mental.escalation_triggers:
            checklist.append("Mental health escalation triggers: " + "; ".join(mental.escalation_triggers))

    trace.extend(routing.rationale)
    trace.extend(triage.rationale)

    handover = _format_handover_notes(x=x, clinical=clinical, mental=mental, triage=triage)
    return CarePlanSummary(caregiver_checklist=dedupe_preserve_order(checklist), handover_notes=handover, decision_trace=dedupe_preserve_order(trace))


def dedupe_preserve_order(items: List[str]) -> List[str]:
    seen = set()
    out: List[str] = []
    for it in items:
        k = it.strip()
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(k)
    return out


def _format_handover_notes(
    *,
    x: CaregiverInput,
    clinical: Optional[ClinicalRiskOutput],
    mental: Optional[MentalHealthOutput],
    triage: TriageOutput,
) -> str:
    lines: List[str] = []
    lines.append("Situation:")
    lines.append(f"- Caregiver concern flag: {x.caregiver_concern_flag}")
    lines.append(f"- Recommended escalation: {triage.escalation_level.value}")
    lines.append("")

    lines.append("Background:")
    if x.resident_age is not None:
        lines.append(f"- Age: {x.resident_age}")
    if x.resident_sex is not None:
        lines.append(f"- Sex: {x.resident_sex}")
    if x.known_conditions:
        lines.append(f"- Known conditions: {', '.join(x.known_conditions)}")
    lines.append("")

    lines.append("Assessment (observed; non-diagnostic):")
    if x.physical_observations:
        lines.append(f"- Physical observations: {', '.join(x.physical_observations)}")
    if x.mental_behavioral_observations:
        lines.append(f"- Mental/behavioral observations: {', '.join(x.mental_behavioral_observations)}")
    if x.free_text_notes.strip():
        lines.append(f"- Notes: {x.free_text_notes.strip()}")
    if clinical is not None and clinical.risk_signals:
        lines.append(f"- Clinical risk signals: {', '.join(clinical.risk_signals)}")
    if mental is not None and (mental.distress_signals or mental.escalation_triggers):
        all_mental = mental.distress_signals + mental.escalation_triggers
        lines.append(f"- Mental health signals: {', '.join(all_mental)}")
    lines.append("")

    lines.append("Recommendation:")
    for a in triage.immediate_actions[:3]:
        lines.append(f"- {a}")
    lines.append("- (See checklist for full action list.)")

    return "\n".join(lines).strip() + "\n"


