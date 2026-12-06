"""Markdown incident report."""

from __future__ import annotations

from collections.abc import Sequence

from iot_incident_agent.agent import Explanation
from iot_incident_agent.cost import CostEstimate
from iot_incident_agent.evaluate import KindScore


def render_report(
    notes: Sequence[Explanation], scores: Sequence[KindScore], cost: CostEstimate
) -> str:
    lines = [
        "# Fleet incident report (synthetic data)",
        "",
        f"Incidents: {len(notes)} | retry-storm waste: {cost.excess_calls:,.0f} API calls "
        f"(~${cost.usd:.2f} at an assumed ${cost.price_per_1k:.2f} per 1k calls)",
        "",
        "## Detection quality vs injected ground truth",
        "",
        "| Kind | Injected | Detected | Precision | Recall | Median delay (min) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for s in scores:
        delay = "n/a" if s.median_delay_min is None else f"{s.median_delay_min:.0f}"
        lines.append(
            f"| {s.kind} | {s.injected} | {s.detected} | {s.precision:.2f} | {s.recall:.2f} "
            f"| {delay} |"
        )
    lines += ["", "## Triage notes", ""]
    for n in notes:
        lines += [
            f"### [{n.severity.upper()}] {n.incident_id}",
            "",
            n.summary,
            "",
            f"**Likely cause:** {n.likely_cause}",
            "",
            "**Actions:**",
            *[f"- {a}" for a in n.actions],
            "",
            f"_Explainer: {n.source}_",
            "",
        ]
    return "\n".join(lines)
