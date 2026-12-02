"""Frame composition for the simulated instrument and a minimal serial reader."""

from __future__ import annotations

from dataclasses import dataclass
from typing import BinaryIO

import numpy as np

from .config import DEMO, MODE_IDS, SIGNAL
from .hardware_model import (
    HardwareModel,
    HardwareSample,
    nominal_channel_gain_db,
)
from .health import (
    Classification,
    HealthInputs,
    HealthReport,
    classify,
    evaluate_health,
)
from .protocol import (
    CHANNEL_FLAG_CAL_TONE_LEAK,
    CHANNEL_FLAG_LNA_DIRECT_DISABLED,
    CHANNEL_FLAG_LNA_REFLECTED_DISABLED,
    CRC_SIZE,
    HEADER,
    SYNC,
    CrcError,
    DecodedFrame,
    HostPayload,
    McuPayload,
    ProtocolError,
    decode_frame,
    encode_host_frame,
    encode_mcu_frame,
)
from .scenarios import (
    FAULT_TYPES,
    SCENARIOS,
    Fault,
    Scenario,
    apply_faults,
    reflectivity_loss_db,
)
from .signal_model import (
    RciResult,
    SignalResult,
    compute_rci,
    simulate_signal,
)


@dataclass(frozen=True)
class Event:
    """One timestamped event for the dashboard log."""

    frame_index: int
    timestamp_s: float
    level: str
    message: str


@dataclass(frozen=True)
class Frame:
    """Everything the dashboard needs for one simulated second."""

    frame_index: int
    timestamp_s: float
    scenario_key: str
    scenario_label: str
    scenario_description: str
    mode: str
    measurement_valid: bool
    signal: SignalResult
    hardware: HardwareSample
    health: HealthReport
    classification: Classification
    rci: RciResult
    r_raw_db: float
    r_corrected_db: float
    baseline_raw_db: float
    baseline_corrected_db: float
    baseline_cal_error_db: float
    raw_change_db: float
    corrected_change_db: float
    cal_error_change_db: float
    host_payload: HostPayload
    mcu_payload: McuPayload
    host_packet: bytes
    mcu_packet: bytes
    host_packet_ok: bool
    mcu_packet_ok: bool
    crc_errors: int
    events: tuple[Event, ...]


def _channel_flags(sample: HardwareSample) -> int:
    """Pack channel health bits for the MCU telemetry payload."""
    flags = 0
    if not sample.lna_direct_enabled:
        flags |= CHANNEL_FLAG_LNA_DIRECT_DISABLED
    if not sample.lna_reflected_enabled:
        flags |= CHANNEL_FLAG_LNA_REFLECTED_DISABLED
    if sample.cal_tone_leak:
        flags |= CHANNEL_FLAG_CAL_TONE_LEAK
    return flags


def _switch_state(sample: HardwareSample) -> int:
    """Pack S1-S4 into one byte, with S1 in bit zero."""
    return sum(int(bit) << index for index, bit in enumerate(sample.switches))


def _wire_float(value: float) -> float:
    """Round a value to the 32-bit float used on the wire."""
    return float(np.float32(value))


def _build_payloads(
    signal: SignalResult, sample: HardwareSample
) -> tuple[HostPayload, McuPayload]:
    """Build the host and MCU payloads for one frame."""
    host = HostPayload(
        direct_power_dbm=_wire_float(signal.direct_power_dbm),
        reflected_power_dbm=_wire_float(signal.reflected_power_dbm),
        noise_floor_dbm=_wire_float(signal.noise_floor_dbm),
        correlation_peak=_wire_float(signal.correlation_peak_direct),
        correlation_noise=_wire_float(signal.correlation_noise_direct),
    )
    mcu = McuPayload(
        rf_temperature_c=_wire_float(sample.temperature_c),
        calibration_error_db=_wire_float(sample.calibration_error_db),
        channel_flags=_channel_flags(sample),
        mode=MODE_IDS[sample.mode],
        switch_state=_switch_state(sample),
        adc_counts=sample.adc_counts,
        supply_mv=int(round(sample.supply_v * 1000.0)),
        current_ma=int(round(sample.current_ma)),
    )
    return host, mcu


def _corrupt_host_packet(packet: bytes) -> bytes:
    """Flip one CRC byte to simulate a corrupted host packet."""
    damaged = bytearray(packet)
    damaged[-1] ^= 0xFF
    return bytes(damaged)


def _baseline(values: list[float]) -> float:
    """Return the median of the configured baseline window."""
    if not values:
        return 0.0
    count = max(1, int(SIGNAL["baseline_frames"]))
    return float(np.median(values[:count]))


