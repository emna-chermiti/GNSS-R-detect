"""Plotly figures built only from backend frame data."""

from __future__ import annotations

from typing import Any

import numpy as np
import plotly.graph_objects as go
from plotly.io import templates

from dashboard.backend.config import HEALTH
from dashboard.backend.signal_model import RciResult
from dashboard.backend.source import Frame

# Restrained instrument palette. Direct is cyan; reflected is amber; blue is the
# secondary quantity; green/amber/red are state colours only; cyan is selection.
DIRECT = "#22d3ee"
REFLECTED = "#fbbf24"
BLUE = "#60a5fa"
GREEN = "#34d399"
AMBER = "#fbbf24"
RED = "#f87171"
MUTED = "#7c8aa5"
GRID = "#1a2a3e"
BORDER = "#263b55"
CARD = "#09131e"
TEXT = "#e8f0fa"

PLOT_CONFIG = {
    "displayModeBar": False,
    "responsive": True,
    "scrollZoom": False,
}

_SHARED_TEMPLATE = go.layout.Template(
    layout=go.Layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Inter, Segoe UI, Roboto, Arial, sans-serif",
            color=TEXT,
            size=10,
        ),
        title=dict(font=dict(size=11, color=TEXT), x=0.0),
        margin=dict(l=6, r=10, t=24, b=8),
        hovermode="x unified",
        hoverlabel=dict(
            bgcolor=CARD,
            bordercolor=BORDER,
            font=dict(
                family="JetBrains Mono, Cascadia Mono, Consolas, monospace",
                size=9,
                color=TEXT,
            ),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.015,
            x=0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=MUTED, size=9),
        ),
        xaxis=dict(
            showgrid=True,
            gridcolor=GRID,
            gridwidth=0.5,
            zeroline=False,
            linecolor=BORDER,
            linewidth=0.5,
            tickfont=dict(
                color=MUTED,
                size=8,
                family="JetBrains Mono, Cascadia Mono, Consolas, monospace",
            ),
            title=dict(font=dict(color=MUTED, size=8)),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=GRID,
            gridwidth=0.5,
            zeroline=False,
            linecolor=BORDER,
            linewidth=0.5,
            tickfont=dict(
                color=MUTED,
                size=8,
                family="JetBrains Mono, Cascadia Mono, Consolas, monospace",
            ),
            title=dict(font=dict(color=MUTED, size=8)),
        ),
    )
)

templates["gnssr_instrument"] = _SHARED_TEMPLATE
DEFAULT_TEMPLATE = "gnssr_instrument"


def _apply(fig: go.Figure, height: int, legend: bool = True) -> go.Figure:
    """Apply the shared compact chart layout."""
    fig.update_layout(
        template=DEFAULT_TEMPLATE,
        height=height,
        showlegend=legend,
        uirevision="gnssr",
    )
    return fig


def _empty(fig: go.Figure, text: str) -> go.Figure:
    """Add a quiet empty-state annotation."""
    fig.add_annotation(
        text=text,
        showarrow=False,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        font=dict(color=MUTED, size=9),
    )
    return fig


def _window(history: list[dict[str, Any]], window_s: int | None) -> list[dict[str, Any]]:
    """Return the history rows inside the selected time window."""
    if not history or not window_s:
        return history
    cutoff = float(history[-1]["time_s"]) - float(window_s)
    return [row for row in history if float(row["time_s"]) >= cutoff]


def _minutes(rows: list[dict[str, Any]]) -> list[float]:
    """Return simulated time in minutes for chart axes."""
    return [float(row["time_s"]) / 60.0 for row in rows]


def snr_history_figure(
    history: list[dict[str, Any]],
    window_s: int | None = None,
    low_snr_db: float = HEALTH["low_snr_db"],
) -> go.Figure:
    """Plot direct and reflected channel SNR over simulated time."""
    rows = _window(history, window_s)
    x = _minutes(rows)
    direct = [float(row["direct_snr_db"]) for row in rows]
    reflected = [float(row["reflected_snr_db"]) for row in rows]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x,
            y=direct,
            mode="lines",
            name="Direct",
            line=dict(color=DIRECT, width=1.6),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=reflected,
            mode="lines",
            name="Reflected",
            line=dict(color=REFLECTED, width=1.6),
        )
    )
    fig.add_hline(y=low_snr_db, line_dash="dot", line_color=AMBER, line_width=0.8)
    if not rows:
        _empty(fig, "Waiting for correlation data")
    fig.update_xaxes(title_text="Simulated time (min)")
    fig.update_yaxes(title_text="SNR (dB)")
    return _apply(fig, 236)


