from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from iot_incident_agent import DetectorConfig, detect_incidents, make_fleet
from iot_incident_agent.evaluate import score
from iot_incident_agent.synthetic import KINDS


def test_fleet_shape_and_ground_truth(fleet) -> None:
    telemetry, truth = fleet
    assert telemetry["device_id"].nunique() == 20
    assert len(truth) == 15
    assert {t.kind for t in truth} == set(KINDS)


def test_robust_detector_finds_every_injected_kind(fleet, detected) -> None:
    scores = {s.kind: s for s in score(detected, fleet[1])}
    assert scores["all"].recall == 1.0
    assert scores["all"].precision >= 0.95


def test_naive_baseline_is_noisier(fleet, detected) -> None:
    naive = detect_incidents(fleet[0], DetectorConfig(method="naive", z_threshold=3.0))
    assert len(naive) > len(detected)
    assert score(naive, fleet[1])[-1].precision < score(detected, fleet[1])[-1].precision


def test_clean_fleet_raises_no_incidents() -> None:
    telemetry, truth = make_fleet(n_devices=10, days=7, incident_share=0.0, seed=9)
    assert truth == []
    assert detect_incidents(telemetry) == []


def test_offline_gap_counts_missed_reports(fleet, detected) -> None:
    offline = [d for d in detected if d.kind == "offline"]
    assert offline
    assert all(d.extras["missed_reports"] == 12 for d in offline)


def test_stuck_sensor_not_double_reported_as_spike(fleet, detected) -> None:
    for s in (d for d in detected if d.kind == "stuck_sensor"):
        assert not any(
            d.kind == "temp_spike"
            and d.device_id == s.device_id
            and d.start <= s.end
            and s.start <= d.end
            for d in detected
        )


def test_retry_storm_has_excess_calls(detected) -> None:
    storms = [d for d in detected if d.kind == "retry_storm"]
    assert storms and all(d.excess_api_calls > 100 for d in storms)


def test_hard_difficulty_is_harder() -> None:
    tel, truth = make_fleet(n_devices=40, seed=1, difficulty="hard")
    naive = detect_incidents(tel, DetectorConfig(method="naive", z_threshold=3.0))
    robust = detect_incidents(tel)
    assert score(robust, truth)[-1].recall >= score(naive, truth)[-1].recall


def test_missing_columns_rejected() -> None:
    with pytest.raises(KeyError):
        detect_incidents(pd.DataFrame({"device_id": ["a"], "ts": [pd.Timestamp("2025-01-01")]}))


def test_unknown_difficulty_rejected() -> None:
    with pytest.raises(ValueError):
        make_fleet(difficulty="extreme")


def test_deterministic(fleet) -> None:
    again, _ = make_fleet(n_devices=20, days=10, seed=3)
    assert np.array_equal(again["api_calls"].to_numpy(), fleet[0]["api_calls"].to_numpy())
