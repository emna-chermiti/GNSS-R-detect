"""Workbench shell pieces: nav bar status and the Signal tab's hero panels.

Everything here renders from the current ``Frame`` only, like the rest of the
dashboard, and reuses the shared state mappings and glossary from ``ui``.
"""

from __future__ import annotations

import streamlit as st

from dashboard.backend.config import HEALTH, PROJECT_NAME, SIMULATION_BANNER
from dashboard.backend.source import Frame
from dashboard.glossary import TERM_TIPS
from dashboard.ui import (
    _escape,
    calibration_state,
    channel_state,
    health_state,
    temperature_state,
    tooltip,
)

VERDICT_SHORT = {
    "HARDWARE": ("Hardware suspected", "fault"),
    "ENVIRONMENT": ("Surface change", "warn"),
}


def verdict_short(frame: Frame) -> tuple[str, str]:
    """Return a short verdict label and state for compact displays."""
    for prefix, result in VERDICT_SHORT.items():
        if frame.classification.verdict.startswith(prefix):
            return result
    return "No change", "ok"


def nav_brand() -> str:
    """Logo on the left of the top navigation bar.

    The mark draws the measurement itself: a satellite's signal reaching the
    receiver directly (dashed) and by reflection off the Earth's surface (the
    V path), with a ripple where it reflects.
    """
    name = _escape(PROJECT_NAME)
    return (
        f'<div class="gnssr-nav-brand" title="{name}">'
        f'<svg class="gnssr-logo" viewBox="0 0 56 56" role="img" aria-label="{name}">'
        "<defs>"
        '<linearGradient id="gnssr-logo-bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#7d6ef2"/><stop offset="1" stop-color="#4632c4"/>'
        "</linearGradient>"
        '<clipPath id="gnssr-logo-clip"><rect width="56" height="56" rx="16"/></clipPath>'
        "</defs>"
        '<g clip-path="url(#gnssr-logo-clip)">'
        '<rect width="56" height="56" fill="url(#gnssr-logo-bg)"/>'
        # Earth's limb along the bottom edge
        '<circle cx="28" cy="94" r="52" fill="#fff" fill-opacity="0.14"/>'
        '<circle cx="28" cy="94" r="52" fill="none" stroke="#fff" stroke-opacity="0.45" stroke-width="1.2"/>'
        "</g>"
        # direct path (dashed) and reflected path (V)
        '<path d="M18.5 15.5 L40.5 17.5" fill="none" stroke="#fff" stroke-opacity="0.7" '
        'stroke-width="1.6" stroke-linecap="round" stroke-dasharray="0.1 3.6"/>'
        '<path d="M17 19 L28 42 L40.5 21" fill="none" stroke="#fff" stroke-width="2.4" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
        # ripple at the specular point
        '<path d="M23.5 46.5 q4.5 -3.2 9 0" fill="none" stroke="#fff" stroke-opacity="0.6" '
        'stroke-width="1.3" stroke-linecap="round"/>'
        # satellite: body and two solar panels
        '<g transform="rotate(-32 15 15)" fill="#fff">'
        '<rect x="12.6" y="12.6" width="4.8" height="4.8" rx="1"/>'
        '<rect x="4.6" y="13.2" width="6.8" height="3.6" rx="0.8"/>'
        '<rect x="18.6" y="13.2" width="6.8" height="3.6" rx="0.8"/>'
        "</g>"
        # receiver with a reception ring
        '<circle cx="43" cy="18" r="6.2" fill="none" stroke="#fff" stroke-opacity="0.35" stroke-width="1.2"/>'
        '<circle cx="43" cy="18" r="3.1" fill="#fff"/>'
        "</svg></div>"
    )


def health_pill(frame: Frame) -> str:
    """Overall status pill for the navigation bar, plus the synthetic-data badge."""
    state = health_state(frame)
    _, verdict_state = verdict_short(frame)
    if state == "fault" or verdict_state == "fault":
        label, state = "Hardware Fault", "fault"
    elif state == "warn":
        label = "Warning"
    elif verdict_state == "warn":
        label, state = "Surface Change", "warn"
    else:
        label = "System Healthy"
    return (
        '<div class="gnssr-nav-right">'
        f'<span class="gnssr-sim-badge" title="{_escape(SIMULATION_BANNER)}">SIMULATED DATA</span>'
        f'<span class="gnssr-health-pill {state}" title="{_escape(TERM_TIPS["Confidence"])}">'
        f'<span class="dot"></span>{label} · {frame.health.confidence:.1f}%</span>'
        "</div>"
    )


def _minus(value: str) -> str:
    """Use a true minus sign for display."""
    return value.replace("-", "−")


def _svg_text(x: float, y: float, text: str, cls: str = "", anchor: str = "middle") -> str:
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{_escape(text)}</text>'


def _svg_node(
    x: float, y: float, w: float, h: float, title: str, value: str, status: str, tip: str
) -> str:
    cx = x + w / 2
    return (
        f'<g class="node"><title>{_escape(tip)}</title>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>'
        f"{_svg_text(cx, y + 25, title)}{_svg_text(cx, y + 46, value)}"
        f'<circle class="status {status}" cx="{x + w - 9}" cy="{y + 9}" r="4"/></g>'
    )


def _edge_label(x: float, y: float, text: str, tip: str) -> str:
    return (
        f"<g><title>{_escape(tip)}</title>"
        f'<circle class="edge-dot" cx="{x}" cy="{y - 5}" r="3.5"/>'
        f'{_svg_text(x + 14, y, text, "edge-label", "start")}</g>'
    )


