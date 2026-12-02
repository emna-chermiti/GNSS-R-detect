"""Shared formatting and small UI components for the dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard import ui
from dashboard.backend.health import Classification, HealthFlag
from dashboard.backend.source import Event, Frame

HISTORY_FIELDS = [
    "frame",
    "time_s",
    "mode",
    "measurement_valid",
    "confidence",
    "rci_db",
    "raw_db",
    "corrected_db",
    "direct_snr_db",
    "reflected_snr_db",
    "direct_power_dbm",
    "reflected_power_dbm",
    "noise_floor_dbm",
    "calibration_error_db",
    "temperature_c",
    "supply_v",
    "current_ma",
    "detector_v",
    "flag_count",
    "host_packet_ok",
    "mcu_packet_ok",
    "crc_errors",
]


def format_signed(value: float | None, unit: str = "dB") -> str:
    """Format a signed value with its unit, or a dash when unavailable."""
    return "—" if value is None else f"{value:+.2f} {unit}"


def format_age(value: float | None) -> str:
    """Format a calibration age in seconds."""
    return "—" if value is None else f"{value:.0f} s"


def format_penalty(value: float) -> str:
    """Format a non-negative flag penalty."""
    return "0.0 pts" if value == 0.0 else f"-{value:.1f} pts"


def format_mode(mode: str) -> str:
    """Format a mode key for display."""
    labels = {
        "measurement": "Measurement",
        "rf_calibration": "RF calibration",
        "noise_reference": "Noise reference",
    }
    return labels.get(mode, mode.replace("_", " ").title())


def history_frame(history: list[dict[str, object]]) -> pd.DataFrame:
    """Build the scalar history table used by CSV exports."""
    if not history:
        return pd.DataFrame(columns=HISTORY_FIELDS)
    frame = pd.DataFrame(history)
    fields = [field for field in HISTORY_FIELDS if field in frame.columns]
    return frame[fields]


def events_frame(events: list[Event], limit: int | None = None) -> pd.DataFrame:
    """Build the event log table used by CSV exports."""
    selected = events if limit is None else events[-limit:]
    rows = [
        {
            "timestamp_s": event.timestamp_s,
            "frame_index": event.frame_index,
            "level": event.level,
            "message": event.message,
        }
        for event in selected
    ]
    return pd.DataFrame(
        rows, columns=["timestamp_s", "frame_index", "level", "message"]
    )


def history_csv(history: list[dict[str, object]]) -> str:
    """Return the scalar history as CSV text."""
    return history_frame(history).to_csv(index=False)


def events_csv(events: list[Event], limit: int | None = None) -> str:
    """Return the event log as CSV text."""
    return events_frame(events, limit).to_csv(index=False)


def status_banner(frame: Frame) -> None:
    """Show whether the current frame contains a new valid measurement."""
    if frame.measurement_valid:
        st.success(
            f"Measurement valid · frame {frame.frame_index + 1} · "
            f"{frame.timestamp_s:.0f} s simulated"
        )
    elif frame.mode == "rf_calibration":
        st.warning(
            "RF calibration in progress. Signal values are held from the last "
            "valid measurement."
        )
    else:
        st.error(
            "Host packet rejected by CRC. This frame is marked invalid and "
            "signal values are held."
        )


def classification_box(classification: Classification) -> None:
    """Show the classifier verdict with a severity-appropriate callout."""
    verdict = classification.verdict
    text = f"**{verdict}**\n\n{classification.explanation}"
    if verdict.startswith("HARDWARE"):
        st.error(text)
    elif verdict.startswith("ENVIRONMENT"):
        st.warning(text)
    else:
        st.success(text)


def flag_list(flags: tuple[HealthFlag, ...]) -> None:
    """Show active health flags with their explanations."""
    if not flags:
        st.success("No active health flags.")
        return
    for flag in flags:
        text = f"**{flag.code}** — {flag.message}"
        if flag.severity == "fault":
            st.error(text)
        else:
            st.warning(text)


def events_table(
    events: list[Event], limit: int | None = None, height: int | None = None
) -> None:
    """Show events newest first, optionally limited to the most recent."""
    if not events:
        st.caption("No events yet.")
        return
    selected = events if limit is None else events[-limit:]
    rows = [
        {
            "Time (s)": f"{event.timestamp_s:.0f}",
            "Frame #": event.frame_index + 1,
            "Level": event.level.title(),
            "Event": event.message,
        }
        for event in selected[::-1]
    ]
    ui.table(pd.DataFrame(rows), max_height=height)
