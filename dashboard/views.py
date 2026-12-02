"""Tab renderers for the simulated GNSS-R dashboard."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from dashboard.backend.config import HEALTH, SIGNAL
from dashboard.backend.source import Event, Frame
from dashboard import ui
from dashboard.common import format_age, format_mode, format_penalty, format_signed
from dashboard.figures import (
    PLOT_CONFIG,
    recolor,
    calibration_figure,
    channel_quality_figure,
    confidence_figure,
    correlation_figure,
    rci_figure,
    signal_history_figure,
    snr_history_figure,
)
from dashboard import workbench

# Tab subtitles - plain English explanations
TAB_SUBTITLES = {
    "Overview": "System health at a glance: confidence, reflectivity, calibration, and the diagnostic verdict.",
    "Signal": "Hardware signal flow, SNR and reflectivity history, correlation peaks, and the reflectivity budget.",
    "Hardware": "RF chain topology, switch states, detector/ADC readings, and calibration history.",
    "Health": "Confidence breakdown, active flags, monitor matrix, and classifier evidence.",
    "Telemetry": "Raw packet hex dumps, decoded payloads, MCU flags, and event log export.",
}

def _verdict_banner(frame: Frame) -> None:
    """Render the one-line diagnostic verdict at the top of Overview."""
    verdict_text = frame.classification.verdict
    if verdict_text.startswith("HARDWARE"):
        state = "fault"
        summary = "⚠ Hardware issue detected"
    elif verdict_text.startswith("ENVIRONMENT"):
        state = "warn"
        summary = "⚠ Surface/environment change detected"
    else:
        state = "ok"
        summary = "✓ System healthy. No surface change detected."

    st.markdown(
        f'<div class="gnssr-verdict-banner {state}">'
        f'<span class="summary">{summary}</span>'
        f'<span class="detail">{frame.classification.explanation}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def _window_label(window_s: int) -> str:
    """Return the compact label for the selected history window."""
    return ui.WINDOW_LABELS.get(window_s, "15 MIN")


def _chart(fig: Any, key: str) -> None:
    """Render a responsive Plotly chart without the mode bar."""
    fig = recolor(fig, bool(st.session_state.get("dark_mode", False)))
    st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG, theme=None, key=key)


def _overview_diagnostics(frame: Frame) -> list[tuple[str, str, str]]:
    """Build the overview diagnostic matrix."""
    valid_label, valid_state = ui.measurement_state(frame)
    rci_label = "ANOMALY" if frame.rci.is_anomaly else "NOMINAL"
    return [
        ("Measurement", valid_label, valid_state),
        ("Host CRC", "PASS" if frame.host_packet_ok else "FAIL", ui.packet_state(frame)),
        ("Calibration", f"{frame.hardware.calibration_error_db:+.2f} dB", ui.calibration_state(frame.hardware.calibration_error_db)),
        ("Detector", f"{frame.hardware.detector_v:.2f} V", ui.detector_state(frame.hardware.detector_v)),
        ("RCI", rci_label, ui.rci_state(frame)),
    ]


def render_overview(
    frame: Frame,
    history: list[dict[str, Any]],
    events: list[Event],
    at_end: bool,
    window_s: int,
    flag_onsets: dict[str, float] | None = None,
) -> None:
    """Render the overview showcase."""
    # One-line verdict banner at the top
    _verdict_banner(frame)

    ui.scenario_status(frame, at_end, window_s)
    ui.metric_strip(
        [
            ("Confidence", f"{frame.health.confidence:.1f} %", ui.health_state(frame)),
            ("R corrected", format_signed(frame.r_corrected_db), "blue"),
            ("Cal error", f"{frame.hardware.calibration_error_db:+.2f} dB", ui.calibration_state(frame.hardware.calibration_error_db)),
            ("RF temp", f"{frame.hardware.temperature_c:.1f} °C", ui.temperature_state(frame.hardware.temperature_c)),
            ("Flags", str(len(frame.health.flags)), ui.health_state(frame)),
        ]
    )

    label = _window_label(window_s)
    left, right = st.columns([1.65, 1.0], gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("RF signal history", f"{label} WINDOW · SNR")
            _chart(snr_history_figure(history, window_s), "overview_snr")
            st.caption(
                f"Direct {frame.signal.direct_snr_db:.1f} dB · reflected "
                f"{frame.signal.reflected_snr_db:.1f} dB · threshold "
                f"{HEALTH['low_snr_db']:.1f} dB."
            )

    with right:
        with st.container(border=True):
            ui.panel_header("Channel quality", "CURRENT FRAME", "green")
            _chart(channel_quality_figure(frame), "overview_quality")
            st.caption(
                f"Direct {frame.signal.direct_power_dbm:.1f} dBm · reflected "
                f"{frame.signal.reflected_power_dbm:.1f} dBm · noise floor "
                f"{frame.signal.noise_floor_dbm:.1f} dBm."
            )

    left, right = st.columns([1.32, 1.0], gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header(
                "Reflectivity / RCI",
                "ANOMALY" if frame.rci.is_anomaly else "BASELINE-RELATIVE",
                "amber" if frame.rci.is_anomaly else "blue",
            )
            _chart(rci_figure(history, frame.rci, window_s), "overview_rci")
            st.caption(
                f"Baseline {frame.baseline_corrected_db:+.2f} dB · band "
                f"±{frame.rci.anomaly_threshold_db:.2f} dB · trend "
                f"{frame.rci.trend_db_per_hour:+.1f} dB/hour."
            )

    with right:
        with st.container(border=True):
            ui.panel_header("Calibration / hardware stability", "CAL ERROR", "blue")
            _chart(
                calibration_figure(
                    history,
                    HEALTH["gain_drift_warn_db"],
                    HEALTH["gain_fault_db"],
                    window_s,
                ),
                "overview_calibration",
            )
            st.caption(
                f"{frame.hardware.temperature_c:.1f} °C · "
                f"{frame.hardware.supply_v:.2f} V · "
                f"{frame.hardware.detector_v:.2f} V detector · "
                f"{frame.hardware.current_ma:.0f} mA · "
                f"cal age {format_age(frame.hardware.calibration_age_s)}."
            )

    left, right = st.columns([1.18, 1.0], gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("Diagnostics", "LIVE MONITOR")
            ui.diagnostics(_overview_diagnostics(frame))

    with right:
        with st.container(border=True):
            ui.panel_header("Event timeline", f"{len(events)} LOGGED")
            ui.event_feed(
                events,
                limit=5,
                active_flags=frame.health.flags,
                flag_onsets=flag_onsets,
            )
            st.caption(
                f"{frame.crc_errors} CRC errors · "
                f"{frame.hardware.measurement_gap_frames} frame measurement gap."
            )

    if at_end:
        st.info(
            "Scenario complete. Reset to replay, or select another scenario in "
            "the playback bar."
        )


def _signal_history_table(history: list[dict[str, Any]]) -> None:
    """Tabular view of the most recent frames for the history panel."""
    rows = [
        {
            "Frame": int(row["frame"]) + 1,
            "Time": ui.format_clock(float(row["time_s"])),
            "Direct SNR": f"{float(row['direct_snr_db']):.1f} dB",
            "Reflected SNR": f"{float(row['reflected_snr_db']):.1f} dB",
            "R corrected": format_signed(float(row["corrected_db"])),
            "Valid": "yes" if row["measurement_valid"] else "no",
        }
        for row in history[-14:][::-1]
    ]
    ui.table(pd.DataFrame(rows))


def render_signal(
    frame: Frame, history: list[dict[str, Any]], window_s: int
) -> None:
    """Render the signal workbench: flow diagram, history chart, metric strip."""
    flow_col, chart_col, metric_col = st.columns([1.0, 2.05, 0.55], gap="small")
    with flow_col:
        with st.container(border=True):
            ui.panel_header("Hardware Signal Flow")
            workbench.signal_flow(frame)

    with chart_col:
        with st.container(border=True):
            head, toggle = st.columns([1.0, 0.24], vertical_alignment="center")
            with head:
                ui.panel_header("RF Signal & Reflectivity History", f"{_window_label(window_s)} WINDOW")
            with toggle:
                view = st.segmented_control(
                    "History view",
                    options=["chart", "data"],
                    format_func=lambda value: ":material/show_chart:" if value == "chart" else ":material/table_rows:",
                    default="chart",
                    key="signal_history_view",
                    label_visibility="collapsed",
                )
            if view == "data":
                _signal_history_table(history)
            else:
                _chart(
                    signal_history_figure(history, window_s, frame.frame_index + 1),
                    "signal_history",
                )
            st.caption(
                f"Direct and reflected SNR on the left axis (low-SNR limit "
                f"{HEALTH['low_snr_db']:.1f} dB); corrected reflectivity on the right axis."
            )

    with metric_col:
        with st.container(border=True):
            ui.panel_header("Metric Strip")
            workbench.hero_metrics(frame)

    ui.metric_strip(
        [
            ("Direct SNR", f"{frame.signal.direct_snr_db:.1f} dB", ui.channel_state(frame.signal.direct_snr_db)),
            ("Reflected SNR", f"{frame.signal.reflected_snr_db:.1f} dB", ui.channel_state(frame.signal.reflected_snr_db)),
            ("Direct power", f"{frame.signal.direct_power_dbm:.1f} dBm", "cyan"),
            ("Reflected power", f"{frame.signal.reflected_power_dbm:.1f} dBm", "reflected"),
            ("Noise floor", f"{frame.signal.noise_floor_dbm:.1f} dBm", "blue"),
            ("R raw", format_signed(frame.r_raw_db), "reflected"),
            ("R corrected", format_signed(frame.r_corrected_db), "blue"),
            ("Gain difference", f"{frame.hardware.stored_gain_difference_db:+.2f} dB", ui.calibration_state(frame.hardware.stored_gain_difference_db)),
        ]
    )

    corr_col, peak_col = st.columns([1.5, 1.0], gap="small")
    with corr_col:
        with st.container(border=True):
            ui.panel_header(
                "Correlation profile",
                "±3 CHIPS · FULL-CODE INTEGRATION",
                "cyan",
            )
            _chart(correlation_figure(frame), "signal_correlation")
            st.caption(
                "Reported SNR and R_raw are host-integrated values. The plotted "
                "peaks are single-period correlation diagnostics; the reflected "
                f"path peaks at {frame.signal.reflected_peak_lag_chips:.2f} chips."
            )

    with peak_col:
        with st.container(border=True):
            ui.panel_header("Peak diagnostics", "CURRENT FRAME", "green")
            rows = [
                {
                    "Channel": "Direct",
                    "Peak": f"{frame.signal.correlation_peak_direct:.0f}",
                    "Noise RMS": f"{frame.signal.correlation_noise_direct:.0f}",
                    "SNR": f"{frame.signal.direct_snr_db:.1f} dB",
                    "Lag": f"{frame.signal.direct_peak_lag_chips:.2f}",
                },
                {
                    "Channel": "Reflected",
                    "Peak": f"{frame.signal.correlation_peak_reflected:.0f}",
                    "Noise RMS": f"{frame.signal.correlation_noise_reflected:.0f}",
                    "SNR": f"{frame.signal.reflected_snr_db:.1f} dB",
                    "Lag": f"{frame.signal.reflected_peak_lag_chips:.2f}",
                },
            ]
            ui.table(pd.DataFrame(rows))
            st.caption("Lag is reported in code chips.")

    left, right = st.columns(2, gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("Reflectivity budget", "CURRENT FRAME", "reflected")
            rows = [
                ("Baseline R_raw", f"{frame.baseline_raw_db:+.2f} dB"),
                ("Raw change", f"{frame.raw_change_db:+.2f} dB"),
                ("Baseline R_corrected", f"{frame.baseline_corrected_db:+.2f} dB"),
                ("Corrected change", f"{frame.corrected_change_db:+.2f} dB"),
                ("Stored gain difference", f"{frame.hardware.stored_gain_difference_db:+.2f} dB"),
                ("Calibration error", f"{frame.hardware.calibration_error_db:+.2f} dB"),
            ]
            ui.table(pd.DataFrame(rows, columns=["Quantity", "Value"]))

    with right:
        with st.container(border=True):
            ui.panel_header("Integration state", "MEASUREMENT", "blue")
            valid_label, valid_state = ui.measurement_state(frame)
            ui.diagnostics(
                [
                    ("Measurement", valid_label, valid_state),
                    ("Mode", format_mode(frame.mode), "cyan"),
                    ("Host packet", "PASS" if frame.host_packet_ok else "FAIL", ui.packet_state(frame)),
                    ("Baseline window", f"{SIGNAL['baseline_frames']} valid frames", "neutral"),
                    ("Corrected change", f"{frame.corrected_change_db:+.2f} dB", "blue"),
                ]
            )
            st.caption(
                "R_corrected = R_raw − stored gain difference. The baseline is "
                "the median of the first configured baseline window of valid frames."
            )


def _monitor_items(frame: Frame) -> list[tuple[str, str, str]]:
    """Build the health monitor matrix from the current frame."""
    sample = frame.hardware
    return [
        ("Calibration error", f"{sample.calibration_error_db:+.2f} dB", ui.calibration_state(sample.calibration_error_db)),
        (
            "RF temperature",
            f"{sample.temperature_c:.1f} °C · limit {HEALTH['temp_high_c']:.0f}",
            ui.temperature_state(sample.temperature_c),
        ),
        (
            "Supply",
            f"{sample.supply_v:.2f} V · {HEALTH['supply_low_v']:.1f}–{HEALTH['supply_high_v']:.1f} V",
            ui.supply_state(sample.supply_v),
        ),
        (
            "Board current",
            f"{sample.current_ma:.0f} mA · limit {HEALTH['current_high_ma']:.0f}",
            ui.current_state(sample.current_ma),
        ),
        (
            "Detector output",
            f"{sample.detector_v:.2f} V · {HEALTH['detector_min_v']:.2f}–{HEALTH['detector_max_v']:.2f} V",
            ui.detector_state(sample.detector_v),
        ),
        ("Direct LNA", "ENABLED" if sample.lna_direct_enabled else "DISABLED", ui.lna_state(sample.lna_direct_enabled)),
        ("Reflected LNA", "ENABLED" if sample.lna_reflected_enabled else "DISABLED", ui.lna_state(sample.lna_reflected_enabled)),
        ("Cal tone leak", "NONE" if not sample.cal_tone_leak else "LEAK DETECTED", "ok" if not sample.cal_tone_leak else "fault"),
        ("Host CRC", "PASS" if frame.host_packet_ok else "FAIL", ui.packet_state(frame)),
        ("Measurement gap", f"{sample.measurement_gap_frames} frames", "neutral"),
    ]


def render_health(frame: Frame, history: list[dict[str, Any]], window_s: int) -> None:
    """Render the reliability console."""
    base_points = sum(term.points for term in frame.health.confidence_terms)
    ui.metric_strip(
        [
            ("Confidence", f"{frame.health.confidence:.1f} %", ui.health_state(frame)),
            ("Active flags", str(len(frame.health.flags)), ui.health_state(frame)),
            ("Weighted base", f"{base_points:.1f} pts", "blue"),
            ("Flag penalty", format_penalty(frame.health.flag_penalty), "warn" if frame.health.flag_penalty else "ok"),
            ("Worst SNR", f"{min(frame.signal.direct_snr_db, frame.signal.reflected_snr_db):.1f} dB", ui.channel_state(min(frame.signal.direct_snr_db, frame.signal.reflected_snr_db))),
            ("Cal age", format_age(frame.hardware.calibration_age_s), "neutral"),
            ("RF temp", f"{frame.hardware.temperature_c:.1f} °C", ui.temperature_state(frame.hardware.temperature_c)),
            ("Supply", f"{frame.hardware.supply_v:.2f} V", ui.supply_state(frame.hardware.supply_v)),
        ]
    )

    label = _window_label(window_s)
    left, right = st.columns([1.4, 1.0], gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("Confidence history", f"{label} WINDOW", "green")
            _chart(confidence_figure(history, window_s), "health_confidence")
            st.caption(
                f"Current {frame.health.confidence:.1f}% · base "
                f"{base_points:.1f} pts · penalty "
                f"{frame.health.flag_penalty:.1f} pts."
            )

    with right:
        with st.container(border=True):
            ui.panel_header("Confidence composition", "WEIGHTED TERMS", "blue")
            rows = [
                {
                    "Term": term.label,
                    "Value": term.value,
                    "Score": f"{term.score:.3f}",
                    "Weight": f"{term.weight:.2f}",
                    "Points": f"{term.points:.1f}",
                }
                for term in frame.health.confidence_terms
            ]
            ui.table(pd.DataFrame(rows))
            ui.formula(frame.health.formula)

    left, right = st.columns([1.2, 1.0], gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("Classifier verdict", "EVIDENCE", "blue")
            ui.verdict(frame.classification)
            st.caption(
                f"Calibration change {frame.cal_error_change_db:+.2f} dB · raw "
                f"change {frame.raw_change_db:+.2f} dB · corrected change "
                f"{frame.corrected_change_db:+.2f} dB."
            )

    with right:
        with st.container(border=True):
            ui.panel_header("Active flags", f"{len(frame.health.flags)} ACTIVE", "red" if any(flag.severity == "fault" for flag in frame.health.flags) else ("amber" if frame.health.flags else "green"))
            ui.flag_feed(frame.health.flags)

    with st.container(border=True):
        ui.panel_header("Monitor matrix", "CONFIGURED LIMITS", "cyan")
        ui.diagnostics(_monitor_items(frame))
        st.caption(
            "All state comparisons use the thresholds stored in "
            "backend/config.py. The classifier ignores LOW_SNR as hardware "
            "evidence because it can have an environmental cause."
        )
