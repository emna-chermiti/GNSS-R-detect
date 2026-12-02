"""Telemetry packet, decoded payload and event-log tab."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard.backend.protocol import (
    CHANNEL_FLAG_CAL_TONE_LEAK,
    CHANNEL_FLAG_LNA_DIRECT_DISABLED,
    CHANNEL_FLAG_LNA_REFLECTED_DISABLED,
    CRC_SIZE,
    FRAME_OVERHEAD,
    HEADER,
    HOST_PAYLOAD,
    MCU_PAYLOAD,
    SYNC,
    TYPE_HOST,
    TYPE_MCU,
    VERSION,
)
from dashboard.backend.source import Event, Frame
from dashboard import ui
from dashboard.common import events_csv, events_table


def _hex_dump(data: bytes, width: int = 16) -> str:
    """Format bytes as an offset-prefixed hexadecimal dump."""
    lines = []
    for offset in range(0, len(data), width):
        chunk = data[offset : offset + width]
        lines.append(
            f"{offset:04X}  " + " ".join(f"{byte:02X}" for byte in chunk)
        )
    return "\n".join(lines)


def _packet_frame(frame: Frame) -> pd.DataFrame:
    """Build the encoded-packet overview table."""
    rows = [
        {
            "Packet": "Host",
            "Type": f"0x{TYPE_HOST:02X}",
            "Header": f"{HEADER.size} B",
            "Payload": f"{HOST_PAYLOAD.size} B",
            "Frame": f"{len(frame.host_packet)} B",
            "CRC": "OK" if frame.host_packet_ok else "FAILED",
        },
        {
            "Packet": "MCU",
            "Type": f"0x{TYPE_MCU:02X}",
            "Header": f"{HEADER.size} B",
            "Payload": f"{MCU_PAYLOAD.size} B",
            "Frame": f"{len(frame.mcu_packet)} B",
            "CRC": "OK" if frame.mcu_packet_ok else "FAILED",
        },
    ]
    return pd.DataFrame(rows)


def _host_frame(frame: Frame) -> pd.DataFrame:
    """Build the decoded host-payload table."""
    payload = frame.host_payload
    rows = [
        ("Direct power", f"{payload.direct_power_dbm:.2f} dBm"),
        ("Reflected power", f"{payload.reflected_power_dbm:.2f} dBm"),
        ("Noise floor", f"{payload.noise_floor_dbm:.2f} dBm"),
        ("Correlation peak", f"{payload.correlation_peak:.1f}"),
        ("Correlation noise", f"{payload.correlation_noise:.1f}"),
    ]
    return pd.DataFrame(rows, columns=["Field", "Value"])


def _mcu_frame(frame: Frame) -> pd.DataFrame:
    """Build the decoded MCU-payload table."""
    payload = frame.mcu_payload
    rows = [
        ("RF temperature", f"{payload.rf_temperature_c:.2f} °C"),
        ("Calibration error", f"{payload.calibration_error_db:+.3f} dB"),
        ("Mode", f"{payload.mode} · {frame.mode.replace('_', ' ')}"),
        (
            "Switch state",
            f"0x{payload.switch_state:02X} · {payload.switch_state:04b}",
        ),
        ("ADC counts", f"{payload.adc_counts}"),
        (
            "Supply",
            f"{payload.supply_mv} mV · {payload.supply_mv / 1000.0:.3f} V",
        ),
        ("Current", f"{payload.current_ma} mA"),
        ("Channel flags", f"0x{payload.channel_flags:02X}"),
    ]
    return pd.DataFrame(rows, columns=["Field", "Value"])


def _flag_frame(frame: Frame) -> pd.DataFrame:
    """Build the decoded MCU channel-flag table."""
    flags = frame.mcu_payload.channel_flags
    rows = [
        {
            "Flag": "Direct LNA disabled",
            "Bit": "0x01",
            "Set": "Yes" if flags & CHANNEL_FLAG_LNA_DIRECT_DISABLED else "No",
        },
        {
            "Flag": "Reflected LNA disabled",
            "Bit": "0x02",
            "Set": (
                "Yes" if flags & CHANNEL_FLAG_LNA_REFLECTED_DISABLED else "No"
            ),
        },
        {
            "Flag": "Cal tone leak",
            "Bit": "0x04",
            "Set": "Yes" if flags & CHANNEL_FLAG_CAL_TONE_LEAK else "No",
        },
    ]
    return pd.DataFrame(rows)


def render_telemetry(frame: Frame, events: list[Event]) -> None:
    """Render the embedded-engineering telemetry console."""
    ui.metric_strip(
        [
            ("Host packet", "OK" if frame.host_packet_ok else "FAILED", "ok" if frame.host_packet_ok else "fault"),
            ("MCU packet", "OK" if frame.mcu_packet_ok else "FAILED", "ok" if frame.mcu_packet_ok else "fault"),
            ("CRC errors", str(frame.crc_errors), "fault" if frame.crc_errors else "ok"),
            ("Events logged", str(len(events)), "blue"),
            ("Host frame", f"{len(frame.host_packet)} B", "neutral"),
            ("MCU frame", f"{len(frame.mcu_packet)} B", "neutral"),
            ("Overhead", f"{FRAME_OVERHEAD} B", "neutral"),
        ]
    )

    with st.container(border=True):
        ui.panel_header("Packet overview", "ENCODED FRAMES", "cyan")
        ui.table(_packet_frame(frame))
        st.caption(
            f"Each frame carries one host packet and one MCU packet. Frame "
            f"overhead is {FRAME_OVERHEAD} B: {SYNC.hex(' ').upper()} sync "
            f"(2 B), version/type/length header ({HEADER.size - 2} B), and "
            f"CRC-16/CCITT-FALSE ({CRC_SIZE} B)."
        )

    if not frame.host_packet_ok:
        st.error(
            "Host packet CRC failed. The decoded host payload below is the "
            "transmitted value and was not used for this frame."
        )

    left, right = st.columns(2, gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("Host packet · type 0x01", "HEX DUMP", "cyan")
            st.code(_hex_dump(frame.host_packet), language=None)
            st.caption(
                f"{len(frame.host_packet)} B · CRC "
                f"{'valid' if frame.host_packet_ok else 'invalid'} · sync "
                f"{SYNC.hex(' ').upper()}"
            )

    with right:
        with st.container(border=True):
            ui.panel_header("MCU packet · type 0x02", "HEX DUMP", "blue")
            st.code(_hex_dump(frame.mcu_packet), language=None)
            st.caption(
                f"{len(frame.mcu_packet)} B · CRC "
                f"{'valid' if frame.mcu_packet_ok else 'invalid'} · version "
                f"{VERSION}"
            )

    left, right = st.columns(2, gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("Decoded host payload", "SIGNAL RESULTS", "cyan")
            ui.table(_host_frame(frame))
            st.caption(
                "Direct power, reflected power, noise floor, correlation peak "
                "and correlation noise as packed on the wire."
            )

    with right:
        with st.container(border=True):
            ui.panel_header("Decoded MCU payload", "MONITOR RESULTS", "blue")
            ui.table(_mcu_frame(frame))
            st.caption(
                "RF temperature, calibration error, channel flags, mode, switch "
                "state, ADC, supply and current as packed on the wire."
            )

    left, right = st.columns([1.0, 1.25], gap="small")
    with left:
        with st.container(border=True):
            ui.panel_header("MCU channel flags", "DECODED BITS", "blue")
            ui.table(_flag_frame(frame))
            st.caption(
                "Bit 0x01 direct LNA disabled · 0x02 reflected LNA disabled · "
                "0x04 calibration tone leak."
            )

    with right:
        with st.container(border=True):
            ui.panel_header("Event log", f"{len(events)} EVENTS", "amber")
            if events:
                info = sum(event.level == "info" for event in events)
                warn = sum(event.level == "warn" for event in events)
                fault = sum(event.level == "fault" for event in events)
                st.caption(
                    f"{info} info · {warn} warning · {fault} fault · newest first"
                )
            st.download_button(
                "EVENT CSV",
                data=events_csv(events),
                file_name=f"gnssr_events_{frame.frame_index + 1:04d}.csv",
                mime="text/csv",
                use_container_width=True,
            )
            events_table(events, height=300)

    with st.expander("Protocol reference"):
        st.markdown(
            f"""
            **Frame layout**

            `sync (2 B) | version (1 B) | type (1 B) | length (2 B) | payload (N B) | CRC (2 B)`

            - Sync: `{SYNC.hex(' ').upper()}`
            - Version: `{VERSION}`
            - Header struct: `{HEADER.format}` ({HEADER.size} B)
            - Host payload: `{HOST_PAYLOAD.format}` ({HOST_PAYLOAD.size} B), type `0x{TYPE_HOST:02X}`
            - MCU payload: `{MCU_PAYLOAD.format}` ({MCU_PAYLOAD.size} B), type `0x{TYPE_MCU:02X}`
            - CRC: CRC-16/CCITT-FALSE, {CRC_SIZE} B
            - Channel flags: `0x01` direct LNA disabled, `0x02` reflected LNA disabled, `0x04` cal tone leak

            The C mirror of these packed structs is in `firmware/telemetry.h`.
            """
        )

    with st.container(border=True):
        ui.panel_header("About & glossary", "PLAIN ENGLISH", "green")
        st.caption(
            "This dashboard simulates a two-channel L1 GNSS-R reflectometer. "
            "The direct channel faces the sky; the reflected channel faces the "
            "ground. Their power ratio reveals surface changes. Every reading "
            "is synthetic, and any value with a small ? has a hover definition."
        )
        ui.glossary()
