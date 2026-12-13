"""Build the static demo page for iot-incident-agent into site/.

Reads the committed output of `make demo` (docs/results.json and the charts in docs/).
Standard library only, so it runs in a plain Vercel build container with no install step.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from site_lib import (
    chart_card,
    code,
    fig_img,
    flow,
    hbar,
    page,
    section,
    stats,
    table,
    triage_note,
    write_site,
)

ROOT = Path(__file__).resolve().parent.parent
R = json.loads((ROOT / "docs/results.json").read_text())
B = {(b["difficulty"], b["detector"].split(" ")[0]): b for b in R["benchmark"]}
AL = R["alerts_by_detector"]
naive_alerts = sum(AL["naive z-score (|z| > 3)"].values())
robust_alerts = sum(AL["robust (seasonal + workload)"].values())
hard_r, hard_n = B[("hard", "robust")], B[("hard", "naive")]
battery = next(s for s in R["scores_seed"] if s["kind"] == "battery_drain")


def first_triage_note(report_text: str) -> dict[str, object]:
    """Pull the first triage note block from docs/incident_report.md."""
    # Single-line fields only; do not use DOTALL or "- .+" will swallow later notes.
    m = re.search(
        r"### \[(?P<sev>[A-Z]+)\] (?P<id>[^\n]+)\n\n"
        r"(?P<body>[^\n]+)\n\n"
        r"\*\*Likely cause:\*\* (?P<cause>[^\n]+)\n\n"
        r"\*\*Actions:\*\*\n(?P<actions>(?:- [^\n]+\n)+)",
        report_text,
    )
    if not m:
        raise SystemExit("no triage note found in docs/incident_report.md")
    actions = [
        line[2:].strip()
        for line in m.group("actions").strip().splitlines()
        if line.startswith("- ")
    ]
    return {
        "severity": m.group("sev"),
        "id": m.group("id").strip(),
        "body": m.group("body").strip(),
        "cause": m.group("cause").strip(),
        "actions": actions,
    }


NOTE = first_triage_note((ROOT / "docs/incident_report.md").read_text())

hero = stats(
    [
        (
            f'{R["detected_incidents"]}/{R["injected_incidents"]}',
            f'injected faults detected on the demo fleet ({R["devices"]} devices, {R["rows"]:,} rows), '
            "precision and recall 1.00",
        ),
        (
            f"{naive_alerts} to {robust_alerts}",
            "alerts raised for the same 30 faults: naive z-score vs seasonal and workload-aware detectors",
        ),
        (
            f'{hard_r["f1"]:.3f} vs {hard_n["f1"]:.3f}',
            "F1 on the hard fleet with subtler faults, robust vs naive (10 seeds)",
        ),
        (
            f'{hard_r["precision"]:.3f} / {hard_r["recall"]:.3f}',
            "precision / recall on the hard fleet for the robust detector (10 seeds)",
        ),
    ]
)

arch = flow(
    nodes={
        "tel": ("Telemetry", "CSV or synthetic fleet", 0, 0),
        "feat": ("Features", "15-min slot of day, events vs calls", 1, 0),
        "det": ("Four detectors", "seasonal z, workload residual, flatline, cadence gap", 2, 0),
        "inc": ("Incident grouping", "merge gaps, min duration, suppress shadowed", 2, 1),
        "tools": ("Agent tools", "facts, device context, cost estimate", 1, 1),
        "exp": ("Explainer", "template default, Ollama opt-in", 0, 1),
        "out": ("Report", "incident_report.md, results.json, charts", 0, 2),
    },
    edges=[
        ("tel", "feat", None),
        ("feat", "det", None),
        ("det", "inc", None),
        ("inc", "tools", None),
        ("tools", "exp", None),
        ("exp", "out", None),
    ],
    mobile_order=["tel", "feat", "det", "inc", "tools", "exp", "out"],
)

alert_svg = hbar(
    [("naive z-score", naive_alerts, "#e0707a"), ("robust detector", robust_alerts, "#6d9bff")],
    vmax=naive_alerts,
    title="Alerts raised for 30 real faults",
    fmt="{:.0f}",
    label_w=170,
)
f1_svg = hbar(
    [
        (f"{d}, {n}", B[(d, n)]["f1"], "#e0707a" if n == "naive" else "#6d9bff")
        for d in ("standard", "hard")
        for n in ("naive", "robust")
    ],
    vmax=1.0,
    title="F1 by detector and difficulty, mean of 10 seeds",
    fmt="{:.3f}",
    label_w=200,
)
kinds = [s for s in R["scores_seed"] if s["kind"] != "all"] + [
    s for s in R["scores_seed"] if s["kind"] == "all"
]
kind_tbl = table(
    ["Kind", "Injected", "Detected", "Precision", "Recall", "Median delay"],
    [
        [
            ("<strong>all</strong>" if k["kind"] == "all" else f'<code>{k["kind"]}</code>'),
            k["injected"],
            k["detected"],
            f'{k["precision"]:.2f}',
            f'{k["recall"]:.2f}',
            f'{k["median_delay_min"]:.0f} min' if k["kind"] != "all" else "",
        ]
        for k in kinds
    ],
    numeric=(1, 2, 3, 4, 5),
)
bench_tbl = table(
    ["Difficulty", "Detector", "Precision", "Recall", "F1"],
    [
        [
            b["difficulty"],
            (
                "<strong>robust (seasonal + workload)</strong>"
                if b["detector"].startswith("robust")
                else "naive z-score (|z| &gt; 3)"
            ),
            f'{b["precision"]:.3f}',
            f'{b["recall"]:.3f}',
            f'{b["f1"]:.3f}',
        ]
        for b in R["benchmark"]
    ],
    numeric=(2, 3, 4),
)
hr = hard_r["per_kind_recall"]
hn = hard_n["per_kind_recall"]

example_note = triage_note(
    title=f'[{NOTE["severity"]}] {NOTE["id"]}',
    meta="Example triage note from the committed demo report",
    body=NOTE["body"],
    cause=NOTE["cause"],
    actions=NOTE["actions"],
)

body = ""
body += section("plain", "In plain language", "<p>Companies with fleets of connected devices get flooded with alerts, and many of them are just normal busy-hour traffic. This project learns what normal looks like for each device at each time of day, flags only real problems such as a dying battery or a retry loop, and writes a short note with the likely cause and a dollar cost. On a synthetic fleet with 30 planted faults it raised 30 alerts and found all 30, where a basic alarm raised 89. An operations team gets fewer false alarms and a clear first step for each real one.</p>")
body += section(
    "what",
    "What it does",
    "<p>A fleet of battery-powered, cloud-connected devices fails in a few recurring ways: a firmware retry loop that hammers the API, a battery that collapses, a sensor that freezes, a device that drops off the network. "
    "A plain z-score alarm buries the real ones under noise from normal daily traffic.</p>"
    "<p>This project uses a dedicated detector per failure mode, each respecting the shape of the data: retry storms are API calls the access-event workload does not explain, battery and temperature are residuals from the median for the same 15-minute slot of day, "
    "a stuck sensor is an exact repeat for hours, and offline is a gap in timestamps. Each incident becomes a triage note whose numbers come from deterministic tools, so a language model, if one is used, only writes the prose. "
    "It runs fully offline with no API key.</p>",
)
body += section(
    "arch",
    "Architecture",
    arch,
    "A temperature spike that overlaps a stuck-sensor incident on the same device is suppressed in favor of the more specific diagnosis.",
)
body += section(
    "results",
    "Results",
    hero
    + f'<p>{R["devices"]} synthetic devices, 14 days at 15-minute resolution ({R["rows"]:,} rows), 30 injected faults (6 of each kind) with known ground truth.</p>'
    + "<h3>What a triage note looks like</h3>"
    + "<p class=\"sub\">One alert from the demo run. Kind, cause and dollar figure come from deterministic tools; the prose is the template explainer.</p>"
    + example_note
    + chart_card(
        "Alerts raised for 30 real faults (demo fleet, seed 42)",
        alert_svg,
        f'The naive detector raised {AL["naive z-score (|z| > 3)"]["retry_storm"]} retry-storm alarms on normal busy-hour traffic. The robust detector raised one alert per real fault.',
    )
    + kind_tbl
    + f"<p>The battery delay ({battery['median_delay_min']:.0f} min median) is expected: the injected drain ramps down over 12 hours, and the detector fires once the drop clears the noise floor.</p>"
    + "<h3>Benchmark: 10 seeds, two difficulty levels</h3>"
    + "<p>The hard fleet uses subtler faults: a 0.10 V battery drop instead of 0.45 V, 1.8 to 3x retry storms instead of 6 to 10x, a 3-hour stuck window instead of 8, and temperature spikes at 35% height.</p>"
    + chart_card("F1 by detector and difficulty", f1_svg)
    + bench_tbl
    + f'<p>On the hard fleet the robust detector misses some of the weakest retry storms (recall {hr["retry_storm"]:.3f} for that kind); the naive detector misses more of them ({hn["retry_storm"]:.3f}) and more than half of the small temperature spikes ({hn["temp_spike"]:.3f}).</p>'
    + f'<p><strong>Cost.</strong> The six retry storms produced {R["retry_storm_excess_calls"]:,} API calls the device workload does not explain, about ${R["retry_storm_cost_usd"]:.2f} at an assumed ${R["assumed_price_per_1k_calls"]:.2f} per 1,000 calls. The price is an assumption you set, not a measured bill.</p>'
    + fig_img("img/incidents.png", "Detected incidents on synthetic telemetry")
    + fig_img("img/dashboard.png", "Precision, recall and alert volume"),
    "All data is synthetic: a generated fleet with injected faults and known ground truth.",
    synthetic=True,
)
body += section(
    "run",
    "Run it",
    code(
        "git clone https://github.com/cdtalley/iot-incident-agent.git\n"
        "cd iot-incident-agent\n"
        "python -m venv .venv && source .venv/bin/activate\n"
        'pip install -e ".[dev]"\n\n'
        "make demo     # writes docs/results.json, charts and incident_report.md"
    )
    + "<p>A local Ollama model can write the triage narrative (opt-in); if it is missing or returns invalid JSON the pipeline falls back to the template explainer.</p>",
)

html_text = page(
    repo="iot-incident-agent",
    title="iot-incident-agent: detect, explain and cost incidents in device telemetry",
    tagline="Alerts that arrive labeled with a kind, a cause and a dollar figure, instead of a wall of z-score noise.",
    lede="Per-failure-mode detectors for IoT telemetry, a grounded triage note for each incident, and a cost estimate for wasted API traffic. Runs offline. All results are from a synthetic fleet with known faults.",
    sections=body,
    desc="IoT incident detection with per-failure-mode detectors, grounded triage notes and cost estimates. Synthetic data. By Drake Talley.",
    kicker="iot-incident-agent / live demo",
)
write_site(ROOT / "site", html_text, copy=[ROOT / "docs/incidents.png", ROOT / "docs/dashboard.png"])
print("wrote site/index.html", len(html_text), "bytes")