def signal_flow(frame: Frame) -> None:
    """Draw the live hardware signal flow: antennas, ratio, calibration, verdict."""
    direct = frame.signal.direct_snr_db
    reflected = frame.signal.reflected_snr_db
    cal = frame.hardware.calibration_error_db
    verdict_label, verdict_state = verdict_short(frame)

    def channel_dot(snr_db: float, channel: str) -> str:
        """Channel colour while healthy; the status colour when it is not."""
        state = channel_state(snr_db)
        return channel if state == "ok" else state

    def antenna(xc: int) -> str:
        return f'<path class="antenna" d="M{xc - 15} 14 H{xc + 15} L{xc} 40 Z M{xc} 40 V58"/>'

    svg = (
        '<svg viewBox="0 0 360 560" role="img" aria-label="Hardware signal flow">'
        '<defs><marker id="gnssr-arrow" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path class="arrow-head" d="M0 0 L10 5 L0 10 z"/></marker></defs>'
        + antenna(87)
        + antenna(273)
        + _svg_node(12, 58, 150, 60, "Direct L1 Antenna", f"({direct:.1f} dB)",
                    channel_dot(direct, "direct"), TERM_TIPS["Direct SNR"])
        + _svg_node(198, 58, 150, 60, "Reflected L1 Antenna", f"({reflected:.1f} dB)",
                    channel_dot(reflected, "reflected"), TERM_TIPS["Reflected SNR"])
        + '<path class="edge" d="M87 118 V216 H156" marker-end="url(#gnssr-arrow)"/>'
        + '<path class="edge" d="M273 118 V216 H204" marker-end="url(#gnssr-arrow)"/>'
        + _edge_label(72, 170, f"{direct:.1f} dB", TERM_TIPS["Direct SNR"])
        + _edge_label(258, 170, f"{reflected:.1f} dB", TERM_TIPS["Reflected SNR"])
        + "<g><title>Reflected/direct power ratio (R_raw)</title>"
        + '<circle class="combiner" cx="180" cy="216" r="21"/>'
        + '<path class="glyph" d="M170 226 L190 206 M182 206 H190 V214 M170 214 L176 220"/></g>'
        + '<path class="edge" d="M180 237 V330" marker-end="url(#gnssr-arrow)"/>'
        + f'<g><title>{_escape(TERM_TIPS["Cal error"])}</title>'
        + _svg_text(166, 290, _minus(f"{cal:+.2f} dB"), "edge-label", "end")
        + '<path class="glyph" d="M172 292 L186 272 M178 294 L192 274"/>'
        + '<path class="glyph" d="M206 284 h10 q5 -14 10 0 q5 10 10 0"/>'
        + '<rect class="glyph" x="250" y="274" width="22" height="16" rx="3"/>'
        + '<path class="glyph" d="M255 282 h12 M258 278 v8 M264 278 v8"/></g>'
        + _svg_node(105, 330, 150, 60, "RF Calibration", _minus(f"({cal:+.2f} dB)"),
                    calibration_state(cal), TERM_TIPS["Calibration"])
        + '<path class="edge" d="M180 390 V480" marker-end="url(#gnssr-arrow)"/>'
        + _edge_label(194, 440, _minus(f"{frame.r_corrected_db:+.2f} dB"), TERM_TIPS["R corrected"])
        + _svg_node(105, 480, 150, 60, "Surface Verdict", f"({verdict_label})",
                    verdict_state, frame.classification.explanation)
        + "</svg>"
    )
    st.markdown(f'<div class="gnssr-flow">{svg}</div>', unsafe_allow_html=True)


def hero_metrics(frame: Frame) -> None:
    """Large stacked metric strip: confidence, R corrected, RF temperature, flags."""
    confidence = frame.health.confidence
    conf_state = health_state(frame)
    temp = frame.hardware.temperature_c
    temp_state = temperature_state(temp)
    temp_limit = float(HEALTH["temp_high_c"])
    temp_segments = max(1, min(5, round(5 * temp / temp_limit)))
    flags = frame.health.flags

    def label(text: str, key: str) -> str:
        return f'<div class="label">{tooltip(text, TERM_TIPS.get(key))}</div>'

    temp_pills = "".join(
        f'<span class="pill{" on " + temp_state if i < temp_segments else ""}"></span>'
        for i in range(5)
    )
    flag_pills = "".join(
        f'<span class="{"pill" if i == 0 else "pip"}'
        f'{" on " + flags[i].severity if i < len(flags) else ""}"></span>'
        for i in range(5)
    )
    flag_names = ", ".join(flag.code for flag in flags) or "No active flags"
    meter = max(0.0, min(100.0, confidence))
    st.markdown(
        '<div class="gnssr-metrics">'
        f'<div class="gnssr-metric">{label("Confidence", "Confidence")}'
        f'<div class="value {conf_state}">{confidence:.1f}%</div>'
        f'<div class="gnssr-meter {conf_state}"><div class="fill" style="width:{meter:.1f}%"></div>'
        f'<span class="txt">{confidence:.1f}%</span></div></div>'
        f'<div class="gnssr-metric">{label("R Corrected", "R corrected")}'
        f'<div class="value">{_minus(f"{frame.r_corrected_db:.2f}")}</div><div class="sub">dB</div></div>'
        f'<div class="gnssr-metric">{label("RF Temp", "RF temp")}'
        f'<div class="value {temp_state}">{temp:.1f}<span class="unit">°C</span></div>'
        f'<div class="gnssr-pills" title="Share of the {temp_limit:.0f} °C limit">{temp_pills}</div></div>'
        f'<div class="gnssr-metric">{label("Flags", "Flags")}'
        f'<div class="value {conf_state}">{len(flags)}</div>'
        f'<div class="gnssr-pills" title="{_escape(flag_names)}">{flag_pills}</div></div>'
        "</div>",
        unsafe_allow_html=True,
    )
