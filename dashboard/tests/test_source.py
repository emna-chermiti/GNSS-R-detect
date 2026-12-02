"""Frame composition, telemetry, corruption and serial-source tests."""

from io import BytesIO

import pytest

from dashboard.backend.protocol import (
    TYPE_HOST,
    TYPE_MCU,
    CrcError,
    HostPayload,
    McuPayload,
    ProtocolError,
    decode_frame,
)
from dashboard.backend.scenarios import Fault
from dashboard.backend.source import Frame, SerialSource, SimulatedSource


def _codes(frame: Frame) -> set[str]:
    """Return the active health flag codes for one frame."""
    return {flag.code for flag in frame.health.flags}


def test_first_frame_is_valid_and_contains_both_packets():
    frame = SimulatedSource("normal", seed=7).step()

    assert frame.frame_index == 0
    assert frame.mode == "measurement"
    assert frame.measurement_valid
    assert frame.host_packet_ok
    assert frame.mcu_packet_ok
    assert frame.crc_errors == 0

    host = decode_frame(frame.host_packet)
    mcu = decode_frame(frame.mcu_packet)
    assert host.frame_type == TYPE_HOST
    assert mcu.frame_type == TYPE_MCU
    assert isinstance(host.payload, HostPayload)
    assert isinstance(mcu.payload, McuPayload)
    assert host.payload == frame.host_payload
    assert mcu.payload == frame.mcu_payload
    assert mcu.payload.mode == 0
    assert mcu.payload.switch_state == 0b0011


def test_normal_scenario_stays_healthy():
    frames = SimulatedSource("normal", seed=7).run(130)

    assert all(not _codes(frame) for frame in frames)
    assert all(frame.health.confidence > 75.0 for frame in frames)
    assert frames[-1].rci.rci_db == pytest.approx(0.0, abs=0.3)
    assert not frames[-1].rci.is_anomaly


def test_calibration_frames_hold_last_signal_and_are_invalid():
    frames = SimulatedSource("normal", seed=7).run(66)
    before = frames[59]

    for frame in frames[60:65]:
        assert frame.mode == "rf_calibration"
        assert not frame.measurement_valid
        assert frame.signal is before.signal

    assert frames[60].hardware.calibration_started
    assert any("calibration started" in event.message for event in frames[60].events)
    assert frames[64].hardware.calibration_finished
    assert frames[64].hardware.measurement_gap_frames == 5
    assert frames[65].measurement_valid
    assert frames[65].hardware.measurement_gap_frames == 0
    assert frames[65].hardware.calibration_age_s == pytest.approx(1.0)


def test_corrupted_packet_is_rejected_and_counted():
    source = SimulatedSource(
        "normal", faults=(Fault("corrupt_packet", 1.0, 3),), seed=7
    )
    frames = source.run(5)
    bad = frames[3]

    assert not bad.measurement_valid
    assert not bad.host_packet_ok
    assert bad.mcu_packet_ok
    assert bad.crc_errors == 1
    assert bad.signal is frames[2].signal
    assert any("CRC" in event.message for event in bad.events)
    with pytest.raises(CrcError):
        decode_frame(bad.host_packet)

    assert frames[4].measurement_valid
    assert frames[4].host_packet_ok
    assert frames[4].crc_errors == 1


def test_hardware_scenario_calibrates_gain_step_and_recovers_rci():
    frames = SimulatedSource("hardware_degradation", seed=7).run(126)
    before = frames[89]
    during = frames[100]
    finish = frames[124]
    after = frames[125]

    assert before.cal_error_change_db == pytest.approx(0.0, abs=0.1)
    assert during.corrected_change_db < -1.5
    assert during.classification.verdict.startswith("ENVIRONMENT")
    assert "GAIN_FAULT" not in _codes(during)

    assert finish.hardware.calibration_finished
    assert finish.cal_error_change_db < -2.0
    assert "GAIN_FAULT" in _codes(finish)
    assert finish.classification.verdict == "HARDWARE suspected"
    assert finish.health.confidence < during.health.confidence

    assert after.measurement_valid
    assert abs(after.corrected_change_db) < 0.5
    assert after.rci.rci_db == pytest.approx(0.0, abs=0.5)


def test_surface_scenario_is_environment_not_hardware():
    frames = SimulatedSource("surface_change", seed=7).run(391)
    last = frames[-1]

    assert last.measurement_valid
    assert last.corrected_change_db > 2.0
    assert last.rci.rci_db > 2.0
    assert last.rci.is_anomaly
    assert last.classification.verdict.startswith("ENVIRONMENT")
    assert "GAIN_FAULT" not in _codes(last)
    assert last.health.confidence > 80.0


def test_lna_disabled_fault_lowers_snr_and_raises_flags():
    frames = SimulatedSource(
        "normal", faults=(Fault("lna_direct_disabled", 1.0, 5),), seed=7
    ).run(8)
    frame = frames[5]

    assert frame.measurement_valid
    assert "LNA_DISABLED" in _codes(frame)
    assert "LOW_SNR" in _codes(frame)
    assert frame.signal.direct_snr_db < 6.0
    assert frame.hardware.current_ma < 90.0
    assert frame.classification.verdict == "HARDWARE suspected"


def test_same_seed_reproduces_packets_and_metrics():
    first = SimulatedSource("normal", seed=11).run(10)
    second = SimulatedSource("normal", seed=11).run(10)

    for left, right in zip(first, second, strict=True):
        assert left.host_packet == right.host_packet
        assert left.mcu_packet == right.mcu_packet
        assert left.r_raw_db == right.r_raw_db
        assert left.health.confidence == right.health.confidence
        assert left.classification == right.classification


def test_reset_restarts_the_same_scenario():
    source = SimulatedSource("normal", seed=5)
    first = source.step()
    source.reset()
    second = source.step()

    assert first.host_packet == second.host_packet
    assert first.mcu_packet == second.mcu_packet
    assert source.frame_count == 1


def test_serial_source_reads_concatenated_frames():
    frames = SimulatedSource("normal", seed=3).run(2)
    reader = SerialSource(
        BytesIO(frames[0].mcu_packet + frames[1].host_packet)
    )

    assert reader.read_frame().frame_type == TYPE_MCU
    assert reader.read_frame().frame_type == TYPE_HOST
    with pytest.raises(ProtocolError):
        reader.read_frame()