def channel_quality_figure(
    frame: Frame,
    low_snr_db: float = HEALTH["low_snr_db"],
    full_snr_db: float = HEALTH["snr_full_db"],
) -> go.Figure:
    """Plot the current direct and reflected SNR against configured limits."""
    direct = float(frame.signal.direct_snr_db)
    reflected = float(frame.signal.reflected_snr_db)
    values = [reflected, direct]
    labels = [f"{reflected:.1f} dB", f"{direct:.1f} dB"]
    x_max = max(full_snr_db + 8.0, direct + 4.0, reflected + 4.0, 20.0)
    x_min = min(-2.0, direct - 2.0, reflected - 2.0)

    fig = go.Figure(
        go.Bar(
            y=["REFLECTED", "DIRECT"],
            x=values,
            orientation="h",
            marker=dict(
                color=[REFLECTED, DIRECT],
                line=dict(color=[REFLECTED, DIRECT], width=0.5),
            ),
            opacity=0.85,
            width=0.42,
            text=labels,
            textposition="outside",
            textfont=dict(
                family="JetBrains Mono, Cascadia Mono, Consolas, monospace",
                size=8,
                color=TEXT,
            ),
            cliponaxis=False,
            hovertemplate="%{y}: %{x:.1f} dB<extra></extra>",
            showlegend=False,
        )
    )
    fig.add_vline(x=low_snr_db, line_dash="dot", line_color=AMBER, line_width=0.8)
    fig.add_vline(x=full_snr_db, line_dash="dot", line_color=GREEN, line_width=0.7)
    fig.update_xaxes(title_text="SNR (dB)", range=[x_min, x_max])
    fig.update_yaxes(showgrid=False, tickfont=dict(color=MUTED, size=9))
    fig.update_layout(bargap=0.4, margin=dict(l=6, r=6, t=10, b=8))
    return _apply(fig, 236, legend=False)


def correlation_figure(frame: Frame) -> go.Figure:
    """Plot both correlation profiles around the expected delay."""
    signal = frame.signal
    lags = np.asarray(signal.lags_chips, dtype=float)
    direct = np.asarray(signal.correlation_direct, dtype=float)
    reflected = np.asarray(signal.correlation_reflected, dtype=float)
    mask = np.abs(lags) <= 3.0
    x = lags[mask]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x,
            y=direct[mask],
            mode="lines",
            name="Direct",
            line=dict(color=DIRECT, width=1.7),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=reflected[mask],
            mode="lines",
            name="Reflected",
            line=dict(color=REFLECTED, width=1.7),
        )
    )
    fig.add_vline(x=0.0, line_dash="dot", line_color=DIRECT, line_width=0.7)
    fig.add_vline(
        x=signal.reflected_peak_lag_chips,
        line_dash="dot",
        line_color=REFLECTED,
        line_width=0.7,
    )
    fig.add_annotation(
        x=0.0,
        y=float(signal.correlation_peak_direct),
        text=f"DIR {signal.direct_snr_db:.1f} dB",
        showarrow=False,
        xshift=8,
        yshift=8,
        font=dict(color=DIRECT, size=8),
    )
    fig.add_annotation(
        x=float(signal.reflected_peak_lag_chips),
        y=float(signal.correlation_peak_reflected),
        text=f"REFL {signal.reflected_snr_db:.1f} dB",
        showarrow=False,
        xshift=8,
        yshift=-12,
        font=dict(color=REFLECTED, size=8),
    )
    fig.update_xaxes(title_text="Code lag (chips)", range=[-3.0, 3.0])
    fig.update_yaxes(title_text="Correlation amplitude")
    return _apply(fig, 300)


