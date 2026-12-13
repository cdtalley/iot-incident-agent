# iot-incident-agent

**[Live demo: https://iot-incident-agent.vercel.app](https://iot-incident-agent.vercel.app)** (results from this repo's committed synthetic-data run)

[![Live demo page: top of the page, desktop](docs/demo-screenshot.png)](https://iot-incident-agent.vercel.app)

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)
![Runs offline](https://img.shields.io/badge/LLM-optional%20(Ollama)-lightgrey)

**Detect, explain and cost incidents in IoT device telemetry. Runs fully offline with no API key; a local Ollama model can write the triage narrative.**

A fleet of battery-powered, cloud-connected devices fails in a handful of recurring ways: a firmware retry loop that hammers the API, a battery that collapses, a sensor that freezes, a device that drops off the network. Each one costs money or uptime, and a plain z-score alarm buries the real ones under noise from normal daily traffic. This project detects those failure modes with methods that respect the shape of the data, turns each incident into a grounded triage note, and puts a dollar figure on the wasted API traffic.

![Detected incidents on synthetic telemetry](docs/incidents.png)

## In plain language

Companies with fleets of connected devices get flooded with alerts, and many of them are just normal busy-hour traffic. This project learns what normal looks like for each device at each time of day, flags only real problems such as a dying battery or a retry loop, and writes a short note with the likely cause and a dollar cost. On a synthetic fleet with 30 planted faults it raised 30 alerts and found all 30, where a basic alarm raised 89. An operations team gets fewer false alarms and a clear first step for each real one.

## Production context

At SentriLock (2022–2025), Drake Talley owned the data science and analytics on IoT device telemetry and access-event data. That production work delivered **50% lower cloud cost, 80% fewer failures, and 35% less downtime**.

Those are results from production work, not from this repository. Everything in [Results](#results-synthetic-data) and the [Metrics dashboard](#metrics-dashboard) below comes from running this code on synthetic data.

## Design decisions

- The default detector (`detect.py`, method `"robust"`) scores battery and temperature against a seasonal residual, and API calls against the device's own event workload. A single global z-score treats a busy hour as a fault.
- Nearby anomalous windows are merged into one incident, and alerts shadowed by a stronger fault on the same device are suppressed, so one failure does not become a page per window.

---

## System design

```mermaid
flowchart LR
    A[Telemetry CSV or<br/>synthetic fleet] --> B[Ingest<br/>per-device sort,<br/>schema check]
    B --> C[Features<br/>15-min slot of day,<br/>events vs API calls,<br/>rolling range, cadence gaps]
    C --> D1[Seasonal robust z<br/>battery, temperature]
    C --> D2[Workload residual<br/>API calls not explained<br/>by access events]
    C --> D3[Flatline rule<br/>stuck sensor]
    C --> D4[Cadence gap rule<br/>offline]
    D1 & D2 & D3 & D4 --> E[Incident grouping<br/>merge short gaps,<br/>min duration,<br/>suppress shadowed alerts]
    E --> F[Agent tools<br/>incident_facts,<br/>device context,<br/>cost estimate]
    F --> G{Explainer}
    G -->|default| G1[Template playbook]
    G -->|--llm ollama| G2[Local Ollama model<br/>JSON-validated,<br/>falls back to template]
    G1 & G2 --> H[Outputs<br/>incident_report.md,<br/>results.json, charts,<br/>JSON notes]
```

**Tradeoffs I chose**

| Decision | Why | What it costs |
|---|---|---|
| Robust statistics (median, MAD) over learned models | Works per device from day one with no training set, and a few hours of incident cannot drag the baseline along with it | Less adaptive to slow regime changes than a forecasting model |
| A dedicated detector per failure mode | Each alert arrives already labeled with a kind and a cause, which is what an on-call engineer needs | New failure modes need a new rule or detector |
| Model API calls against access events instead of against time | Retry storms are calls *with no work behind them*, which is also exactly the wasted part of the cloud bill | Assumes events and calls are both reported; devices without event counts fall back to seasonal-only |
| Deterministic tools feed the agent, the LLM only writes prose | Every number in a triage note comes from code, so the model cannot invent a figure | Notes are less free-form than an unconstrained LLM |
| Template explainer is the default, Ollama is opt-in | Runs in CI, offline and with no keys; a broken or missing model never breaks the pipeline | Template notes are formulaic |
| Event-level scoring with 30 minutes of slack | Matches how incidents are actually triaged (one ticket per event, not per point) | Does not reward exact boundary placement |

## Detection approach

| Failure mode | Method | Why this method |
|---|---|---|
| **Retry storm** | Per device, fit `api_calls ~ a + b * access_events` with one round of trimming, then flag residuals above robust z 5 for at least 3 of the points in a window | Normal traffic follows the event workload, so busy afternoons are not anomalies. Calls the workload cannot explain are. |
| **Battery drain** | Residual from the median for the same 15-minute slot of day, scaled by MAD; flag robust z below -5 | The median per slot is unaffected by a single bad day, and MAD ignores the outliers that a standard deviation would absorb |
| **Temperature spike** | Same seasonal robust residual, flag robust z above 5 | Removes the daily heating cycle so a 2 PM high is not confused with a fault |
| **Stuck sensor** | Rolling 8-point (2 hour) window where max equals min | Real analog sensors always jitter; an exact repeat for hours is a frozen sensor or driver |
| **Offline** | Gap between reports longer than 2 reporting intervals | Missing data is the signal, so it is detected from timestamps rather than values |

Points are grouped into incidents per device and metric: runs separated by 4 or fewer quiet points are merged, and runs with fewer than 3 flagged points are dropped. A stuck sensor drifts away from the daily cycle and can also look like a spike, so a temperature spike that overlaps a stuck-sensor incident on the same device is suppressed in favor of the more specific diagnosis.

**Baseline for comparison.** The benchmark runs the same pipeline with a naive detector that uses a plain z-score against each device's global mean (|z| > 3), the default many teams start with.

## Results (synthetic data)

All data is **synthetic**: 40 devices, 14 days at 15-minute resolution (53,688 rows), with 30 injected faults (6 of each kind) and known ground truth. Numbers below are produced by `make demo` and saved to [`docs/results.json`](docs/results.json).

**Demo fleet (seed 42), robust detector**

| Kind | Injected | Detected | Precision | Recall | Median delay |
|---|---:|---:|---:|---:|---:|
| battery_drain | 6 | 6 | 1.00 | 1.00 | 105 min |
| stuck_sensor | 6 | 6 | 1.00 | 1.00 | 0 min |
| retry_storm | 6 | 6 | 1.00 | 1.00 | 0 min |
| offline | 6 | 6 | 1.00 | 1.00 | 0 min |
| temp_spike | 6 | 6 | 1.00 | 1.00 | 0 min |
| **all** | **30** | **30** | **1.00** | **1.00** | |

The battery delay is expected: the injected drain ramps down over 12 hours, and the detector fires once the drop clears the noise floor.

**Benchmark: 10 seeds, two difficulty levels** (the *hard* fleet uses subtler faults: a 0.10 V battery drop instead of 0.45 V, 1.8 to 3x retry storms instead of 6 to 10x, a 3-hour stuck window instead of 8, and temperature spikes at 35% height)

| Difficulty | Detector | Precision | Recall | F1 |
|---|---|---:|---:|---:|
| standard | naive z-score (\|z\| > 3) | 0.349 | 1.000 | 0.518 |
| standard | **robust (seasonal + workload)** | **1.000** | **1.000** | **1.000** |
| hard | naive z-score (\|z\| > 3) | 0.311 | 0.817 | 0.451 |
| hard | **robust (seasonal + workload)** | **1.000** | **0.967** | **0.983** |

On the hard fleet the robust detector misses some of the weakest retry storms (recall 0.833 for that kind); the naive detector misses more of them (0.650) and more than half of the small temperature spikes (0.433).

**Cost.** The six retry storms in the demo fleet produced **6,058 API calls** that the device workload does not explain, about **$2.42** at an assumed $0.40 per 1,000 calls. The price is an assumption you set (`scan --price` or `IncidentAgent(price_per_1k=...)`), not a measured bill; across a real fleet of thousands of devices this is the line item that compounds.

**Triage notes.** The agent wrote 30 notes (1 critical, 11 high, 12 medium, 6 low) with the template explainer. See [`docs/incident_report.md`](docs/incident_report.md).

## Metrics dashboard

Generated by the demo from the benchmark above and the seed-42 demo fleet.

![Precision, recall and alert volume](docs/dashboard.png)

- **Precision and recall**: mean over 10 seeds per difficulty level.
- **Alert volume**: incidents raised on the demo fleet. The naive detector raised **89 alerts** for 30 real faults, 65 of them retry-storm alarms on normal busy-hour traffic. The robust detector raised **30**, one per real fault.

## Quickstart

```bash
git clone https://github.com/cdtalley/iot-incident-agent.git
cd iot-incident-agent
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

make demo         # or: python -m iot_incident_agent demo --out docs
```

With a local model (optional, needs [Ollama](https://ollama.com) running):

```bash
ollama pull llama3.2
make demo-ollama  # or: python -m iot_incident_agent demo --llm ollama --model llama3.2
```

If Ollama is not reachable or returns anything that is not valid JSON with the expected fields, each note falls back to the template and is labeled `template (ollama unavailable)`. The committed demo output uses the template explainer; the Ollama path is covered by tests with a mocked model response and an unreachable host.

Scan your own telemetry (columns: `device_id, ts, battery_v, temp_c, access_events, api_calls`, optional `rssi_dbm`):

```bash
iot-incident-agent scan telemetry.csv --json notes.json --price 0.40
```

From Python:

```python
from iot_incident_agent import detect_incidents, make_fleet
from iot_incident_agent.agent import IncidentAgent

telemetry, truth = make_fleet(seed=7)
incidents = detect_incidents(telemetry)
for note in IncidentAgent().run(telemetry, incidents)[:3]:
    print(note.severity, note.summary)
```

## Project structure

```
iot-incident-agent/
├── src/iot_incident_agent/
│   ├── synthetic.py   # fleet simulator with five injectable fault types
│   ├── detect.py      # seasonal robust z, workload residual, flatline, gaps, grouping
│   ├── evaluate.py    # event-level precision, recall and detection delay
│   ├── benchmark.py   # multi-seed robust vs naive comparison
│   ├── cost.py        # excess API calls to dollars
│   ├── agent.py       # fact tools, template and Ollama explainers, IncidentAgent
│   ├── report.py      # markdown incident report
│   ├── plots.py       # incident panels and metrics dashboard
│   ├── demo.py        # end-to-end demo that writes docs/
│   └── cli.py         # `iot-incident-agent demo` and `scan`
├── tests/             # 19 pytest tests: detectors, agent fallbacks, CLI, demo artifacts
├── docs/              # generated charts, report and results.json
├── Makefile
└── pyproject.toml
```

## Development

```bash
make test    # pytest
make lint    # ruff check + ruff format --check
```

## Limitations

- Thresholds are fixed per run. Production use would tune them per device class and track alert fatigue over time.
- Synthetic faults are cleaner than real ones. Real fleets mix failure modes (a retry storm that drains the battery), which this detector would report as two linked incidents.
- The cost model only counts API calls. Storage, egress and truck rolls are not modeled.

## License

MIT. Built by [Drake Talley](https://github.com/cdtalley).
