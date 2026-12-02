"""Reusable HTML components for the aerospace monitoring UI."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from dashboard.backend.config import HEALTH, PROJECT_TAGLINE, SIMULATION_BANNER, S4_CHANNELS
from dashboard.backend.health import Classification, HealthFlag
from dashboard.backend.source import Event, Frame
from dashboard.glossary import GLOSSARY_GROUPS, PANEL_TIPS, TERM_TIPS, meta_tip

WINDOW_LABELS = {900: "15 MIN", 3600: "1 HR", 10800: "3 HR"}
MODE_LABELS = {
    "measurement": "MEAS",
    "rf_calibration": "CAL",
    "noise_reference": "NOISE",
}


def _escape(value: str) -> str:
    """Escape text before inserting it into custom HTML."""
    return html.escape(str(value))


def tooltip(label: str, tip: str | None = None) -> str:
    """Return a label with a small hover-tooltip question mark."""
    if not tip:
        return _escape(label)
    return (
        f'{_escape(label)} <span class="gnssr-tooltip" '
        f'data-tip="{_escape(tip)}" tabindex="0">?</span>'
    )


def format_clock(seconds: float) -> str:
    """Format simulated seconds as HH:MM:SS."""
    total = max(0, int(round(seconds)))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def chip(label: str, state: str = "neutral", tip: str | None = None) -> str:
    """Return one compact status-chip element with an optional hover hint."""
    title = f' title="{_escape(tip)}"' if tip else ""
    return (
        f'<span class="gnssr-chip {state}"{title}><span class="led"></span>'
        f"{_escape(label)}</span>"
    )


def health_state(frame: Frame) -> str:
    """Map active health flags to a coarse system state."""
    if any(flag.severity == "fault" for flag in frame.health.flags):
        return "fault"
    if frame.health.flags:
        return "warn"
    return "ok"


def channel_state(snr_db: float) -> str:
    """Map an SNR value to an operating state using configured limits."""
    if snr_db >= HEALTH["snr_full_db"]:
        return "ok"
    if snr_db >= HEALTH["low_snr_db"]:
        return "warn"
    return "fault"


def calibration_state(error_db: float) -> str:
    """Map calibration error to an operating state using configured limits."""
    magnitude = abs(error_db)
    if magnitude > HEALTH["gain_fault_db"]:
        return "fault"
    if magnitude > HEALTH["gain_drift_warn_db"]:
        return "warn"
    return "ok"


def supply_state(supply_v: float) -> str:
    """Map supply voltage to an operating state."""
    if HEALTH["supply_low_v"] <= supply_v <= HEALTH["supply_high_v"]:
        return "ok"
    return "warn"


def temperature_state(temperature_c: float) -> str:
    """Map RF temperature to an operating state."""
    return "ok" if temperature_c <= HEALTH["temp_high_c"] else "warn"


def current_state(current_ma: float) -> str:
    """Map board current to an operating state."""
    return "ok" if current_ma <= HEALTH["current_high_ma"] else "warn"


def detector_state(detector_v: float) -> str:
    """Map detector voltage to an operating state."""
    if HEALTH["detector_min_v"] <= detector_v <= HEALTH["detector_max_v"]:
        return "ok"
    return "warn"


def packet_state(frame: Frame) -> str:
    """Map packet validity to an operating state."""
    if frame.host_packet_ok and frame.mcu_packet_ok:
        return "ok"
    return "fault"


def rci_state(frame: Frame) -> str:
    """Map the current reflectivity anomaly state."""
    return "warn" if frame.rci.is_anomaly else "ok"


def measurement_state(frame: Frame) -> tuple[str, str]:
    """Return a label and state for the current measurement frame."""
    if frame.measurement_valid:
        return "VALID", "ok"
    if frame.mode == "rf_calibration":
        return "CAL HOLD", "warn"
    return "REJECTED", "fault"


def lna_state(enabled: bool) -> str:
    """Map an LNA enable bit to an operating state."""
    return "ok" if enabled else "fault"


def topbar(frame: Frame, source_label: str = "DEMO STREAM") -> str:
    """Build the compact instrument status bar."""
    flags = frame.health.flags
    hw_state = health_state(frame)
    mode_label = MODE_LABELS.get(frame.mode, frame.mode.upper())
    mode_class = "active" if frame.mode == "measurement" else (
        "cal" if frame.mode == "rf_calibration" else "noise"
    )
    chips = "".join(
        (
            chip(
                f"HEALTH {frame.health.confidence:.1f}%",
                hw_state,
                TERM_TIPS["Confidence"],
            ),
            chip(
                f"DIR {frame.signal.direct_snr_db:.1f} dB",
                channel_state(frame.signal.direct_snr_db),
                TERM_TIPS["Direct SNR"],
            ),
            chip(
                f"REFL {frame.signal.reflected_snr_db:.1f} dB",
                channel_state(frame.signal.reflected_snr_db),
                TERM_TIPS["Reflected SNR"],
            ),
            chip(
                f"CAL {abs(frame.hardware.calibration_error_db):.2f} dB",
                calibration_state(frame.hardware.calibration_error_db),
                TERM_TIPS["Cal error"],
            ),
            chip(
                "HW OK" if not flags else f"HW {len(flags)} FLAG" + ("S" if len(flags) != 1 else ""),
                hw_state,
                TERM_TIPS["Flags"],
            ),
        )
    )
    return f"""
    <div class="gnssr-topbar">
      <div class="gnssr-brand">
        <span class="name">GNSS-R Smart Instrument</span>
        <span class="sub">{_escape(PROJECT_TAGLINE)}</span>
      </div>
      <div class="gnssr-status-row">{chips}</div>
      <div class="gnssr-topmeta">
        <span class="time">T+ {format_clock(frame.timestamp_s)}</span>
        <span class="frame">FRAME {frame.frame_index + 1:,}</span>
        <span class="source" title="{_escape(SIMULATION_BANNER)}">{source_label}</span>
        <span class="mode {mode_class}">{mode_label}</span>
      </div>
    </div>
    """


def scenario_status(frame: Frame, at_end: bool, window_s: int) -> None:
    """Build the compact scenario and frame-integrity status strip."""
    valid_label, valid_state = measurement_state(frame)
    frame_at_end = "SCENARIO COMPLETE" if at_end else (
        "MEASUREMENT VALID" if frame.measurement_valid else valid_label
    )
    end_state = "warn" if at_end else valid_state
    cal_age = (
        "CAL AGE —"
        if frame.hardware.calibration_age_s is None
        else f"CAL AGE {frame.hardware.calibration_age_s:.0f} s"
    )
    chips = "".join(
        (
            chip(
                f"WINDOW {WINDOW_LABELS.get(window_s, '15 MIN')}",
                "neutral",
                "Chart time window for the history panels.",
            ),
            chip(
                frame_at_end,
                end_state,
                "Whether the current frame is a fresh, valid measurement.",
            ),
            chip(
                "CRC PASS" if frame.host_packet_ok else "CRC FAIL",
                packet_state(frame),
                TERM_TIPS["CRC"],
            ),
            chip(
                cal_age,
                calibration_state(frame.hardware.calibration_error_db),
                TERM_TIPS["Cal age"],
            ),
            chip(
                f"GAP {frame.hardware.measurement_gap_frames} FR",
                "neutral",
                TERM_TIPS["Measurement gap"],
            ),
        )
    )
    st.markdown(
        f"""
        <div class="gnssr-scenario-bar">
          <span class="label">Scenario</span>
          <span class="scenario">{_escape(frame.scenario_label)}</span>
          <span class="desc">{_escape(frame.scenario_description)}</span>
          <span class="chips">{chips}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


