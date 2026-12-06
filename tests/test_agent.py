from __future__ import annotations

import json
from pathlib import Path

import pytest

from iot_incident_agent.agent import (
    SEVERITIES,
    IncidentAgent,
    OllamaExplainer,
    TemplateExplainer,
    incident_facts,
)
from iot_incident_agent.cli import main
from iot_incident_agent.cost import fleet_cost


def test_template_explains_every_incident(fleet, detected) -> None:
    notes = IncidentAgent(TemplateExplainer()).run(fleet[0], detected)
    assert len(notes) == len(detected)
    assert all(n.severity in SEVERITIES and n.actions and n.source == "template" for n in notes)


def test_facts_are_json_serializable(fleet, detected) -> None:
    facts = incident_facts(detected[0], fleet[0], detected)
    json.dumps(facts)
    assert facts["device_id"] == detected[0].device_id


def test_ollama_unreachable_falls_back_to_template(fleet, detected) -> None:
    explainer = OllamaExplainer(host="http://127.0.0.1:9", timeout=0.5)
    note = IncidentAgent(explainer).run(fleet[0], detected[:1])[0]
    assert note.source == "template (ollama unavailable)"


def test_ollama_valid_json_is_used(monkeypatch: pytest.MonkeyPatch, fleet, detected) -> None:
    explainer = OllamaExplainer()
    payload = {"severity": "High", "summary": "s", "likely_cause": "c", "actions": ["a"]}
    monkeypatch.setattr(explainer, "_call", lambda prompt: json.dumps(payload))
    note = IncidentAgent(explainer).run(fleet[0], detected[:1])[0]
    assert (note.source, note.severity) == ("ollama:llama3.2", "high")


@pytest.mark.parametrize("bad", ["not json", '{"severity": "apocalyptic", "actions": ["x"]}'])
def test_ollama_bad_output_falls_back(monkeypatch, fleet, detected, bad: str) -> None:
    explainer = OllamaExplainer()
    monkeypatch.setattr(explainer, "_call", lambda prompt: bad)
    note = IncidentAgent(explainer).run(fleet[0], detected[:1])[0]
    assert note.source.startswith("template")


def test_fleet_cost_scales_with_price(detected) -> None:
    storms = [d for d in detected if d.kind == "retry_storm"]
    a, b = fleet_cost(storms, 0.40), fleet_cost(storms, 0.80)
    assert b.usd == pytest.approx(2 * a.usd)


def test_cli_scan_and_demo(tmp_path: Path, fleet) -> None:
    csv = tmp_path / "telemetry.csv"
    fleet[0].to_csv(csv, index=False)
    out = tmp_path / "notes.json"
    assert main(["scan", str(csv), "--json", str(out)]) == 0
    assert json.loads(out.read_text())

    assert main(["demo", "--out", str(tmp_path / "docs"), "--bench-seeds", "2"]) == 0
    for name in ("incidents.png", "dashboard.png", "incident_report.md", "results.json"):
        assert (tmp_path / "docs" / name).exists()
