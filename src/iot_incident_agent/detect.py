"""Seasonal-robust anomaly detection and incident grouping.

Per device and metric, the expected value is the median for that 15-minute slot of
the day across the whole window, and the scale is the MAD of the residuals. Both
statistics are robust, so a few hours of incident do not drag the baseline with them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from iot_incident_agent.synthetic import FREQ

_MAD_TO_SD = 1.4826


@dataclass(frozen=True)
class DetectorConfig:
    z_threshold: float = 5.0
    min_points: int = 3
    merge_gap: int = 4
    flatline_window: int = 8
    offline_factor: float = 2.0
    freq: str = FREQ
    method: str = "robust"  # "robust" (seasonal + workload model) or "naive" (global z-score)


@dataclass
class Incident:
    device_id: str
    kind: str
    metric: str
    start: pd.Timestamp
    end: pd.Timestamp
    n_points: int
    peak_z: float
    observed_mean: float
    expected_mean: float
    excess_api_calls: float = 0.0
    extras: dict[str, float] = field(default_factory=dict)

    @property
    def duration_min(self) -> float:
        step = 15.0
        return (self.end - self.start).total_seconds() / 60 + step


# metric, direction -> incident kind
_RULES: dict[tuple[str, int], str] = {
    ("api_calls", 1): "retry_storm",
    ("temp_c", 1): "temp_spike",
    ("battery_v", -1): "battery_drain",
}


def _seasonal_residual(df: pd.DataFrame, metric: str) -> tuple[pd.Series, pd.Series, pd.Series]:
    slot = df["ts"].dt.hour * 4 + df["ts"].dt.minute // 15
    expected = df.groupby(slot)[metric].transform("median")
    resid = df[metric] - expected
    mad = float((resid - resid.median()).abs().median())
    scale = max(mad * _MAD_TO_SD, 1e-6)
    return resid / scale, expected, resid


def _naive_residual(df: pd.DataFrame, metric: str) -> tuple[pd.Series, pd.Series]:
    """Baseline for comparison: plain z-score against the device's global mean."""
    mean = float(df[metric].mean())
    sd = max(float(df[metric].std()), 1e-6)
    return (df[metric] - mean) / sd, pd.Series(mean, index=df.index)