def rci_figure(
    history: list[dict[str, Any]],
    current: RciResult,
    window_s: int | None = None,
) -> go.Figure:
    """Plot RCI over simulated time with its anomaly band."""
    rows = [
        row for row in _window(history, window_s) if row.get("rci_db") is not None
    ]
    x = _minutes(rows)
    y = [float(row["rci_db"]) for row in rows]

    fig = go.Figure()
    fig.add_hline(y=0.0, line_dash="dot", line_color=MUTED, line_width=0.5)
    threshold = max(0.0, float(current.anomaly_threshold_db))
    if threshold > 0.0:
        fig.add_hrect(
            y0=-threshold,
            y1=threshold,
            fillcolor="rgba(251, 191, 36, 0.09)",
            line_width=0,
            layer="below",
        )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines",
            name="RCI",
            line=dict(color=BLUE, width=1.8),
        )
    )
    if not rows:
        _empty(fig, "Waiting for valid reflectivity measurements")
    fig.update_xaxes(title_text="Simulated time (min)")
    fig.update_yaxes(title_text="RCI (dB)")
    return _apply(fig, 238)


def calibration_figure(
    history: list[dict[str, Any]],
    warn_db: float,
    fault_db: float,
    window_s: int | None = None,
) -> go.Figure:
    """Plot calibration error with warning and fault limits."""
    rows = _window(history, window_s)
    x = _minutes(rows)
    y = [float(row["calibration_error_db"]) for row in rows]

    fig = go.Figure()
    fig.add_hrect(
        y0=-warn_db,
        y1=warn_db,
        fillcolor="rgba(52, 211, 153, 0.07)",
        line_width=0,
        layer="below",
    )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines",
            name="Calibration error",
            line=dict(color=BLUE, width=1.6),
        )
    )
    fig.add_hline(y=0.0, line_dash="dot", line_color=MUTED, line_width=0.5)
    for threshold, color in ((warn_db, AMBER), (fault_db, RED)):
        for sign in (-1.0, 1.0):
            fig.add_hline(
                y=sign * threshold,
                line_dash="dash",
                line_color=color,
                line_width=0.7,
            )
    if not y:
        _empty(fig, "Waiting for calibration measurements")
    limit = max(fault_db * 1.2, max((abs(value) for value in y), default=0.0) * 1.15)
    fig.update_xaxes(title_text="Simulated time (min)")
    fig.update_yaxes(title_text="Calibration error (dB)", range=[-limit, limit])
    return _apply(fig, 238)


def detector_figure(
    history: list[dict[str, Any]],
    min_v: float,
    max_v: float,
    window_s: int | None = None,
) -> go.Figure:
    """Plot detector output against its usable window."""
    rows = _window(history, window_s)
    x = _minutes(rows)
    y = [float(row["detector_v"]) for row in rows]

    fig = go.Figure()
    fig.add_hrect(
        y0=min_v,
        y1=max_v,
        fillcolor="rgba(52, 211, 153, 0.07)",
        line_width=0,
        layer="below",
    )
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines",
            name="Detector output",
            line=dict(color=BLUE, width=1.6),
        )
    )
    for threshold in (min_v, max_v):
        fig.add_hline(
            y=threshold,
            line_dash="dash",
            line_color=AMBER,
            line_width=0.7,
        )
    if not y:
        _empty(fig, "Waiting for detector measurements")
    fig.update_xaxes(title_text="Simulated time (min)")
    fig.update_yaxes(
        title_text="Detector output (V)",
        range=[min_v - 0.18, max_v + 0.18],
    )
    return _apply(fig, 238)


def confidence_figure(
    history: list[dict[str, Any]], window_s: int | None = None
) -> go.Figure:
    """Plot health confidence over simulated time."""
    rows = _window(history, window_s)
    x = _minutes(rows)
    y = [float(row["confidence"]) for row in rows]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=x,
            y=y,
            mode="lines",
            name="Confidence",
            line=dict(color=GREEN, width=1.7),
            fill="tozeroy",
            fillcolor="rgba(52, 211, 153, 0.10)",
        )
    )
    if not y:
        _empty(fig, "Waiting for health evaluations")
    fig.update_xaxes(title_text="Simulated time (min)")
    fig.update_yaxes(title_text="Confidence (%)", range=[0.0, 100.0])
    return _apply(fig, 238)