class SimulatedSource:
    """Deterministic frame source that composes signal, hardware and health."""

    def __init__(
        self,
        scenario: str | Scenario = "normal",
        faults: tuple[Fault, ...] | None = None,
        seed: int = 7,
    ) -> None:
        """Select a scenario, optional faults and a deterministic seed."""
        if isinstance(scenario, str):
            if scenario not in SCENARIOS:
                raise ValueError(f"unknown scenario: {scenario}")
            self.scenario = SCENARIOS[scenario]
        else:
            self.scenario = scenario
        self.faults = tuple(self.scenario.faults if faults is None else faults)
        self.seed = seed
        self.hardware = HardwareModel(np.random.default_rng(seed))
        self._signal_rng = np.random.default_rng(seed + 1)
        self._frame_index = 0
        self._last_signal: SignalResult | None = None
        self._last_raw_db: float | None = None
        self._last_corrected_db: float | None = None
        self._raw_history: list[float] = []
        self._corrected_history: list[float] = []
        self._cal_history: list[float] = []
        self._times: list[float] = []
        self._previous_flags: set[str] = set()
        self._previous_verdict: str | None = None
        self.crc_errors = 0

    @property
    def frame_count(self) -> int:
        """Number of frames already produced."""
        return self._frame_index

    @property
    def at_end(self) -> bool:
        """True after the configured scenario length has been produced."""
        return self._frame_index >= DEMO["scenario_frames"]

    def _simulate(self, sample: HardwareSample) -> SignalResult:
        """Simulate the current signal using effective channel gains."""
        nominal_gain = nominal_channel_gain_db()
        return simulate_signal(
            self._signal_rng,
            reflectivity_loss_db=reflectivity_loss_db(
                self.scenario, sample.frame_index
            ),
            excess_delay_chips=SIGNAL["excess_delay_chips"],
            direct_gain_db=sample.direct_gain_db - nominal_gain,
            reflected_gain_db=sample.reflected_gain_db - nominal_gain,
        )

    def _event(self, sample: HardwareSample, level: str, message: str) -> Event:
        """Build an event tied to the current frame."""
        return Event(sample.frame_index, sample.timestamp_s, level, message)

    def step(self) -> Frame:
        """Advance one simulated second and return one complete frame."""
        index = self._frame_index
        effects = apply_faults(self.faults, index)
        sample = self.hardware.step(index, effects)
        events: list[Event] = []

        for fault in self.faults:
            if fault.start_frame == index and fault.kind != "corrupt_packet":
                fault_type = FAULT_TYPES.get(fault.kind)
                label = fault_type.label if fault_type else fault.kind
                events.append(self._event(sample, "warn", f"Injected fault: {label}."))

        if sample.calibration_started:
            events.append(self._event(sample, "info", "RF calibration started."))
        if sample.calibration_finished:
            events.append(
                self._event(
                    sample,
                    "info",
                    "RF calibration finished; stored gain difference "
                    f"{sample.stored_gain_difference_db:+.2f} dB.",
                )
            )

        if sample.mode == "measurement" and not effects.corrupt_packet:
            self._last_signal = self._simulate(sample)
        elif self._last_signal is None:
            self._last_signal = self._simulate(sample)
        signal = self._last_signal

        valid = sample.mode == "measurement" and not effects.corrupt_packet
        if valid:
            raw_db = signal.r_raw_db
            corrected_db = raw_db - sample.stored_gain_difference_db
            self._last_raw_db = raw_db
            self._last_corrected_db = corrected_db
            self._raw_history.append(raw_db)
            self._corrected_history.append(corrected_db)
            self._cal_history.append(sample.calibration_error_db)
            self._times.append(sample.timestamp_s)
        else:
            if self._last_raw_db is None:
                self._last_raw_db = signal.r_raw_db
                self._last_corrected_db = (
                    self._last_raw_db - sample.stored_gain_difference_db
                )
            raw_db = self._last_raw_db
            corrected_db = self._last_corrected_db

        rci = compute_rci(self._corrected_history, self._times)
        baseline_raw_db = _baseline(self._raw_history)
        baseline_corrected_db = _baseline(self._corrected_history)
        baseline_cal_error_db = _baseline(self._cal_history)
        raw_change_db = raw_db - baseline_raw_db
        corrected_change_db = corrected_db - baseline_corrected_db
        cal_error_change_db = sample.calibration_error_db - baseline_cal_error_db

        health = evaluate_health(
            HealthInputs(
                calibration_error_db=sample.calibration_error_db,
                rf_temperature_c=sample.temperature_c,
                supply_v=sample.supply_v,
                current_ma=sample.current_ma,
                detector_v=sample.detector_v,
                direct_snr_db=signal.direct_snr_db,
                reflected_snr_db=signal.reflected_snr_db,
                lna_direct_enabled=sample.lna_direct_enabled,
                lna_reflected_enabled=sample.lna_reflected_enabled,
                cal_tone_on_in_measurement=sample.cal_tone_leak,
            )
        )
        classification = classify(
            cal_error_change_db,
            raw_change_db,
            corrected_change_db,
            health.flags,
        )

        host_payload, mcu_payload = _build_payloads(signal, sample)
        host_packet = encode_host_frame(host_payload)
        mcu_packet = encode_mcu_frame(mcu_payload)
        host_packet_ok = True
        if effects.corrupt_packet:
            host_packet = _corrupt_host_packet(host_packet)
            try:
                decode_frame(host_packet)
            except CrcError:
                host_packet_ok = False
                self.crc_errors += 1
                events.append(
                    self._event(
                        sample,
                        "fault",
                        "Host packet CRC check failed; measurement rejected.",
                    )
                )
            else:
                raise RuntimeError("injected host packet corruption was not detected")
        else:
            decoded_host = decode_frame(host_packet)
            if not isinstance(decoded_host.payload, HostPayload):
                raise RuntimeError("host packet decoded as the wrong payload type")
        decoded_mcu = decode_frame(mcu_packet)
        if not isinstance(decoded_mcu.payload, McuPayload):
            raise RuntimeError("MCU packet decoded as the wrong payload type")

        current_codes = {flag.code for flag in health.flags}
        for flag in health.flags:
            if flag.code not in self._previous_flags:
                events.append(self._event(sample, flag.severity, flag.message))
        for code in sorted(self._previous_flags - current_codes):
            events.append(self._event(sample, "info", f"{code} cleared."))
        if (
            self._previous_verdict is not None
            and classification.verdict != self._previous_verdict
        ):
            events.append(
                self._event(
                    sample,
                    "info",
                    f"Classification changed to: {classification.verdict}.",
                )
            )
        self._previous_flags = current_codes
        self._previous_verdict = classification.verdict

        frame = Frame(
            frame_index=index,
            timestamp_s=sample.timestamp_s,
            scenario_key=self.scenario.key,
            scenario_label=self.scenario.label,
            scenario_description=self.scenario.description,
            mode=sample.mode,
            measurement_valid=valid,
            signal=signal,
            hardware=sample,
            health=health,
            classification=classification,
            rci=rci,
            r_raw_db=raw_db,
            r_corrected_db=corrected_db,
            baseline_raw_db=baseline_raw_db,
            baseline_corrected_db=baseline_corrected_db,
            baseline_cal_error_db=baseline_cal_error_db,
            raw_change_db=raw_change_db,
            corrected_change_db=corrected_change_db,
            cal_error_change_db=cal_error_change_db,
            host_payload=host_payload,
            mcu_payload=mcu_payload,
            host_packet=host_packet,
            mcu_packet=mcu_packet,
            host_packet_ok=host_packet_ok,
            mcu_packet_ok=True,
            crc_errors=self.crc_errors,
            events=tuple(events),
        )
        self._frame_index += 1
        return frame

    def run(self, frames: int) -> list[Frame]:
        """Produce a fixed number of frames in order."""
        return [self.step() for _ in range(frames)]

    def reset(self) -> None:
        """Restart from frame zero with the same scenario, faults and seed."""
        self.__init__(self.scenario, self.faults, self.seed)


class SerialSource:
    """Read protocol frames from a binary stream such as a serial port."""

    def __init__(self, reader: BinaryIO) -> None:
        """Wrap a binary reader; the demo does not open a physical port."""
        self._reader = reader

    def _read_exact(self, size: int) -> bytes:
        """Read exactly size bytes or raise ProtocolError at end of stream."""
        chunks: list[bytes] = []
        remaining = size
        while remaining > 0:
            chunk = self._reader.read(remaining)
            if not chunk:
                raise ProtocolError("stream ended before frame was complete")
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    def read_frame(self) -> DecodedFrame:
        """Read, validate and decode one frame from the stream."""
        header = self._read_exact(HEADER.size)
        sync, _version, _frame_type, length = HEADER.unpack(header)
        if sync != SYNC:
            raise ProtocolError("bad sync bytes")
        return decode_frame(header + self._read_exact(length + CRC_SIZE))
