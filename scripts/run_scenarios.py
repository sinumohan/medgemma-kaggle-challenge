from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _ensure_src_on_path() -> None:
    src = _repo_root() / "src"
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))


def load_scenarios(path: Path) -> List[Dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    scenarios = data.get("scenarios", [])
    if not isinstance(scenarios, list):
        raise ValueError("Expected 'scenarios' to be a list in JSON.")
    return scenarios


def render_table(rows: List[Dict[str, Any]], cols: List[str]) -> str:
    def fmt(v: Any) -> str:
        if v is None:
            return ""
        return str(v)

    widths: Dict[str, int] = {}
    for c in cols:
        widths[c] = max(len(c), *(len(fmt(r.get(c, ""))) for r in rows))

    def line(sep: str = "  ") -> str:
        return sep.join(c.ljust(widths[c]) for c in cols)

    out = [line()]
    for r in rows:
        out.append("  ".join(fmt(r.get(c, "")).ljust(widths[c]) for c in cols))
    return "\n".join(out)


def run_one_scenario(s: Dict[str, Any]) -> Dict[str, Any]:
    from carenest.schemas import CaregiverInput
    from carenest.medgemma_interface import MedGemmaInterface, SIMULATION_NOTICE

    x = CaregiverInput.from_dict(s["caregiver_input"])
    med = MedGemmaInterface(enable_lightweight_open_model=True)
    out = med.run(x)

    return {
        "id": s.get("id", ""),
        "title": s.get("title", ""),
        "needs_clinical": out.routing.needs_clinical,
        "needs_mental": out.routing.needs_mental,
        "clinical_risk": getattr(out.clinical, "risk_level", None),
        "mental_distress": getattr(out.mental, "distress_level", None),
        "escalation": out.triage.escalation_level.value,
        "routing_rationale": " | ".join(out.routing.rationale),
        "top_actions": " | ".join(out.summary.caregiver_checklist[:4]),
        "decision_trace": out.summary.decision_trace,
        "handover_notes": out.summary.handover_notes,
        "simulation_notice": SIMULATION_NOTICE,
        "simulation_logs": out.logs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run CareNest Assist synthetic scenarios.")
    parser.add_argument(
        "--scenarios",
        type=str,
        default=str(_repo_root() / "scenarios" / "scenarios.json"),
        help="Path to JSON scenarios file.",
    )
    parser.add_argument("--show-trace", action="store_true", help="Print full decision trace per scenario.")
    parser.add_argument("--show-handover", action="store_true", help="Print SBAR-style handover notes per scenario.")
    args = parser.parse_args()

    _ensure_src_on_path()

    scenario_path = Path(args.scenarios).expanduser().resolve()
    scenarios = load_scenarios(scenario_path)

    rows: List[Dict[str, Any]] = []
    for s in scenarios:
        rows.append(run_one_scenario(s))

    cols = [
        "id",
        "title",
        "needs_clinical",
        "needs_mental",
        "clinical_risk",
        "mental_distress",
        "escalation",
        "routing_rationale",
        "top_actions",
    ]
    print(render_table(rows, cols))

    if args.show_trace or args.show_handover:
        for r in rows:
            print("\n" + "=" * 80)
            print(f"{r['id']}: {r['title']}")
            print(f"\n{r.get('simulation_notice')}")
            print("\nSimulation logs:")
            for line in r.get("simulation_logs", [])[:20]:
                print(f"- {line}")
            if args.show_trace:
                print("\nDecision trace:")
                for t in r["decision_trace"]:
                    print(f"- {t}")
            if args.show_handover:
                print("\nHandover notes:")
                print(r["handover_notes"])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())


