"""Hardware, switch, detector and calibration tab."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from dashboard.backend.config import CALIBRATION, HEALTH, MODES, RF, SWITCHES
from dashboard.backend.hardware_model import (
    friis_noise_figure_db,
    nominal_channel_gain_db,
    rf_budget_rows,
)
from dashboard.backend.source import Event, Frame
from dashboard import ui
from dashboard.common import format_age
from dashboard.figures import PLOT_CONFIG, calibration_figure, detector_figure, recolor


def _rf_frame(frame: Frame) -> pd.DataFrame:
    """Build the stage gain and noise-figure table."""
    rows = rf_budget_rows(
        RF["saw_loss_typical_db"], frame.hardware.direct_gain_offset_db
    )
    return pd.DataFrame(
        [
            {
                "Stage": row["stage"],
                "Gain (dB)": f"{float(row['gain_db']):+.2f}",
                "NF (dB)": f"{float(row['nf_db']):.2f}",
                "Basis": row["basis"],
            }
            for row in rows
        ]
    )


def _switch_frame(frame: Frame) -> pd.DataFrame:
    """Build the S1-S4 switch-state table for the current mode."""
    expected = MODES[frame.mode]
    rows = []
    for index, (name, meta) in enumerate(SWITCHES.items()):
        state = frame.hardware.switches[index]
        if index < 3:
            expected_state = expected[index]
            expected_text = f"{expected_state} · {meta['states'][expected_state]}"
        elif frame.mode == "rf_calibration":
            expected_text = "0 or 1 · alternates"
        else:
            expected_text = "0 · direct"
        rows.append(
            {
                "Switch": f"{name} · {meta['label']}",
                "State": state,
                "Meaning": meta["states"][state],
                "Mode expects": expected_text,
            }
        )
    return pd.DataFrame(rows)


def _detector_frame(frame: Frame) -> pd.DataFrame:
    """Build the detector and ADC detail table."""
    min_v = HEALTH["detector_min_v"]
    max_v = HEALTH["detector_max_v"]
    max_counts = 2 ** RF["adc_bits"] - 1
    adc_v = frame.hardware.adc_counts * RF["adc_vref_v"] / max_counts
    lsb_mv = RF["adc_vref_v"] / 2 ** RF["adc_bits"] * 1000.0
    in_range = min_v <= frame.hardware.detector_v <= max_v
    rows = [
        ("Detector input", f"{frame.hardware.detector_power_dbm:.2f} dBm"),
        ("Detector output", f"{frame.hardware.detector_v:.3f} V"),
        ("Usable window", f"{min_v:.2f}–{max_v:.2f} V"),
        ("Range status", "Inside usable range" if in_range else "Outside usable range"),
        ("ADC counts", f"{frame.hardware.adc_counts} / {max_counts}"),
        ("ADC voltage", f"{adc_v:.3f} V"),
        ("ADC LSB", f"{lsb_mv:.2f} mV"),
        ("Oversampling", f"{RF['adc_oversample']}x"),
    ]
    return pd.DataFrame(rows, columns=["Quantity", "Value"])


def _calibration_frame(frame: Frame) -> pd.DataFrame:
    """Build the calibration status table."""
    warn = HEALTH["gain_drift_warn_db"]
    fault = HEALTH["gain_fault_db"]
    abs_error = abs(frame.hardware.calibration_error_db)
    if abs_error > fault:
        status = "Fault limit exceeded"
    elif abs_error > warn:
        status = "Warning limit exceeded"
    else:
        status = "Within limits"
    rows = [
        (
            "Stored gain difference",
            f"{frame.hardware.stored_gain_difference_db:+.3f} dB",
        ),
        ("Calibration error", f"{frame.hardware.calibration_error_db:+.3f} dB"),
        ("Warning / fault limits", f"±{warn:.1f} / ±{fault:.1f} dB"),
        ("Calibration age", format_age(frame.hardware.calibration_age_s)),
        ("Measurement gap", f"{frame.hardware.measurement_gap_frames} frames"),
        (
            "Schedule",
            f"every {CALIBRATION['interval_s']:.0f} s for "
            f"{CALIBRATION['duration_s']:.0f} s",
        ),
        ("Status", status),
    ]
    return pd.DataFrame(rows, columns=["Quantity", "Value"])


def render_hardware(
    frame: Frame,
    history: list[dict[str, Any]],
    events: list[Event],
    window_s: int,
) -> None:
    """Render the hardware instrumentation panel."""
    sample = frame.hardware
    ui.metric_strip(
        [
            ("Mode", frame.mode.replace("_", " ").title(), "cyan" if frame.measurement_valid else "warn"),
            ("Switches", " ".join(str(bit) for bit in sample.switches), "neutral"),
            ("Direct gain", f"{sample.direct_gain_db:+.2f} dB", "cyan"),
            ("Reflected gain", f"{sample.reflected_gain_db:+.2f} dB", "reflected"),
            ("Detector in", f"{sample.detector_power_dbm:.1f} dBm", "blue"),
            ("Detector out", f"{sample.detector_v:.3f} V", ui.detector_state(sample.detector_v)),
            ("ADC", str(sample.adc_counts), "neutral"),
            ("Cal error", f"{sample.calibration_error_db:+.2f} dB", ui.calibration_state(sample.calibration_error_db)),
            ("RF temp", f"{sample.temperature_c:.1f} °C", ui.temperature_state(sample.temperature_c)),
            ("Supply", f"{sample.supply_v:.2f} V", ui.supply_state(sample.supply_v)),
        ]
    )

    left, right = st.columns([1.2, 1.0], gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("RF chain topology", "LIVE SWITCH STATE", "cyan")
            ui.rf_chain(frame)
            st.caption(
                f"Nominal channel gain {nominal_channel_gain_db():.2f} dB before "
                f"S4 loading. Selected tap loading is {RF['s4_loading_db']:.1f} dB."
            )

    with right:
        with st.container(border=True):
            ui.panel_header("RF chain budget", "TYPICAL SAW", "blue")
            ui.table(_rf_frame(frame))
            st.caption(
                f"Worst-case SAW noise figure "
                f"{friis_noise_figure_db(RF['saw_loss_worst_db']):.2f} dB. "
                "The stage table excludes S4 loading."
            )

    left, right = st.columns([1.35, 1.0], gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("Switch states", "S1–S4", "cyan")
            ui.table(_switch_frame(frame))
            st.caption(
                f"Mode table: S1–S3 = {MODES[frame.mode]} for `{frame.mode}`. "
                "S4 selects the detector tap."
            )

    with right:
        with st.container(border=True):
            ui.panel_header("Calibration status", "STORED CORRECTION", "blue")
            ui.table(_calibration_frame(frame))
            st.caption(
                "The stored gain difference is subtracted from R_raw. Calibration "
                "error is relative to the nominal matched-channel value."
            )

    left, right = st.columns([1.0, 1.15], gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("Detector and ADC", "MONITOR PATH", "blue")
            ui.table(_detector_frame(frame))
            st.caption(
                "ADC voltage is reconstructed from the raw counts and the "
                "configured reference voltage."
            )

    with right:
        with st.container(border=True):
            ui.panel_header("Calibration history", ui.WINDOW_LABELS.get(window_s, "15 MIN"), "blue")
            st.plotly_chart(
                recolor(
                    calibration_figure(
                        history,
                        HEALTH["gain_drift_warn_db"],
                        HEALTH["gain_fault_db"],
                        window_s,
                    ),
                    bool(st.session_state.get("dark_mode", False)),
                ),
                width="stretch",
                config=PLOT_CONFIG,
                theme=None,
                key="hardware_calibration",
            )
            st.caption(
                "Dashed lines are the configured calibration warning and fault "
                "limits. The shaded band is the warning window."
            )

    with st.container(border=True):
        ui.panel_header("Detector stability", "USABLE OUTPUT WINDOW", "blue")
        st.plotly_chart(
            recolor(
                detector_figure(
                    history,
                    HEALTH["detector_min_v"],
                    HEALTH["detector_max_v"],
                    window_s,
                ),
                bool(st.session_state.get("dark_mode", False)),
            ),
            width="stretch",
            config=PLOT_CONFIG,
            theme=None,
            key="hardware_detector",
        )
        st.caption(
            f"Green band {HEALTH['detector_min_v']:.2f}–"
            f"{HEALTH['detector_max_v']:.2f} V. Amber lines mark the usable "
            "detector window."
        )

    with st.container(border=True):
        calibration_events = [
            event for event in events if event.message.startswith("RF calibration")
        ]
        ui.panel_header("Recent calibration events", f"{len(calibration_events)} LOGGED", "blue")
        ui.event_feed(calibration_events, limit=8)
