"""Little-endian telemetry framing, payload structs and CRC-16/CCITT-FALSE."""

from __future__ import annotations

import struct
from dataclasses import dataclass

# Wire constants (mirrored in firmware/telemetry.h)
SYNC = b"\xA5\x5A"
VERSION = 1
TYPE_HOST = 0x01
TYPE_MCU = 0x02

# channel_flags bits in the MCU payload
CHANNEL_FLAG_LNA_DIRECT_DISABLED = 0x01
CHANNEL_FLAG_LNA_REFLECTED_DISABLED = 0x02
CHANNEL_FLAG_CAL_TONE_LEAK = 0x04

HEADER = struct.Struct("<2sBBH")          # sync, version, type, length
HOST_PAYLOAD = struct.Struct("<5f")       # 20 bytes
MCU_PAYLOAD = struct.Struct("<ffBBBHHH")  # 17 bytes
CRC_SIZE = 2
FRAME_OVERHEAD = HEADER.size + CRC_SIZE   # 8 bytes


class ProtocolError(ValueError):
    """Malformed, truncated or unsupported telemetry frame."""


class CrcError(ProtocolError):
    """Frame CRC does not match the received bytes."""


@dataclass(frozen=True)
class HostPayload:
    """Host-supplied signal-processing results (type 0x01)."""

    direct_power_dbm: float
    reflected_power_dbm: float
    noise_floor_dbm: float
    correlation_peak: float
    correlation_noise: float


@dataclass(frozen=True)
class McuPayload:
    """MCU-computed monitoring results (type 0x02)."""

    rf_temperature_c: float
    calibration_error_db: float
    channel_flags: int  # CHANNEL_FLAG_* bits
    mode: int            # index into config.MODES
    switch_state: int    # bit0=S1, bit1=S2, bit2=S3, bit3=S4
    adc_counts: int
    supply_mv: int
    current_ma: int


@dataclass(frozen=True)
class DecodedFrame:
    """A decoded frame type and its typed payload."""

    frame_type: int
    payload: HostPayload | McuPayload


def crc16_ccitt_false(data: bytes) -> int:
    """Return CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF)."""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def encode_frame(frame_type: int, payload: bytes) -> bytes:
    """Encode one frame; CRC covers version, type, length and payload."""
    if not 0 <= frame_type <= 0xFF:
        raise ProtocolError(f"frame type out of range: {frame_type}")
    if len(payload) > 0xFFFF:
        raise ProtocolError(f"payload too long: {len(payload)} bytes")

    header = HEADER.pack(SYNC, VERSION, frame_type, len(payload))
    body = header[len(SYNC):] + payload
    return header + payload + struct.pack("<H", crc16_ccitt_false(body))


def encode_host_frame(payload: HostPayload) -> bytes:
    """Encode a host-supplied signal-processing payload."""
    raw = HOST_PAYLOAD.pack(
        payload.direct_power_dbm,
        payload.reflected_power_dbm,
        payload.noise_floor_dbm,
        payload.correlation_peak,
        payload.correlation_noise,
    )
    return encode_frame(TYPE_HOST, raw)


def _check_uint(name: str, value: int, maximum: int) -> None:
    """Raise ProtocolError unless an integer fits its wire field."""
    if not 0 <= value <= maximum:
        raise ProtocolError(f"{name} out of range: {value}")


def encode_mcu_frame(payload: McuPayload) -> bytes:
    """Encode an MCU-computed monitoring payload."""
    _check_uint("channel_flags", payload.channel_flags, 0xFF)
    _check_uint("mode", payload.mode, 0xFF)
    _check_uint("switch_state", payload.switch_state, 0xFF)
    _check_uint("adc_counts", payload.adc_counts, 0xFFFF)
    _check_uint("supply_mv", payload.supply_mv, 0xFFFF)
    _check_uint("current_ma", payload.current_ma, 0xFFFF)
    raw = MCU_PAYLOAD.pack(
        payload.rf_temperature_c,
        payload.calibration_error_db,
        payload.channel_flags,
        payload.mode,
        payload.switch_state,
        payload.adc_counts,
        payload.supply_mv,
        payload.current_ma,
    )
    return encode_frame(TYPE_MCU, raw)


def decode_frame(data: bytes) -> DecodedFrame:
    """Decode and validate one frame, raising ProtocolError on bad input."""
    if len(data) < FRAME_OVERHEAD:
        raise ProtocolError(f"frame too short: {len(data)} bytes")

    sync, version, frame_type, length = HEADER.unpack_from(data, 0)
    if sync != SYNC:
        raise ProtocolError("bad sync bytes")

    expected_size = FRAME_OVERHEAD + length
    if len(data) != expected_size:
        raise ProtocolError(f"expected {expected_size} bytes, got {len(data)}")

    body = data[len(SYNC): HEADER.size + length]
    crc_received = struct.unpack_from("<H", data, HEADER.size + length)[0]
    crc_calculated = crc16_ccitt_false(body)
    if crc_received != crc_calculated:
        raise CrcError(
            f"CRC mismatch: received 0x{crc_received:04X}, "
            f"calculated 0x{crc_calculated:04X}"
        )
    if version != VERSION:
        raise ProtocolError(f"unsupported version: {version}")

    if frame_type == TYPE_HOST:
        if length != HOST_PAYLOAD.size:
            raise ProtocolError(f"bad host payload length: {length}")
        values = HOST_PAYLOAD.unpack_from(data, HEADER.size)
        return DecodedFrame(TYPE_HOST, HostPayload(*values))

    if frame_type == TYPE_MCU:
        if length != MCU_PAYLOAD.size:
            raise ProtocolError(f"bad MCU payload length: {length}")
        values = MCU_PAYLOAD.unpack_from(data, HEADER.size)
        return DecodedFrame(TYPE_MCU, McuPayload(*values))

    raise ProtocolError(f"unknown frame type: 0x{frame_type:02X}")