# __UI_PART2__


def tab_subtitle(text: str) -> None:
    """Render the one-line plain-English description under the tab title."""
    st.markdown(
        f'<div class="gnssr-tab-subtitle">{_escape(text)}</div>',
        unsafe_allow_html=True,
    )


def panel_header(title: str, meta: str = "", accent: str = "cyan") -> None:
    """Render a compact panel header with automatic hover definitions."""
    title_tip = PANEL_TIPS.get(title) or PANEL_TIPS.get(title.split(" · ", 1)[0])
    title_html = tooltip(title, title_tip)
    meta_html = tooltip(meta, meta_tip(meta)) if meta else ""
    st.markdown(
        f'<div class="gnssr-panel-head {accent}">'
        f'<span class="title">{title_html}</span>'
        f'<span class="meta">{meta_html}</span></div>',
        unsafe_allow_html=True,
    )


def metric_strip(items: list[tuple[str, str, str]]) -> None:
    """Render a dense strip of label/value/state cells with hover hints."""
    cells = "".join(
        f'<div class="gnssr-kpi"><span class="label">'
        f'{tooltip(label, TERM_TIPS.get(label))}</span>'
        f'<span class="value {state}">{_escape(value)}</span></div>'
        for label, value, state in items
    )
    st.markdown(f'<div class="gnssr-kpis">{cells}</div>', unsafe_allow_html=True)


