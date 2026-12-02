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
)
from dashboard.backend.scenarios import SCENARIOS
from dashboard.backend.source import Frame, SimulatedSource
from dashboard import ui
from dashboard.common import format_age, history_csv
from dashboard.hardware_view import render_hardware
from dashboard.telemetry_view import render_telemetry
from dashboard.theme import inject_theme
from dashboard import workbench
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
    initial_sidebar_state="collapsed",
)

# Colour mode: kept in the URL (?theme=dark) so a reload keeps the choice.
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = st.query_params.get("theme") == "dark"


def _on_toggle_theme() -> None:
    """Flip between light and dark mode and remember it in the URL."""
    st.session_state.dark_mode = not st.session_state.dark_mode
    if st.session_state.dark_mode:
        st.query_params["theme"] = "dark"
    else:
        st.query_params.pop("theme", None)


inject_theme(st.session_state.dark_mode)

WINDOWS = ui.WINDOW_LABELS
REFRESH_CHOICES = [1.0, 2.0, 4.0, 8.0]
FRAME_CHOICES = [1, 2, 5, 10]
WINDOW_SHORT = {900: "15m", 3600: "1h", 10800: "3h"}
TAB_LABELS = ["Overview", "Signal", "Hardware", "Health", "Telemetry"]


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
    # Remember when each active flag was first raised, so a persistent fault stays
    # visible after routine events push its log entry out of short feeds.
    onsets = st.session_state.flag_onsets
    active = {flag.code for flag in frame.health.flags}
    for code in active - onsets.keys():
        onsets[code] = frame.timestamp_s
    for code in onsets.keys() - active:
        del onsets[code]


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
    st.session_state.flag_onsets = {}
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


def _on_source_change() -> None:
    """Open a newly selected scenario or seed with populated demo history.

    Charts are never blank after a switch; Reset still replays from frame zero
    for anyone who wants to watch a fault start live.
    """
    scenario_key = st.session_state.get("scenario_choice", "normal")
    seed = int(st.session_state.get("seed_input", 7))
    _reset(scenario_key, seed, prefill=int(DEMO["prefill_frames"]))


def _on_seek() -> None:
    """Jump to the frame chosen on the playback slider, then pause."""
    target = int(st.session_state.frame_seek)
    count = st.session_state.source.frame_count
    # While playing, the app moves the slider every tick and the browser sends
    # those positions back as changes. Ignore echoes of positions we set.
    if target == count:
        return
    if st.session_state.running and target in st.session_state.get("seek_pushed", ()):
        return
    st.session_state.running = False
    # The slider lives in a fragment; ask it for one full rerun so the play
    # button and every panel reflect the new frame and the paused state.
    st.session_state.seek_pending = True
    if target > count:
        _advance(target - count)
    elif target < count:
        _reset(
            st.session_state.active_scenario,
            st.session_state.active_seed,
            prefill=target,
        )


def _render_tab_content(label: str) -> None:
    """Render one tab from the latest session state."""
    frame = st.session_state.current
    if frame is None:
        return
    history = st.session_state.history
    events = st.session_state.events
    window_s = int(st.session_state.get("window_s", 900))

    ui.tab_subtitle(TAB_SUBTITLES[label])
    if label == "Overview":
        render_overview(
            frame,
            history,
            events,
            st.session_state.source.at_end,
            window_s,
            st.session_state.flag_onsets,
        )
    elif label == "Signal":
        render_signal(frame, history, window_s)
    elif label == "Hardware":
        render_hardware(frame, history, events, window_s)
    elif label == "Health":
        render_health(frame, history, window_s)
    elif label == "Telemetry":
        render_telemetry(frame, events)


def _live_interval() -> float | None:
    """Return the fragment refresh period, or None while paused."""
    if not st.session_state.running:
        return None
    return 1.0 / max(0.25, float(st.session_state.get("refresh_hz", 4.0)))


_ensure_state()

# ── Current frame ────────────────────────────────────────────────────────────
frame: Frame | None = st.session_state.current
if frame is None:
    st.error("No frame is available. Reset the scenario to restart the stream.")
    st.stop()

at_end = st.session_state.source.at_end
window_s = int(st.session_state.get("window_s", 900))
live_interval = _live_interval()
scenario_key = st.session_state.active_scenario


@st.fragment(run_every=live_interval, key="live_health")
def _live_health() -> None:
    """Keep the nav health pill in sync without a full page rerun."""
    current = st.session_state.current
    if current is not None:
        st.markdown(workbench.health_pill(current), unsafe_allow_html=True)


@st.fragment(run_every=live_interval, key="live_events")
def _live_events() -> None:
    """Recent events with active faults pinned, for the nav event popover."""
    current = st.session_state.current
    if current is not None:
        st.markdown('<div class="gnssr-side-label">Event log</div>', unsafe_allow_html=True)
        ui.event_feed(
            st.session_state.events,
            limit=10,
            active_flags=current.health.flags,
            flag_onsets=st.session_state.flag_onsets,
        )


