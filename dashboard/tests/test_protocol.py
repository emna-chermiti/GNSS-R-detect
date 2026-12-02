"""Protocol framing, CRC and payload round-trip tests."""

import struct

import pytest

from dashboard.backend.protocol import (
    CRC_SIZE,
    HEADER,
    HOST_PAYLOAD,
    MCU_PAYLOAD,
    SYNC,
    TYPE_HOST,
    TYPE_MCU,
    VERSION,
    CrcError,
    HostPayload,
    McuPayload,
    ProtocolError,
    crc16_ccitt_false,
    decode_frame,
    encode_frame,
    encode_host_frame,
    encode_mcu_frame,
)


def test_crc_test_vector():
    """CRC-16/CCITT-FALSE of ASCII '123456789' is 0x29B1."""
    assert crc16_ccitt_false(b"123456789") == 0x29B1


def test_host_frame_layout_and_crc_coverage():
    payload = HostPayload(-130.0, -136.5, -140.25, 0.5, 0.25)
    frame = encode_host_frame(payload)

    assert frame[:2] == SYNC
    assert frame[2] == VERSION
    assert frame[3] == TYPE_HOST
    assert struct.unpack_from("<H", frame, 4)[0] == HOST_PAYLOAD.size
    assert len(frame) == HEADER.size + HOST_PAYLOAD.size + CRC_SIZE

    received_crc = struct.unpack_from("<H", frame, len(frame) - CRC_SIZE)[0]
    assert received_crc == crc16_ccitt_false(frame[2:-CRC_SIZE])


def test_host_payload_round_trip():
    payload = HostPayload(-130.0, -136.5, -140.25, 0.5, 0.25)
    decoded = decode_frame(encode_host_frame(payload))

    assert decoded.frame_type == TYPE_HOST
    assert decoded.payload == payload


def test_mcu_payload_round_trip():
    payload = McuPayload(25.5, -1.25, 0x05, 2, 0b1010, 1234, 5000, 100)
    decoded = decode_frame(encode_mcu_frame(payload))

    assert decoded.frame_type == TYPE_MCU
    assert decoded.payload == payload


def test_payload_sizes_match_firmware_header():
    assert HOST_PAYLOAD.size == 20
    assert MCU_PAYLOAD.size == 17


def test_corrupted_payload_byte_is_rejected_by_crc():
    frame = bytearray(encode_host_frame(HostPayload(-130.0, -136.5, -140.0, 0.5, 0.25)))
    frame[-CRC_SIZE - 1] ^= 0xFF

    with pytest.raises(CrcError):
        decode_frame(bytes(frame))


def test_corrupted_crc_is_rejected():
    frame = bytearray(encode_mcu_frame(McuPayload(25.0, 0.1, 0, 0, 0, 1000, 5000, 100)))
    frame[-1] ^= 0xFF

    with pytest.raises(CrcError):
        decode_frame(bytes(frame))


def test_bad_sync_is_rejected():
    frame = bytearray(encode_host_frame(HostPayload(-130.0, -136.5, -140.0, 0.5, 0.25)))
    frame[0] = 0x00

    with pytest.raises(ProtocolError, match="sync"):
        decode_frame(bytes(frame))


def test_truncated_frame_is_rejected():
    frame = encode_host_frame(HostPayload(-130.0, -136.5, -140.0, 0.5, 0.25))

    with pytest.raises(ProtocolError):
        decode_frame(frame[:-1])


def test_unknown_frame_type_is_rejected():
    frame = encode_frame(0x7F, b"\x00")

    with pytest.raises(ProtocolError, match="type"):
        decode_frame(frame)


def test_wrong_payload_length_is_rejected():
    frame = encode_frame(TYPE_HOST, b"\x00" * 4)

    with pytest.raises(ProtocolError, match="length"):
        decode_frame(frame)


def test_unsupported_version_is_rejected_after_crc_check():
    body = struct.pack("<BBH", 2, TYPE_HOST, HOST_PAYLOAD.size)
    body += HOST_PAYLOAD.pack(-130.0, -136.5, -140.0, 0.5, 0.25)
    frame = SYNC + body + struct.pack("<H", crc16_ccitt_false(body))

    with pytest.raises(ProtocolError, match="version"):
        decode_frame(frame)


def test_frame_type_out_of_range_is_rejected():
    with pytest.raises(ProtocolError):
        encode_frame(256, b"")


def test_mcu_integer_field_out_of_range_is_rejected():
    payload = McuPayload(25.0, 0.1, 0x100, 0, 0, 1000, 5000, 100)

    with pytest.raises(ProtocolError, match="channel_flags"):
        encode_mcu_frame(payload)
