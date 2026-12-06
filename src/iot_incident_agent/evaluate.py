"""Score detections against injected ground truth (event level)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import pandas as pd

from iot_incident_agent.detect import Incident
from iot_incident_agent.synthetic import KINDS, InjectedIncident


@dataclass(frozen=True)
class KindScore:
    kind: str
    injected: int
    detected: int
    true_positives: int
    precision: float
    recall: float
    median_delay_min: float | None


def _overlaps(d: Incident, t: InjectedIncident, slack: pd.Timedelta) -> bool:
    return (
        d.device_id == t.device_id
        and d.kind == t.kind
        and d.start <= t.end + slack
        and d.end >= t.start - slack
    )


def score(
    detected: Sequence[Incident],
    truth: Sequence[InjectedIncident],
    slack: str = "30min",
) -> list[KindScore]:
    sl = pd.Timedelta(slack)
    rows: list[KindScore] = []
    for kind in (*KINDS, "all"):
        d_k = [d for d in detected if kind in ("all", d.kind)]
        t_k = [t for t in truth if kind in ("all", t.kind)]
        matched_t = [t for t in t_k if any(_overlaps(d, t, sl) for d in d_k)]
        matched_d = [d for d in d_k if any(_overlaps(d, t, sl) for t in t_k)]
        delays = []
        for t in matched_t:
            first = min(d.start for d in d_k if _overlaps(d, t, sl))
            delays.append(max((first - t.start).total_seconds() / 60, 0.0))
        rows.append(
            KindScore(
                kind=kind,
                injected=len(t_k),
                detected=len(d_k),
                true_positives=len(matched_t),
                precision=len(matched_d) / len(d_k) if d_k else 1.0,
                recall=len(matched_t) / len(t_k) if t_k else 1.0,
                median_delay_min=float(pd.Series(delays).median()) if delays else None,
            )
        )
    return rows
