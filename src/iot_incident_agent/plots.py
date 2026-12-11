"""Matplotlib charts: example incidents and the metrics dashboard."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from iot_incident_agent.benchmark import BenchRow
from iot_incident_agent.detect import Incident
from iot_incident_agent.synthetic import KINDS, InjectedIncident

# Match the dark demo page: --bg / --card / --accent / --bad / --muted
_BG = "#05070c"
_CARD = "#0a0f1a"
_ACCENT = "#6d9bff"
_BAD = "#e0707a"
_MUTED = "#98a3ba"
_FG = "#e9eef8"
_GRID = "#1a2236"


def _style_dark(ax) -> None:
    ax.set_facecolor(_CARD)
    ax.tick_params(colors=_MUTED, labelsize=8)
    for spine in ax.spines.values():
        spine.set_color(_GRID)
    ax.spines[["top", "right"]].set_visible(False)
    ax.yaxis.label.set_color(_MUTED)
    ax.xaxis.label.set_color(_MUTED)
    ax.title.set_color(_FG)


def plot_examples(
    telemetry: pd.DataFrame,
    detected: Sequence[Incident],
    truth: Sequence[InjectedIncident],
    path: Path,
    kinds: Sequence[str] = ("retry_storm", "battery_drain", "stuck_sensor"),
) -> None:
    """One panel per incident kind: signal, injected window (grey), detection (red)."""
    metric = {"retry_storm": "api_calls", "battery_drain": "battery_v", "stuck_sensor": "temp_c"}
    fig, axes = plt.subplots(len(kinds), 1, figsize=(10, 2.6 * len(kinds)), dpi=150)
    fig.patch.set_facecolor(_BG)
    for ax, kind in zip(axes, kinds, strict=True):
        t = next(t for t in truth if t.kind == kind)
        dev = telemetry[telemetry["device_id"] == t.device_id].copy()
        dev["ts"] = pd.to_datetime(dev["ts"])
        lo, hi = t.start - pd.Timedelta("1D"), t.end + pd.Timedelta("1D")
        win = dev[(dev["ts"] >= lo) & (dev["ts"] <= hi)]
        m = metric[kind]
        ax.plot(win["ts"], win[m], color=_ACCENT, lw=0.9)
        ax.axvspan(t.start, t.end, color=_MUTED, alpha=0.28, label="injected fault")
        for d in detected:
            if d.device_id == t.device_id and d.kind == kind:
                ax.axvspan(d.start, d.end, color=_BAD, alpha=0.28, label="detected incident")
        ax.set_title(
            f"{kind.replace('_', ' ')} on {t.device_id} ({m})",
            fontsize=10,
            loc="left",
            color=_FG,
        )
        _style_dark(ax)
        leg = ax.legend(loc="upper right", fontsize=8, frameon=True, framealpha=0.95)
        leg.get_frame().set_facecolor(_CARD)
        leg.get_frame().set_edgecolor(_GRID)
        for text in leg.get_texts():
            text.set_color(_FG)
    fig.tight_layout()
    fig.savefig(path, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)


def plot_dashboard(
    bench: Sequence[BenchRow],
    alerts_by_kind: dict[str, dict[str, int]],
    path: Path,
) -> None:
    """Precision / recall per detector and difficulty, plus alert volume by kind."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), dpi=150)
    fig.patch.set_facecolor(_BG)
    diffs = list(dict.fromkeys(r.difficulty for r in bench))
    dets = list(dict.fromkeys(r.detector for r in bench))
    width = 0.38
    colors = [_MUTED, _ACCENT]
    for ax, metric in zip(axes[:2], ("precision", "recall"), strict=True):
        for j, det in enumerate(dets):
            vals = [
                getattr(next(r for r in bench if r.difficulty == d and r.detector == det), metric)
                for d in diffs
            ]
            xs = [i + (j - 0.5) * width for i in range(len(diffs))]
            bars = ax.bar(xs, vals, width, color=colors[j], label=det)
            for b, v in zip(bars, vals, strict=True):
                ax.text(
                    b.get_x() + b.get_width() / 2,
                    v + 0.015,
                    f"{v:.2f}",
                    ha="center",
                    fontsize=8,
                    color=_FG,
                )
        ax.set_xticks(range(len(diffs)), diffs)
        ax.set_ylim(0, 1.12)
        ax.set_title(f"Event-level {metric} (mean of 10 seeds)", fontsize=10, color=_FG)
        _style_dark(ax)

    ax = axes[2]
    labels = list(KINDS)
    for j, det in enumerate(alerts_by_kind):
        vals = [alerts_by_kind[det].get(k, 0) for k in labels]
        xs = [i + (j - 0.5) * width for i in range(len(labels))]
        ax.bar(xs, vals, width, color=colors[j], label=det)
    ax.set_xticks(range(len(labels)), [k.replace("_", "\n") for k in labels], fontsize=8)
    ax.set_title("Alert volume by kind (demo fleet, seed 42)", fontsize=10, color=_FG)
    _style_dark(ax)
    handles, labels_ = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels_,
        loc="lower center",
        ncol=2,
        frameon=False,
        fontsize=9,
        labelcolor=_FG,
    )
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(path, facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)
