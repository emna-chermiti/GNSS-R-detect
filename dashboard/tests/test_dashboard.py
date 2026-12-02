"""Headless and helper tests for the dashboard."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest

from dashboard.backend.scenarios import Fault
from dashboard.backend.source import SimulatedSource
from dashboard.common import events_csv, history_csv
from dashboard.figures import calibration_figure, detector_figure, snr_history_figure
from dashboard.hardware_view import (
    _calibration_frame,
    _detector_frame,
    _switch_frame,
)
from dashboard.telemetry_view import (
    _flag_frame,
    _hex_dump,
    _host_frame,
    _mcu_frame,
    _packet_frame,
)

APP = Path(__file__).resolve().parents[1] / "app.py"


def _run_app() -> AppTest:
    """Run the dashboard once in Streamlit's headless test harness."""
    return AppTest.from_file(str(APP), default_timeout=45).run()


def _button(app: AppTest, label: str):
    """Return the first button with the requested label."""
    return next(button for button in app.button if button.label == label)


def test_dashboard_renders_toolbar_tabs_and_charts():
    app = _run_app()

    labels = [
        "Overview",
        "Signal",
        "Hardware",
        "Health",
        "Telemetry",
    ]
    assert not app.exception
    assert [tab.label for tab in app.tabs] == labels

    markup: list[str] = []
    plot_count = 0
    for label in labels:
        if label != labels[0]:
            app.session_state["active_tab"] = label
            app.run()
            assert not app.exception
        markup.extend(str(element.value) for element in app.markdown)
        plot_count += len(app.get("plotly_chart"))

    assert any("SIMULATED DATA" in value for value in markup)
    assert plot_count >= 8
    assert sum('class="gnssr-table"' in value for value in markup) >= 8
    assert sum('class="gnssr-tooltip"' in value for value in markup) >= 8
    assert any("System health at a glance" in value for value in markup)
    assert any("About &amp; glossary" in value or "About & glossary" in value for value in markup)
    assert {button.label for button in app.button} >= {"Resume", "Step", "Reset"}
    assert {download.label for download in app.download_button} >= {
        "HISTORY CSV",
        "EVENT CSV",
    }
    assert app.session_state["source"].frame_count == 180
    assert not any("Stage 4" in str(element.value) for element in app.info)


def test_dashboard_step_reset_and_scenario_change():
    app = _run_app()

    _button(app, "Step").click().run()
    assert not app.exception
    assert app.session_state["source"].frame_count == 181
    assert app.session_state["current"].timestamp_s == 180.0

    _button(app, "Reset").click().run()
    assert not app.exception
    assert app.session_state["source"].frame_count == 1
    assert app.session_state["current"].timestamp_s == 0.0

    scenario = next(
        element for element in app.selectbox if element.label == "Scenario"
    )
    scenario.set_value("surface_change").run()
    assert not app.exception
    assert app.session_state["active_scenario"] == "surface_change"
    # A scenario switch opens with the same prefilled history as the first load.
    assert app.session_state["source"].frame_count == 180



def test_active_fault_stays_pinned_in_overview_timeline():
    app = _run_app()
    scenario = next(
        element for element in app.selectbox if element.label == "Scenario"
    )
    scenario.set_value("hardware_degradation").run()
    assert not app.exception
    # The gain fault is raised during the frame 120-124 calibration; by frame 180
    # routine calibration events would push it out of a plain five-row feed.
    assert "GAIN_FAULT" in app.session_state["flag_onsets"]
    timeline = [
        str(element.value)
        for element in app.markdown
        if "gnssr-events" in str(element.value)
    ]
    assert any(
        'class="gnssr-event fault pinned"' in value and "GAIN_FAULT" in value
        for value in timeline
    )


