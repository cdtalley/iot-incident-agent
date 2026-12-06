from __future__ import annotations

import pandas as pd
import pytest

from iot_incident_agent import InjectedIncident, detect_incidents, make_fleet
from iot_incident_agent.detect import Incident


@pytest.fixture(scope="session")
def fleet() -> tuple[pd.DataFrame, list[InjectedIncident]]:
    return make_fleet(n_devices=20, days=10, seed=3)


@pytest.fixture(scope="session")
def detected(fleet) -> list[Incident]:
    return detect_incidents(fleet[0])