@st.fragment(run_every=live_interval, key="live_seek")
def _live_seek() -> None:
    """Frame counter and seek slider for the playback bar."""
    if st.session_state.pop("seek_pending", False):
        st.rerun(scope="app")
    total = int(DEMO["scenario_frames"])
    current_frame = st.session_state.source.frame_count
    st.session_state.frame_seek = current_frame
    pushed = st.session_state.setdefault("seek_pushed", [])
    pushed.append(current_frame)
    del pushed[:-40]
    st.markdown(
        f'<div class="gnssr-play-label">Frame {current_frame:,} / {total:,}</div>',
        unsafe_allow_html=True,
    )
    st.slider(
        "Frame",
        min_value=1,
        max_value=total,
        key="frame_seek",
        on_change=_on_seek,
        label_visibility="collapsed",
    )


@st.fragment(run_every=live_interval, key="live_console")
def _live_console(label: str) -> None:
    """Advance playback and redraw only the active tab."""
    if st.session_state.running:
        _advance(int(st.session_state.frames_per_refresh))
        if st.session_state.source.at_end:
            st.session_state.running = False
            st.rerun(scope="app")
    _render_tab_content(label)


# ── Top navigation: brand · tabs · health · mode · events · settings ─────────
with st.container(key="navbar"):
    brand, _spacer, health, mode_col, events_col, settings_col = st.columns(
        [2.2, 5.0, 3.0, 0.42, 0.42, 1.05], vertical_alignment="center"
    )
    with brand:
        st.markdown(workbench.nav_brand(), unsafe_allow_html=True)
    with health:
        _live_health()
    with mode_col:
        dark = st.session_state.dark_mode
        st.button(
            ":material/light_mode:" if dark else ":material/dark_mode:",
            key="theme_toggle",
            help="Switch to light mode" if dark else "Switch to dark mode",
            on_click=_on_toggle_theme,
        )
    with events_col:
        with st.popover(":material/terminal:", help="Event log"):
            _live_events()
    with settings_col:
        with st.popover(":material/settings: Settings"):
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
            st.number_input(
                "Random seed",
                min_value=0,
                max_value=9999,
                value=7,
                step=1,
                key="seed_input",
                on_change=_on_source_change,
            )
            st.caption(
                f"Playback: {st.session_state.frames_per_refresh} frames every "
                f"{1.0 / float(st.session_state.refresh_hz):.2f} s. Each scenario "
                "opens with demo history; Reset returns to frame zero."
            )
            st.markdown('<div class="gnssr-side-label">Export</div>', unsafe_allow_html=True)
            st.download_button(
                "HISTORY CSV",
                data=history_csv(st.session_state.history),
                file_name=f"gnssr_history_{scenario_key}.csv",
                mime="text/csv",
                use_container_width=True,
            )
            ui.disclosure()
            st.caption(
                "Source: DEMO STREAM. Calibration age "
                f"{format_age(frame.hardware.calibration_age_s)}."
            )

# ── Floating playback bar ────────────────────────────────────────────────────
with st.container(key="playbar"):
    run_col, step_col, reset_col, seek_col, window_col, scenario_col = st.columns(
        [1.2, 0.8, 0.85, 3.0, 1.55, 2.0], vertical_alignment="bottom"
    )
    with run_col:
        running = st.session_state.running
        st.button(
            "Pause" if running else ("At end" if at_end else "Resume"),
            icon=":material/pause:" if running else ":material/play_arrow:",
            on_click=_on_toggle_running,
            key="playbar_run",
            type="primary",
            use_container_width=True,
            disabled=at_end,
        )
    with step_col:
        st.button(
            "Step",
            on_click=_on_step,
            key="playbar_step",
            use_container_width=True,
            disabled=at_end,
        )
    with reset_col:
        st.button(
            "Reset",
            on_click=_on_reset,
            key="playbar_reset",
            use_container_width=True,
        )
    with seek_col:
        _live_seek()
    with window_col:
        st.segmented_control(
            "Quick time window",
            options=list(WINDOWS),
            format_func=lambda value: WINDOW_SHORT.get(value, WINDOWS[value]),
            key="window_s",
            required=True,
        )
    with scenario_col:
        st.selectbox(
            "Scenario",
            options=list(SCENARIOS),
            format_func=lambda key: SCENARIOS[key].label,
            key="scenario_choice",
            on_change=_on_source_change,
        )

# ── Tabs (drawn inside the nav bar by the theme) ─────────────────────────────
# Lazy, stateful tabs: only the active tab executes, so a live tick never
# rebuilds hidden charts or tables.
tabs = st.tabs(TAB_LABELS, key="active_tab", on_change="rerun")
for label, tab in zip(TAB_LABELS, tabs):
    with tab:
        if tab.open:
            _live_console(label)