def diagnostics(items: list[tuple[str, str, str]]) -> None:
    """Render compact diagnostic rows with automatic hover definitions.

    Items may be (name, value, state) or (name, value, state, tip).
    """
    rows = []
    for item in items:
        name, value, state = item[:3]
        tip = item[3] if len(item) > 3 else TERM_TIPS.get(name)
        rows.append(
            f'<div class="gnssr-diag-row"><span class="name">'
            f'{tooltip(name, tip)}</span>'
            f'<span class="state {state}"><span class="led"></span>'
            f"{_escape(value)}</span></div>"
        )
    st.markdown(f'<div class="gnssr-diag">{"".join(rows)}</div>', unsafe_allow_html=True)


def table(
    data: pd.DataFrame,
    *,
    max_height: int | None = None,
    first_column_tips: bool = True,
) -> None:
    """Render a DataFrame as an HTML table that matches the panel styling.

    Streamlit's native dataframe is a canvas grid and ignores the dashboard
    typography, so small instrument tables use this component instead.
    """
    if data.empty:
        return

    columns = [str(column) for column in data.columns]
    headers = "".join(
        f"<th>{tooltip(column, TERM_TIPS.get(column))}</th>" for column in columns
    )
    body = []
    for _, row in data.iterrows():
        cells = []
        for index, column in enumerate(columns):
            value = str(row[column])
            if index == 0 and first_column_tips:
                tip = TERM_TIPS.get(value)
                if tip is None and " · " in value:
                    tip = TERM_TIPS.get(value.split(" · ", 1)[0])
                cells.append(f"<td>{tooltip(value, tip)}</td>")
            else:
                cells.append(f"<td>{_escape(value)}</td>")
        body.append(f"<tr>{''.join(cells)}</tr>")

    scroll = " scroll" if max_height else ""
    style = f' style="max-height:{int(max_height)}px"' if max_height else ""
    st.markdown(
        f'<div class="gnssr-table-wrap{scroll}"{style}>'
        f'<table class="gnssr-table"><thead><tr>{headers}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table></div>',
        unsafe_allow_html=True,
    )


def glossary() -> None:
    """Render the plain-English glossary in three compact columns."""
    groups = []
    for heading, terms in GLOSSARY_GROUPS:
        items = ""
        for term in terms:
            definition = TERM_TIPS.get(term, "")
            items += (
                f'<div class="gnssr-glossary-item"><dt>{_escape(term)}</dt>'
                f"<dd>{_escape(definition)}</dd></div>"
            )
        groups.append(
            f'<div class="gnssr-glossary-group">'
            f'<div class="gnssr-glossary-heading">{_escape(heading)}</div>'
            f"<dl>{items}</dl></div>"
        )
    st.markdown(
        f'<div class="gnssr-glossary">{"".join(groups)}</div>',
        unsafe_allow_html=True,
    )


def event_feed(events: list[Event], limit: int = 8) -> None:
    """Render the most recent events as a compact severity-coded feed."""
    if not events:
        st.markdown(
            '<div class="gnssr-events"><div class="gnssr-event info">'
            '<span class="t">--:--</span><span class="led"></span>'
            '<span class="msg">Waiting for the first event.</span></div></div>',
            unsafe_allow_html=True,
        )
        return
    rows = "".join(
        f'<div class="gnssr-event {event.level}">'
        f'<span class="t">{format_clock(event.timestamp_s)[3:]}</span>'
        f'<span class="led"></span>'
        f'<span class="msg">{_escape(event.message)}</span></div>'
        for event in events[-limit:][::-1]
    )
    st.markdown(f'<div class="gnssr-events">{rows}</div>', unsafe_allow_html=True)


