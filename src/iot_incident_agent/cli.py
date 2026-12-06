"""Command line interface.

iot-incident-agent demo --out docs [--llm ollama --model llama3.2]
iot-incident-agent scan telemetry.csv [--json incidents.json]
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from iot_incident_agent.agent import Explainer, IncidentAgent, OllamaExplainer, TemplateExplainer
from iot_incident_agent.cost import DEFAULT_PRICE_PER_1K
from iot_incident_agent.detect import DetectorConfig, detect_incidents


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="iot-incident-agent", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    demo = sub.add_parser("demo", help="run the synthetic fleet demo and write docs/")
    demo.add_argument("--out", type=Path, default=Path("docs"))
    demo.add_argument("--seed", type=int, default=42)
    demo.add_argument("--bench-seeds", type=int, default=10)
    demo.add_argument("--llm", choices=["none", "ollama"], default="none")
    demo.add_argument("--model", default="llama3.2")

    scan = sub.add_parser("scan", help="detect and explain incidents in a telemetry CSV")
    scan.add_argument("path", type=Path)
    scan.add_argument("--z", type=float, default=5.0)
    scan.add_argument("--llm", choices=["none", "ollama"], default="none")
    scan.add_argument("--model", default="llama3.2")
    scan.add_argument("--json", type=Path)
    scan.add_argument(
        "--price", type=float, default=DEFAULT_PRICE_PER_1K, help="assumed USD per 1,000 API calls"
    )
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.cmd == "demo":
        from iot_incident_agent.demo import run_demo

        summary = run_demo(args.out, args.seed, args.llm, args.model, args.bench_seeds)
        print(
            json.dumps(
                {
                    k: summary[k]
                    for k in (
                        "devices",
                        "rows",
                        "injected_incidents",
                        "detected_incidents",
                        "explainer",
                    )
                },
                indent=2,
            )
        )
        print(f"Artifacts written to {args.out}/")
        return 0

    telemetry = pd.read_csv(args.path, parse_dates=["ts"])
    incidents = detect_incidents(telemetry, DetectorConfig(z_threshold=args.z))
    explainer: Explainer = (
        OllamaExplainer(model=args.model) if args.llm == "ollama" else TemplateExplainer()
    )
    notes = IncidentAgent(explainer, price_per_1k=args.price).run(telemetry, incidents)
    for n in notes:
        print(f"[{n.severity.upper():8}] {n.summary}")
    if args.json:
        args.json.write_text(json.dumps([n.to_dict() for n in notes], indent=2) + "\n")
    return 0
