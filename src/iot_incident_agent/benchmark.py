"""Multi-seed benchmark: robust detector vs a naive global z-score baseline."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from iot_incident_agent.detect import DetectorConfig, detect_incidents
from iot_incident_agent.evaluate import score
from iot_incident_agent.synthetic import KINDS, make_fleet

DETECTORS: dict[str, DetectorConfig] = {
    "naive z-score (|z| > 3)": DetectorConfig(method="naive", z_threshold=3.0),
    "robust (seasonal + workload)": DetectorConfig(method="robust", z_threshold=5.0),
}


@dataclass(frozen=True)
class BenchRow:
    difficulty: str
    detector: str
    precision: float
    recall: float
    f1: float
    per_kind_recall: dict[str, float]


def run_benchmark(
    seeds: Sequence[int] = range(10),
    difficulties: Sequence[str] = ("standard", "hard"),
    n_devices: int = 40,
) -> list[BenchRow]:
    rows: list[BenchRow] = []
    for diff in difficulties:
        fleets = [make_fleet(n_devices=n_devices, seed=s, difficulty=diff) for s in seeds]
        for name, cfg in DETECTORS.items():
            prec, rec = [], []
            kind_rec: dict[str, list[float]] = {k: [] for k in KINDS}
            for tel, truth in fleets:
                scores = {s.kind: s for s in score(detect_incidents(tel, cfg), truth)}
                prec.append(scores["all"].precision)
                rec.append(scores["all"].recall)
                for k in KINDS:
                    kind_rec[k].append(scores[k].recall)
            p, r = float(np.mean(prec)), float(np.mean(rec))
            f1 = 2 * p * r / (p + r) if p + r else 0.0
            rows.append(
                BenchRow(diff, name, p, r, f1, {k: float(np.mean(v)) for k, v in kind_rec.items()})
            )
    return rows