def test_history_and_event_csv_exports_are_well_formed():
    frames = SimulatedSource("hardware_degradation", seed=7).run(130)
    history = [
        {
            "frame": frame.frame_index,
            "time_s": frame.timestamp_s,
            "confidence": frame.health.confidence,
            "rci_db": frame.rci.rci_db,
            "direct_snr_db": frame.signal.direct_snr_db,
            "reflected_snr_db": frame.signal.reflected_snr_db,
            "calibration_error_db": frame.hardware.calibration_error_db,
            "host_packet_ok": frame.host_packet_ok,
        }
        for frame in frames
    ]
    history_text = history_csv(history)
    assert history_text.startswith("frame,time_s,confidence")
    assert history_text.count("\n") == len(history) + 1

    events = [event for frame in frames for event in frame.events]
    event_text = events_csv(events, limit=5)
    assert event_text.startswith("timestamp_s,frame_index,level,message")
    assert event_text.count("\n") == 6


def test_snr_history_respects_selected_window():
    frames = SimulatedSource("normal", seed=7).run(40)
    history = [
        {
            "time_s": frame.timestamp_s,
            "direct_snr_db": frame.signal.direct_snr_db,
            "reflected_snr_db": frame.signal.reflected_snr_db,
        }
        for frame in frames
    ]

    full = snr_history_figure(history, 3600, 6.0)
    assert len(full.data[0].x) == 40

    short = snr_history_figure(history, 15, 6.0)
    assert len(short.data[0].x) == 16
    assert short.data[0].x[0] == 24.0 / 60.0


def test_hardware_tables_follow_frame_state():
    frame = SimulatedSource("normal", seed=7).run(1)[0]

    switches = _switch_frame(frame)
    assert len(switches) == 4
    assert switches.iloc[0]["State"] == 1
    assert switches.iloc[3]["Meaning"] == "direct"

    detector = _detector_frame(frame)
    assert "ADC counts" in set(detector["Quantity"])

    calibration = _calibration_frame(frame)
    assert calibration.iloc[-1]["Value"] == "Within limits"


def test_hardware_fault_status_after_calibration():
    frame = SimulatedSource("hardware_degradation", seed=7).run(125)[-1]

    assert frame.hardware.calibration_finished
    calibration = _calibration_frame(frame)
    assert calibration.iloc[-1]["Value"] == "Fault limit exceeded"


def test_telemetry_packet_and_payload_tables():
    frame = SimulatedSource("normal", seed=7).run(1)[0]

    packets = _packet_frame(frame)
    assert list(packets["Frame"]) == ["28 B", "25 B"]
    assert list(packets["CRC"]) == ["OK", "OK"]

    assert len(_host_frame(frame)) == 5
    assert len(_mcu_frame(frame)) == 8
    flags = _flag_frame(frame)
    assert len(flags) == 3
    assert set(flags["Set"]) == {"No"}
    assert _hex_dump(b"\xA5\x5A\x01") == "0000  A5 5A 01"


def test_corrupted_host_packet_is_marked_failed():
    fault = Fault("corrupt_packet", 1.0, 5)
    frame = SimulatedSource("normal", faults=(fault,), seed=7).run(6)[-1]

    assert not frame.host_packet_ok
    assert frame.crc_errors == 1
    packets = _packet_frame(frame)
    assert packets.iloc[0]["CRC"] == "FAILED"
    assert packets.iloc[1]["CRC"] == "OK"
    assert len(_host_frame(frame)) == 5


def test_history_figures_accept_calibration_data():
    frames = SimulatedSource("hardware_degradation", seed=7).run(125)
    history = [
        {
            "time_s": frame.timestamp_s,
            "calibration_error_db": frame.hardware.calibration_error_db,
            "detector_v": frame.hardware.detector_v,
        }
        for frame in frames
    ]

    calibration = calibration_figure(history, 1.0, 2.0)
    detector = detector_figure(history, 0.55, 1.95)
    assert len(calibration.data[0].x) == 125
    assert len(detector.data[0].x) == 125


def test_theme_toggle_switches_to_dark_and_back():
    app = _run_app()
    assert app.session_state["dark_mode"] is False
    app.button(key="theme_toggle").click().run()
    assert app.session_state["dark_mode"] is True
    assert app.query_params.get("theme") in ("dark", ["dark"])
    assert any("color-scheme: dark" in md.value for md in app.markdown)
    app.button(key="theme_toggle").click().run()
    assert app.session_state["dark_mode"] is False
    assert not any("color-scheme: dark" in md.value for md in app.markdown)