def _workload_residual(df: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """API calls the device's own event workload does not explain.

    Fits ``api_calls ~ a + b * access_events`` per device with one round of trimming
    so incident points do not bend the fit. A retry storm shows up as calls with no
    matching events, which is also exactly the part of the cloud bill that is waste.
    """
    x = df["access_events"].to_numpy(dtype=float)
    y = df["api_calls"].to_numpy(dtype=float)
    keep = np.ones(len(y), dtype=bool)
    a = b = 0.0
    for _ in range(2):
        b, a = np.polyfit(x[keep], y[keep], 1)
        resid = y - (a + b * x)
        mad = np.median(np.abs(resid[keep] - np.median(resid[keep])))
        keep = np.abs(resid) <= 4 * max(mad * _MAD_TO_SD, 1e-6)
    expected = pd.Series(a + b * x, index=df.index)
    resid = df["api_calls"] - expected
    mad = float(np.median(np.abs(resid[keep] - np.median(resid[keep]))))
    return resid / max(mad * _MAD_TO_SD, 1e-6), expected


def _runs(mask: np.ndarray, merge_gap: int, min_points: int) -> list[tuple[int, int]]:
    """Contiguous True runs (inclusive index pairs), merging runs split by short gaps."""
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    runs: list[list[int]] = [[int(idx[0]), int(idx[0])]]
    for i in idx[1:]:
        if i - runs[-1][1] <= merge_gap + 1:
            runs[-1][1] = int(i)
        else:
            runs.append([int(i), int(i)])
    out = []
    for a, b in runs:
        if int(mask[a : b + 1].sum()) >= min_points:
            out.append((a, b))
    return out


def _detect_device(df: pd.DataFrame, cfg: DetectorConfig) -> list[Incident]:
    device = str(df["device_id"].iat[0])
    df = df.sort_values("ts").reset_index(drop=True)
    found: list[Incident] = []

    if cfg.method == "naive":
        api_z, api_exp = _naive_residual(df, "api_calls")
    else:
        api_z, api_exp = _workload_residual(df)

    for (metric, direction), kind in _RULES.items():
        if metric == "api_calls":
            z, expected = api_z, api_exp
        elif cfg.method == "naive":
            z, expected = _naive_residual(df, metric)
        else:
            z, expected, _ = _seasonal_residual(df, metric)
        mask = (direction * z.to_numpy()) > cfg.z_threshold
        for a, b in _runs(mask, cfg.merge_gap, cfg.min_points):
            window = slice(a, b + 1)
            obs = df[metric].iloc[window]
            exp = expected.iloc[window]
            inc = Incident(
                device_id=device,
                kind=kind,
                metric=metric,
                start=df["ts"].iat[a],
                end=df["ts"].iat[b],
                n_points=b - a + 1,
                peak_z=float(np.abs(z.iloc[window]).max()),
                observed_mean=float(obs.mean()),
                expected_mean=float(exp.mean()),
            )
            api_excess = df["api_calls"].iloc[window] - api_exp.iloc[window]
            inc.excess_api_calls = float(api_excess.clip(lower=0).sum())
            if metric == "battery_v":
                inc.extras["min_battery_v"] = float(obs.min())
            found.append(inc)

    # Stuck sensor: a natural temperature signal never repeats exactly for hours.
    temp = df["temp_c"]
    roll = temp.rolling(cfg.flatline_window)
    flat = ((roll.max() - roll.min()).fillna(1.0) == 0).to_numpy()
    flat_mask = np.zeros(len(df), dtype=bool)
    for i in np.flatnonzero(flat):
        flat_mask[i - cfg.flatline_window + 1 : i + 1] = True
    for a, b in _runs(flat_mask, 0, cfg.flatline_window):
        val = float(temp.iat[a])
        found.append(
            Incident(
                device,
                "stuck_sensor",
                "temp_c",
                df["ts"].iat[a],
                df["ts"].iat[b],
                b - a + 1,
                0.0,
                val,
                float(temp.median()),
                extras={"stuck_value": val},
            )
        )

    # Offline: gaps in the reporting cadence.
    step = pd.Timedelta(cfg.freq)
    gaps = df["ts"].diff()
    for i in np.flatnonzero((gaps > cfg.offline_factor * step).to_numpy()):
        last_seen, back = df["ts"].iat[i - 1], df["ts"].iat[i]
        missing = round((back - last_seen) / step) - 1
        found.append(
            Incident(
                device,
                "offline",
                "heartbeat",
                last_seen + step,
                back - step,
                missing,
                0.0,
                0.0,
                1.0,
                extras={"missed_reports": float(missing)},
            )
        )
    return _suppress_shadowed(found)


def _suppress_shadowed(found: list[Incident]) -> list[Incident]:
    """A stuck sensor drifts away from the daily cycle and can look like a spike.
    When both fire on the same device and window, keep the more specific diagnosis."""
    stuck = [i for i in found if i.kind == "stuck_sensor"]
    keep = []
    for inc in found:
        shadowed = inc.kind == "temp_spike" and any(
            s.start <= inc.end and inc.start <= s.end for s in stuck
        )
        if not shadowed:
            keep.append(inc)
    return keep


def detect_incidents(
    telemetry: pd.DataFrame, config: DetectorConfig | None = None
) -> list[Incident]:
    """Detect incidents across a fleet. ``telemetry`` needs ``device_id`` and ``ts``."""
    cfg = config or DetectorConfig()
    required = {"device_id", "ts", "battery_v", "temp_c", "api_calls"}
    missing = required - set(telemetry.columns)
    if missing:
        raise KeyError(f"telemetry is missing columns: {sorted(missing)}")
    df = telemetry.copy()
    df["ts"] = pd.to_datetime(df["ts"])
    incidents: list[Incident] = []
    for _, g in df.groupby("device_id", sort=True):
        incidents.extend(_detect_device(g, cfg))
    incidents.sort(key=lambda i: (i.start, i.device_id))
    return incidents
