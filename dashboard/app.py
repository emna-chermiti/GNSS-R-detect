"""Streamlit entry point for the simulated GNSS-R smart instrument."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from dashboard.backend.config import (
    DEMO,
    PROJECT_NAME,
    PROJECT_TAGLINE,
    SIMULATION_BANNER,
)
from dashboard.backend.scenarios import SCENARIOS
from dashboard.backend.source import Frame, SimulatedSource
from dashboard import ui
from dashboard.common import format_age, history_csv
from dashboard.hardware_view import render_hardware
from dashboard.telemetry_view import render_telemetry
from dashboard.theme import inject_theme
from dashboard.views import (
    TAB_SUBTITLES,
    render_health,
    render_overview,
    render_signal,
)

st.set_page_config(
    page_title=PROJECT_NAME,
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()

WINDOWS = ui.WINDOW_LABELS
REFRESH_CHOICES = [1.0, 2.0, 4.0, 8.0]
FRAME_CHOICES = [1, 2, 5, 10]
TAB_LABELS = [
    "01 · Overview",
    "02 · Signal",
    "03 · Hardware",
    "04 · Health",
    "05 · Telemetry",
]


def _history_row(frame: Frame) -> dict[str, Any]:
    """Flatten the scalar frame data used by charts and tables."""
    return {
        "frame": frame.frame_index,
        "time_s": frame.timestamp_s,
        "mode": frame.mode,
        "measurement_valid": frame.measurement_valid,
        "confidence": frame.health.confidence,
        "rci_db": frame.rci.rci_db,
        "raw_db": frame.r_raw_db,
        "corrected_db": frame.r_corrected_db,
        "direct_snr_db": frame.signal.direct_snr_db,
        "reflected_snr_db": frame.signal.reflected_snr_db,
        "calibration_error_db": frame.hardware.calibration_error_db,
        "temperature_c": frame.hardware.temperature_c,
        "supply_v": frame.hardware.supply_v,
        "current_ma": frame.hardware.current_ma,
        "detector_v": frame.hardware.detector_v,
        "flag_count": len(frame.health.flags),
        "direct_power_dbm": frame.signal.direct_power_dbm,
        "reflected_power_dbm": frame.signal.reflected_power_dbm,
        "noise_floor_dbm": frame.signal.noise_floor_dbm,
        "host_packet_ok": frame.host_packet_ok,
        "mcu_packet_ok": frame.mcu_packet_ok,
        "crc_errors": frame.crc_errors,
    }


def _record_frame(frame: Frame) -> None:
    """Store the current frame and lightweight scalar history."""
    st.session_state.current = frame
    st.session_state.history.append(_history_row(frame))
    st.session_state.events.extend(frame.events)


def _advance(count: int) -> None:
    """Advance the source by up to count frames."""
    source = st.session_state.source
    for _ in range(max(0, int(count))):
        if source.at_end:
            break
        _record_frame(source.step())
    if source.at_end:
        st.session_state.running = False


def _reset(scenario_key: str, seed: int, prefill: int = 0) -> None:
    """Restart the source and clear all accumulated history."""
    st.session_state.source = SimulatedSource(scenario_key, seed=seed)
    st.session_state.history = []
    st.session_state.events = []
    st.session_state.current = None
    st.session_state.running = False
    st.session_state.active_scenario = scenario_key
    st.session_state.active_seed = seed
    _advance(prefill if prefill > 0 else 1)


def _ensure_state() -> None:
    """Create the default source once per browser session."""
    if "source" not in st.session_state:
        st.session_state.window_s = 900
        st.session_state.refresh_hz = float(DEMO["refresh_hz"])
        st.session_state.frames_per_refresh = int(DEMO["frames_per_refresh"])
        _reset("normal", 7, prefill=int(DEMO["prefill_frames"]))


def _on_toggle_running() -> None:
    """Toggle playback from the persistent toolbar."""
    st.session_state.running = not st.session_state.running


def _on_step() -> None:
    """Advance exactly one frame and pause playback."""
    st.session_state.running = False
    _advance(1)


def _on_reset() -> None:
    """Reset the selected scenario from frame zero."""
    scenario_key = st.session_state.get("scenario_choice", "normal")
    seed = int(st.session_state.get("seed_input", 7))
    _reset(scenario_key, seed)
    st.session_state.running = False


def _render_tab_content(label: str) -> None:
    """Render one tab from the latest session state."""
    frame = st.session_state.current
    if frame is None:
        return
    history = st.session_state.history
    events = st.session_state.events
    window_s = int(st.session_state.get("window_s", 900))

    ui.tab_subtitle(TAB_SUBTITLES[label])
    if label == "01 · Overview":
        render_overview(
            frame,
            history,
            events,
            st.session_state.source.at_end,
            window_s,
        )
    elif label == "02 · Signal":
        render_signal(frame, history, window_s)
    elif label == "03 · Hardware":
        render_hardware(frame, history, events, window_s)
    elif label == "04 · Health":
        render_health(frame, history, window_s)
    elif label == "05 · Telemetry":
        render_telemetry(frame, events)


def _live_interval() -> float | None:
    """Return the fragment refresh period, or None while paused."""
    if not st.session_state.running:
        return None
    return 1.0 / max(0.25, float(st.session_state.get("refresh_hz", 4.0)))


_ensure_state()

# ── Scenario control panel ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        '<div class="gnssr-side-brand">'
        '<div class="mark">GNSS-R Smart Instrument</div>'
        '<div class="sub">L1 reflectometry · RF monitor</div>'
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown('<div class="gnssr-side-label">Scenario</div>', unsafe_allow_html=True)
    scenario_key = st.selectbox(
        "Scenario",
        options=list(SCENARIOS),
        format_func=lambda key: SCENARIOS[key].label,
        key="scenario_choice",
        label_visibility="collapsed",
    )
    st.caption(SCENARIOS[scenario_key].description)

    seed = int(
        st.number_input(
            "Random seed",
            min_value=0,
            max_value=9999,
            value=7,
            step=1,
            key="seed_input",
            label_visibility="collapsed",
        )
    )

    if (
        scenario_key != st.session_state.active_scenario
        or seed != st.session_state.active_seed
    ):
        _reset(scenario_key, seed)

    st.markdown('<div class="gnssr-side-label">Playback</div>', unsafe_allow_html=True)
    run_state = "ok" if st.session_state.running else "neutral"
    st.markdown(
        '<div class="gnssr-side-status">'
        + ui.chip("RUNNING" if st.session_state.running else "PAUSED", run_state)
        + ui.chip(f"{DEMO['scenario_frames']:,} FRAME DEMO", "neutral")
        + "</div>",
        unsafe_allow_html=True,
    )

    step_col, reset_col = st.columns(2, gap="small")
    with step_col:
        st.button(
            "STEP",
            on_click=_on_step,
            key="sidebar_step",
            use_container_width=True,
            disabled=st.session_state.source.at_end,
        )
    with reset_col:
        st.button(
            "RESET",
            on_click=_on_reset,
            key="sidebar_reset",
            use_container_width=True,
        )

    st.caption(
        f"Playback: {st.session_state.frames_per_refresh} frames every "
        f"{1.0 / float(st.session_state.refresh_hz):.2f} s. "
        "The session opens with demo history; Reset returns to frame zero."
    )

    st.markdown('<div class="gnssr-side-label">Source</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="gnssr-side-status">'
        + ui.chip("DEMO STREAM", "blue")
        + ui.chip("SYNTHETIC", "neutral")
        + "</div>",
        unsafe_allow_html=True,
    )
    ui.disclosure()

# ── Playback and current frame ───────────────────────────────────────────────
frame: Frame | None = st.session_state.current
if frame is None:
    st.error("No frame is available. Reset the scenario to restart the stream.")
    st.stop()

at_end = st.session_state.source.at_end
window_s = int(st.session_state.get("window_s", 900))
live_interval = _live_interval()


@st.fragment(run_every=live_interval, key="live_topbar")
def _live_topbar() -> None:
    """Keep the toolbar status and clock in sync without a full page rerun."""
    current = st.session_state.current
    if current is not None:
        st.markdown(ui.topbar(current), unsafe_allow_html=True)


@st.fragment(run_every=live_interval, key="live_console")
def _live_console(label: str) -> None:
    """Advance playback and redraw only the active tab."""
    if st.session_state.running:
        _advance(int(st.session_state.frames_per_refresh))
        if st.session_state.source.at_end:
            st.session_state.running = False
            st.rerun(scope="app")
    _render_tab_content(label)


# ── Persistent top toolbar ───────────────────────────────────────────────────
with st.container(border=True, key="topbar"):
    _live_topbar()
    rail = st.columns([2.0, 1.0, 1.0], vertical_alignment="bottom")
    with rail[0]:
        st.segmented_control(
            "Time window",
            options=list(WINDOWS),
            format_func=lambda value: WINDOWS[value],
            key="window_s",
            required=True,
            label_visibility="collapsed",
        )
    with rail[1]:
        st.button(
            "PAUSE" if st.session_state.running else ("AT END" if at_end else "RESUME"),
            on_click=_on_toggle_running,
            key="topbar_run",
            use_container_width=True,
            disabled=at_end,
        )
    with rail[2]:
        with st.popover("SETTINGS", use_container_width=True):
            st.markdown('<div class="gnssr-side-label">Playback</div>', unsafe_allow_html=True)
            st.selectbox(
                "Refresh rate",
                options=REFRESH_CHOICES,
                format_func=lambda value: f"{value:.0f} Hz",
                key="refresh_hz",
            )
            st.selectbox(
                "Frames per refresh",
                options=FRAME_CHOICES,
                key="frames_per_refresh",
            )
            st.caption(
                f"Selected window: {WINDOWS.get(window_s, '15 MIN')}. "
                "Scenario selection and reset live in the sidebar."
            )
            st.markdown('<div class="gnssr-side-label">Export</div>', unsafe_allow_html=True)
            st.download_button(
                "HISTORY CSV",
                data=history_csv(st.session_state.history),
                file_name=f"gnssr_history_{scenario_key}.csv",
                mime="text/csv",
                use_container_width=True,
            )
            st.caption(
                f"Source: DEMO STREAM. {SIMULATION_BANNER}. "
                f"Calibration age {format_age(frame.hardware.calibration_age_s)}."
            )

# ── Tab hierarchy ────────────────────────────────────────────────────────────
# Lazy, stateful tabs: only the active tab executes, so a live tick never
# rebuilds hidden charts or tables.
tabs = st.tabs(TAB_LABELS, key="active_tab", on_change="rerun")
for label, tab in zip(TAB_LABELS, tabs):
    with tab:
        if tab.open:
            _live_console(label)
