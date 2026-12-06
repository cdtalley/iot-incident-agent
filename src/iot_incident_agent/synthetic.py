"""Synthetic telemetry for a fleet of battery-powered, cloud-connected access devices.

Each device reports every 15 minutes:

* ``battery_v``      - slow discharge plus noise
* ``temp_c``         - daily cycle plus noise
* ``rssi_dbm``       - cellular signal strength
* ``access_events``  - door or lock events, busy in business hours and quieter on weekends
* ``api_calls``      - heartbeats plus event uploads; this is what the cloud bill scales with

Five incident types are injected with known ground truth so detection can be scored.
All data is synthetic.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

FREQ = "15min"
STEPS_PER_DAY = 96
KINDS: tuple[str, ...] = ("battery_drain", "stuck_sensor", "retry_storm", "offline", "temp_spike")


@dataclass(frozen=True)
class InjectedIncident:
    device_id: str
    kind: str
    start: pd.Timestamp
    end: pd.Timestamp


def _device_series(rng: np.random.Generator, ts: pd.DatetimeIndex) -> pd.DataFrame:
    n = len(ts)
    hour = ts.hour.to_numpy() + ts.minute.to_numpy() / 60
    weekday = ts.day_of_week.to_numpy() < 5

    battery = rng.uniform(3.05, 3.2) - np.linspace(0, rng.uniform(0.02, 0.05), n)
    battery = battery + rng.normal(0, 0.006, n)

    temp = rng.uniform(17, 24) + 4.0 * np.sin((hour - 9) / 24 * 2 * np.pi) + rng.normal(0, 0.35, n)
    rssi = rng.uniform(-82, -62) + rng.normal(0, 2.5, n)

    busy = np.exp(-0.5 * ((hour - 13) / 3.2) ** 2)
    rate = rng.uniform(0.6, 2.2) * (0.15 + 2.5 * busy * np.where(weekday, 1.0, 0.35))
    events = rng.poisson(rate)
    api = 4 + 2 * events + rng.poisson(1.0, n)

    return pd.DataFrame(
        {
            "ts": ts,
            "battery_v": battery.round(3),
            "temp_c": temp.round(2),
            "rssi_dbm": rssi.round(1),
            "access_events": events,
            "api_calls": api,
        }
    )


# Injection strength. "hard" uses subtler faults that sit closer to normal noise.
DIFFICULTY: dict[str, dict[str, float]] = {
    "standard": {"drop_v": 0.45, "stuck_pts": 32, "storm_lo": 6.0, "storm_hi": 10.0, "spike": 1.0},
    "hard": {"drop_v": 0.10, "stuck_pts": 12, "storm_lo": 1.8, "storm_hi": 3.0, "spike": 0.35},
}


def _inject(
    df: pd.DataFrame,
    kind: str,
    start: int,
    rng: np.random.Generator,
    level: dict[str, float],
) -> tuple[pd.DataFrame, int]:
    """Apply one fault to a device frame and return (frame, end_index)."""
    if kind == "battery_drain":
        ramp, hold = 48, 96
        end = start + ramp + hold
        d = level["drop_v"]
        drop = np.concatenate([np.linspace(0, d, ramp), np.full(hold, d)])
        df.loc[start : end - 1, "battery_v"] -= drop
    elif kind == "stuck_sensor":
        end = start + int(level["stuck_pts"])
        df.loc[start : end - 1, "temp_c"] = df.at[start, "temp_c"]
    elif kind == "retry_storm":
        end = start + 16
        mult = rng.uniform(level["storm_lo"], level["storm_hi"])
        df.loc[start : end - 1, "api_calls"] = (df.loc[start : end - 1, "api_calls"] * mult).round()
    elif kind == "temp_spike":
        end = start + 8
        bump = np.array([6, 12, 18, 20, 20, 18, 12, 6], dtype=float) * level["spike"]
        df.loc[start : end - 1, "temp_c"] += bump
    elif kind == "offline":
        end = start + 12
        df = df.drop(index=range(start, end))
    else:  # pragma: no cover - guarded by KINDS
        raise ValueError(kind)
    return df, end


def make_fleet(
    n_devices: int = 40,
    days: int = 14,
    incident_share: float = 0.75,
    seed: int = 42,
    start: str = "2025-03-03",
    difficulty: str = "standard",
) -> tuple[pd.DataFrame, list[InjectedIncident]]:
    """Return (telemetry, ground_truth). At most one injected incident per device."""
    if difficulty not in DIFFICULTY:
        raise ValueError(f"difficulty must be one of {sorted(DIFFICULTY)}")
    level = DIFFICULTY[difficulty]
    rng = np.random.default_rng(seed)
    ts = pd.date_range(start, periods=days * STEPS_PER_DAY, freq=FREQ)
    n_incident = round(n_devices * incident_share)
    kinds = [KINDS[i % len(KINDS)] for i in range(n_incident)]
    rng.shuffle(kinds)

    frames: list[pd.DataFrame] = []
    truth: list[InjectedIncident] = []
    for i in range(n_devices):
        device = f"dev-{i:03d}"
        df = _device_series(rng, ts)
        if i < n_incident:
            kind = kinds[i]
            s = int(rng.integers(2 * STEPS_PER_DAY, (days - 2) * STEPS_PER_DAY))
            df, e = _inject(df, kind, s, rng, level)
            truth.append(InjectedIncident(device, kind, ts[s], ts[e - 1]))
        df.insert(0, "device_id", device)
        frames.append(df)
    telemetry = pd.concat(frames, ignore_index=True)
    return telemetry, truth