def flag_feed(flags: tuple[HealthFlag, ...]) -> None:
    """Render active health flags as a severity-coded feed."""
    if not flags:
        st.markdown(
            '<div class="gnssr-events flags"><div class="gnssr-event info">'
            '<span class="t">OK</span><span class="led"></span>'
            '<span class="msg">No active health flags.</span></div></div>',
            unsafe_allow_html=True,
        )
        return
    rows = "".join(
        f'<div class="gnssr-event {flag.severity}">'
        f'<span class="t">{_escape(flag.code)}</span>'
        f'<span class="led"></span>'
        f'<span class="msg">{_escape(flag.message)}</span></div>'
        for flag in flags
    )
    st.markdown(f'<div class="gnssr-events flags">{rows}</div>', unsafe_allow_html=True)


def verdict(classification: Classification) -> None:
    """Render the classifier verdict and its reasoning."""
    verdict_text = classification.verdict
    if verdict_text.startswith("HARDWARE"):
        state = "fault"
    elif verdict_text.startswith("ENVIRONMENT"):
        state = "warn"
    else:
        state = "ok"
    st.markdown(
        f'<div class="gnssr-verdict-banner {state}">'
        f'<span class="label">DIAGNOSTIC CLASSIFIER</span>'
        f'<span class="summary">{_escape(verdict_text)}</span>'
        f'<span class="detail">{_escape(classification.explanation)}</span></div>',
        unsafe_allow_html=True,
    )


def formula(text: str) -> None:
    """Render a compact monospace formula block."""
    st.markdown(
        f'<div class="gnssr-formula">{_escape(text)}</div>',
        unsafe_allow_html=True,
    )


def disclosure() -> None:
    """Show the synthetic-data disclosure discreetly in the sidebar."""
    st.markdown(
        f'<div class="gnssr-disclosure"><span class="tag">SYNTHETIC DATA</span><br>'
        f"{_escape(SIMULATION_BANNER)}</div>",
        unsafe_allow_html=True,
    )


def rf_chain(frame: Frame) -> None:
    """Render the live switch and channel topology from the current frame."""
    sample = frame.hardware
    switches = sample.switches
    direct_path = "ANT" if switches[0] == 1 else "INT"
    reflected_path = "ANT" if switches[1] == 1 else "INT"
    cal_tone = "ON" if switches[2] == 1 else "OFF"
    tap = S4_CHANNELS.get(switches[3], "—").upper()
    direct_active = direct_path == "ANT" and sample.lna_direct_enabled and switches[3] == 0
    reflected_active = (
        reflected_path == "ANT" and sample.lna_reflected_enabled and switches[3] == 1
    )

    def node(name: str, value: str, active: bool = False, reflected: bool = False) -> str:
        classes = "gnssr-rf-node"
        if active:
            classes += " active"
        if reflected:
            classes += " reflected"
        tip = TERM_TIPS.get(name) or TERM_TIPS.get(name.title())
        return (
            f'<span class="{classes}">{tooltip(name, tip)}'
            f"<small>{_escape(value)}</small></span>"
        )

    arrow = '<span class="gnssr-rf-arrow">›</span>'
    direct_nodes = arrow.join(
        (
            node("SWITCH", direct_path, switches[0] == 1),
            node("LNA", "ON" if sample.lna_direct_enabled else "OFF", sample.lna_direct_enabled),
            node("SAW", "TYP"),
            node("TAP", f"{sample.direct_gain_db:+.1f} dB", direct_active),
        )
    )
    reflected_nodes = arrow.join(
        (
            node("SWITCH", reflected_path, switches[1] == 1, True),
            node("LNA", "ON" if sample.lna_reflected_enabled else "OFF", sample.lna_reflected_enabled, True),
            node("SAW", "TYP", False, True),
            node("TAP", f"{sample.reflected_gain_db:+.1f} dB", reflected_active, True),
        )
    )
    st.markdown(
        f'<div class="gnssr-rf">'
        f'<div class="gnssr-rf-row"><span class="gnssr-rf-label">Direct</span>{direct_nodes}</div>'
        f'<div class="gnssr-rf-row"><span class="gnssr-rf-label">Reflected</span>{reflected_nodes}</div>'
        f'<div class="gnssr-rf-shared">S4 '
        f'{tooltip("TAP", TERM_TIPS["Tap"])} {tap} · '
        f'{tooltip("CAL TONE", TERM_TIPS["Cal tone"])} {cal_tone} · MODE '
        f"{_escape(MODE_LABELS.get(frame.mode, frame.mode.upper()))}</div>"
        "</div>",
        unsafe_allow_html=True,
    )
