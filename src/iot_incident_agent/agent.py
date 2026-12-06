"""Incident explanation agent.

The agent gathers facts with small deterministic tools, then asks an explainer to turn
them into a triage note. Two explainers ship:

* ``TemplateExplainer`` - rules and templates. No network, no API key, always available.
* ``OllamaExplainer``   - a local model via Ollama's HTTP API. Its output must parse as
  JSON with the expected fields; anything else falls back to the template, so the
  pipeline never breaks and never invents facts it was not given.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Protocol

import pandas as pd

from iot_incident_agent.cost import DEFAULT_PRICE_PER_1K, incident_cost
from iot_incident_agent.detect import Incident

SEVERITIES = ("low", "medium", "high", "critical")


@dataclass(frozen=True)
class Explanation:
    incident_id: str
    severity: str
    summary: str
    likely_cause: str
    actions: list[str]
    source: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


# --------------------------------------------------------------------------- tools


def incident_facts(
    inc: Incident,
    telemetry: pd.DataFrame,
    all_incidents: list[Incident],
    price_per_1k: float = DEFAULT_PRICE_PER_1K,
) -> dict[str, Any]:
    """Tool: every fact the explainer is allowed to use, as plain JSON-able values."""
    dev = telemetry[telemetry["device_id"] == inc.device_id]
    before = dev[pd.to_datetime(dev["ts"]) < inc.start].tail(96)
    cost = incident_cost(inc, price_per_1k)
    others = [o.kind for o in all_incidents if o.device_id == inc.device_id and o is not inc]
    return {
        "incident_id": f"{inc.device_id}:{inc.kind}:{inc.start:%Y%m%dT%H%M}",
        "device_id": inc.device_id,
        "kind": inc.kind,
        "metric": inc.metric,
        "start": f"{inc.start:%Y-%m-%d %H:%M}",
        "end": f"{inc.end:%Y-%m-%d %H:%M}",
        "duration_min": round(inc.duration_min),
        "peak_z": round(inc.peak_z, 1),
        "observed_mean": round(inc.observed_mean, 3),
        "expected_mean": round(inc.expected_mean, 3),
        "excess_api_calls": round(cost.excess_calls),
        "est_cost_usd": round(cost.usd, 2),
        "battery_v_last_day": round(float(before["battery_v"].mean()), 3) if len(before) else None,
        "rssi_dbm_last_day": round(float(before["rssi_dbm"].mean()), 1)
        if "rssi_dbm" in before and len(before)
        else None,
        "other_incidents_on_device": others,
        **{k: round(v, 3) for k, v in inc.extras.items()},
    }


# --------------------------------------------------------------------------- explainers


class Explainer(Protocol):
    name: str

    def explain(self, facts: dict[str, Any]) -> Explanation: ...


_PLAYBOOK: dict[str, tuple[str, str, list[str]]] = {
    "retry_storm": (
        "high",
        "API calls not explained by access-event volume; typical of a firmware retry loop "
        "or an expired credential being retried without backoff.",
        [
            "Check device logs for repeated auth or upload failures",
            "Confirm exponential backoff and a retry cap in firmware",
            "Rate-limit the device at the gateway until fixed",
        ],
    ),
    "battery_drain": (
        "medium",
        "Battery voltage fell well below its usual level; likely a failing cell, a radio "
        "stuck in high-power mode, or cold exposure.",
        [
            "Schedule a battery swap before the device browns out",
            "Compare radio wake counts against fleet peers",
        ],
    ),
    "stuck_sensor": (
        "low",
        "Temperature reported the exact same value for hours; real sensors always jitter, "
        "so the sensor or its driver has frozen.",
        ["Power-cycle the sensor remotely", "Flag readings in the window as invalid downstream"],
    ),
    "temp_spike": (
        "high",
        "Short, sharp temperature rise far outside the daily cycle; possible direct sun, "
        "nearby heat source, or electronics overheating.",
        ["Check enclosure placement and recent installs nearby", "Watch for repeat spikes"],
    ),
    "offline": (
        "medium",
        "Device stopped reporting and later resumed; points to power loss, a reboot loop or "
        "a connectivity gap.",
        [
            "Correlate with site power and carrier status for the window",
            "Check reboot counters after reconnect",
        ],
    ),
}


class TemplateExplainer:
    name = "template"

    def explain(self, facts: dict[str, Any]) -> Explanation:
        sev, cause, actions = _PLAYBOOK[facts["kind"]]
        if facts["kind"] == "retry_storm" and facts.get("est_cost_usd", 0) >= 0.5:
            sev = "critical" if sev == "high" else "high"
        parts = [
            f"{facts['device_id']} {facts['kind'].replace('_', ' ')} from {facts['start']} "
            f"to {facts['end']} ({facts['duration_min']} min)."
        ]
        if facts["kind"] in {"retry_storm", "temp_spike", "battery_drain"}:
            parts.append(
                f"{facts['metric']} averaged {facts['observed_mean']} vs an expected "
                f"{facts['expected_mean']} (peak robust z {facts['peak_z']})."
            )
        if facts["kind"] == "retry_storm":
            parts.append(
                f"{facts['excess_api_calls']:,} excess API calls, about "
                f"${facts['est_cost_usd']:.2f} at the assumed unit price."
            )
        if facts["kind"] == "offline":
            parts.append(f"Missed {int(facts.get('missed_reports', 0))} scheduled reports.")
        if facts["kind"] == "stuck_sensor":
            parts.append(f"Value frozen at {facts.get('stuck_value')} C.")
        return Explanation(
            facts["incident_id"], sev, " ".join(parts), cause, list(actions), self.name
        )


class OllamaExplainer:
    """Local LLM explainer. Falls back to ``TemplateExplainer`` on any failure."""

    def __init__(
        self,
        model: str = "llama3.2",
        host: str = "http://localhost:11434",
        timeout: float = 60.0,
    ) -> None:
        self.model, self.host, self.timeout = model, host.rstrip("/"), timeout
        self.name = f"ollama:{model}"
        self._fallback = TemplateExplainer()

    def _prompt(self, facts: dict[str, Any]) -> str:
        return (
            "You are an IoT reliability engineer writing a short triage note.\n"
            "Use ONLY the facts below. Do not invent numbers, devices or causes that the "
            "facts do not support.\n"
            'Reply with JSON: {"severity": one of ' + json.dumps(list(SEVERITIES)) + ", "
            '"summary": str, "likely_cause": str, "actions": [str, ...]}\n\n'
            f"FACTS:\n{json.dumps(facts, indent=2)}"
        )

    def _call(self, prompt: str) -> str:
        body = json.dumps(
            {"model": self.model, "prompt": prompt, "format": "json", "stream": False}
        ).encode()
        req = urllib.request.Request(
            f"{self.host}/api/generate", data=body, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return str(json.loads(resp.read())["response"])

    def explain(self, facts: dict[str, Any]) -> Explanation:
        try:
            data = json.loads(self._call(self._prompt(facts)))
            sev = str(data["severity"]).lower()
            actions = [str(a) for a in data["actions"]][:5]
            if sev not in SEVERITIES or not actions:
                raise ValueError("bad fields")
            return Explanation(
                facts["incident_id"],
                sev,
                str(data["summary"]),
                str(data["likely_cause"]),
                actions,
                self.name,
            )
        except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError):
            exp = self._fallback.explain(facts)
            return Explanation(**{**exp.to_dict(), "source": "template (ollama unavailable)"})


class IncidentAgent:
    """Gather facts with tools, then explain each incident with the chosen explainer."""

    def __init__(
        self, explainer: Explainer | None = None, price_per_1k: float = DEFAULT_PRICE_PER_1K
    ) -> None:
        self.explainer = explainer or TemplateExplainer()
        self.price_per_1k = price_per_1k

    def run(self, telemetry: pd.DataFrame, incidents: list[Incident]) -> list[Explanation]:
        out = []
        for inc in incidents:
            facts = incident_facts(inc, telemetry, incidents, self.price_per_1k)
            out.append(self.explainer.explain(facts))
        order = {s: i for i, s in enumerate(reversed(SEVERITIES))}
        return sorted(out, key=lambda e: (order[e.severity], e.incident_id))
