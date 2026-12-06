"""Translate wasted API traffic into an estimated cloud cost.

The unit price is an assumption you pass in (default: $0.40 per 1,000 requests, in the
range of typical managed IoT/API gateway list prices). Swap in your own contract rate.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from iot_incident_agent.detect import Incident

DEFAULT_PRICE_PER_1K = 0.40


@dataclass(frozen=True)
class CostEstimate:
    excess_calls: float
    usd: float
    price_per_1k: float


def incident_cost(inc: Incident, price_per_1k: float = DEFAULT_PRICE_PER_1K) -> CostEstimate:
    return CostEstimate(
        inc.excess_api_calls, inc.excess_api_calls / 1000 * price_per_1k, price_per_1k
    )


def fleet_cost(
    incidents: Sequence[Incident], price_per_1k: float = DEFAULT_PRICE_PER_1K
) -> CostEstimate:
    calls = sum(i.excess_api_calls for i in incidents)
    return CostEstimate(calls, calls / 1000 * price_per_1k, price_per_1k)
