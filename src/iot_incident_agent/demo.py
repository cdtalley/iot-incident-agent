"""End-to-end demo: simulate a fleet, detect, explain, cost and benchmark."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from iot_incident_agent.agent import Explainer, IncidentAgent, OllamaExplainer, TemplateExplainer
from iot_incident_agent.benchmark import DETECTORS, run_benchmark
from iot_incident_agent.cost import fleet_cost
from iot_incident_agent.detect import detect_incidents
from iot_incident_agent.evaluate import score
from iot_incident_agent.plots import plot_dashboard, plot_examples
from iot_incident_agent.report import render_report
from iot_incident_agent.synthetic import make_fleet


def run_demo(
    out_dir: str | Path = "docs",
    seed: int = 42,
    llm: str = "none",
    model: str = "llama3.2",
    bench_seeds: int = 10,
) -> dict[str, object]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    telemetry, truth = make_fleet(seed=seed)
    robust_cfg = DETECTORS["robust (seasonal + workload)"]
    incidents = detect_incidents(telemetry, robust_cfg)
    scores = score(incidents, truth)

    explainer: Explainer = OllamaExplainer(model=model) if llm == "ollama" else TemplateExplainer()
    notes = IncidentAgent(explainer).run(telemetry, incidents)
    cost = fleet_cost([i for i in incidents if i.kind == "retry_storm"])

    bench = run_benchmark(seeds=range(bench_seeds))
    alerts = {
        name: dict(Counter(i.kind for i in detect_incidents(telemetry, cfg)))
        for name, cfg in DETECTORS.items()
    }

    plot_examples(telemetry, incidents, truth, out / "incidents.png")
    plot_dashboard(bench, alerts, out / "dashboard.png")
    (out / "incident_report.md").write_text(render_report(notes, scores, cost))

    summary: dict[str, object] = {
        "devices": int(telemetry["device_id"].nunique()),
        "rows": len(telemetry),
        "injected_incidents": len(truth),
        "detected_incidents": len(incidents),
        "scores_seed": [
            {
                "kind": s.kind,
                "injected": s.injected,
                "detected": s.detected,
                "precision": round(s.precision, 3),
                "recall": round(s.recall, 3),
                "median_delay_min": s.median_delay_min,
            }
            for s in scores
        ],
        "retry_storm_excess_calls": round(cost.excess_calls),
        "retry_storm_cost_usd": round(cost.usd, 2),
        "assumed_price_per_1k_calls": cost.price_per_1k,
        "explainer": explainer.name,
        "explanation_sources": dict(Counter(n.source for n in notes)),
        "alerts_by_detector": alerts,
        "benchmark": [
            {
                "difficulty": r.difficulty,
                "detector": r.detector,
                "precision": round(r.precision, 3),
                "recall": round(r.recall, 3),
                "f1": round(r.f1, 3),
                "per_kind_recall": {k: round(v, 3) for k, v in r.per_kind_recall.items()},
            }
            for r in bench
        ],
        "bench_seeds": bench_seeds,
        "seed": seed,
    }
    (out / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary
