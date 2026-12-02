"""Behavioural MCU, switch, detector, monitoring and calibration model."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .config import (
    CALIBRATION,
    DEMO,
    HARDWARE,
    NOMINAL_CURRENT_MA,
    NOMINAL_SUPPLY_V,
    NOMINAL_TEMPERATURE_C,
    RF,
)
from .scenarios import FaultEffects

CAL_INTERVAL_FRAMES = max(
    1, int(round(CALIBRATION["interval_s"] / DEMO["frame_interval_s"]))
)
CAL_DURATION_FRAMES = max(
    1, int(round(CALIBRATION["duration_s"] / DEMO["frame_interval_s"]))
)


@dataclass(frozen=True)
class HardwareSample:
    """One MCU-side monitoring and calibration sample."""

    frame_index: int
    timestamp_s: float
    mode: str
    switches: tuple[int, int, int, int]
    direct_gain_db: float
    reflected_gain_db: float
    direct_gain_offset_db: float
    reflected_gain_offset_db: float
    stored_gain_difference_db: float
    calibration_error_db: float
    calibration_age_s: float | None
    measurement_gap_frames: int
    calibration_started: bool
    calibration_finished: bool
    detector_power_dbm: float
    detector_v: float
    adc_counts: int
    temperature_c: float
    supply_v: float
    current_ma: float
    lna_direct_enabled: bool
    lna_reflected_enabled: bool
    cal_tone_leak: bool


def nominal_channel_gain_db() -> float:
    """Return the nominal channel gain before S4 loading or faults."""
    return (
        -RF["switch_loss_db"]
        + RF["lna_gain_db"]
        - RF["saw_loss_typical_db"]
        - RF["tap_loss_db"]
    )


def _channel_gain(
    channel: str, gain_offset_db: float, s4: int, lna_enabled: bool
) -> float:
    """Return effective channel gain including S4 loading and fault offset."""
    lna_delta_db = 0.0 if lna_enabled else -RF["lna_gain_db"]
    gain = nominal_channel_gain_db() + lna_delta_db + gain_offset_db
    selected = 0 if channel == "direct" else 1
    if s4 == selected:
        gain -= RF["s4_loading_db"]
    return gain


def _detector_voltage(power_dbm: float) -> float:
    """Map detector input power to clipped ADL5513 output voltage."""
    voltage = RF["detector_slope_v_per_db"] * (power_dbm - RF["detector_zero_dbm"])
    return float(np.clip(voltage, RF["detector_min_v"], RF["detector_max_v"]))


def _detector_power(voltage: float) -> float:
    """Invert the linear detector transfer curve."""
    return voltage / RF["detector_slope_v_per_db"] + RF["detector_zero_dbm"]


def friis_noise_figure_db(saw_loss_db: float) -> float:
    """Calculate channel noise figure from the four stage assumptions."""
    stages = (
        (-RF["switch_loss_db"], RF["switch_loss_db"]),
        (RF["lna_gain_db"], RF["lna_nf_db"]),
        (-saw_loss_db, saw_loss_db),
        (-RF["tap_loss_db"], RF["tap_loss_db"]),
    )
    total_factor = 0.0
    cumulative_gain = 1.0
    for index, (gain_db, nf_db) in enumerate(stages):
        factor = 10.0 ** (nf_db / 10.0)
        if index == 0:
            total_factor = factor
        else:
            total_factor += (factor - 1.0) / cumulative_gain
        cumulative_gain *= 10.0 ** (gain_db / 10.0)
    return float(10.0 * np.log10(total_factor))


def rf_budget_rows(
    saw_loss_db: float, gain_offset_db: float = 0.0
) -> list[dict[str, str | float]]:
    """Return stage gain/NF rows plus a calculated total."""
    rows: list[dict[str, str | float]] = [
        {
            "stage": "Switch",
            "gain_db": -RF["switch_loss_db"],
            "nf_db": RF["switch_loss_db"],
            "basis": "assumption",
        },
        {
            "stage": "LNA",
            "gain_db": RF["lna_gain_db"],
            "nf_db": RF["lna_nf_db"],
            "basis": "assumption",
        },
        {
            "stage": "SAW",
            "gain_db": -saw_loss_db,
            "nf_db": saw_loss_db,
            "basis": "datasheet",
        },
        {
            "stage": "Tap",
            "gain_db": -RF["tap_loss_db"],
            "nf_db": RF["tap_loss_db"],
            "basis": "assumption",
        },
    ]
    if gain_offset_db != 0.0:
        rows.append(
            {
                "stage": "Fault offset",
                "gain_db": gain_offset_db,
                "nf_db": 0.0,
                "basis": "injected",
            }
        )
    total_gain = sum(float(row["gain_db"]) for row in rows)
    rows.append(
        {
            "stage": "Total",
            "gain_db": total_gain,
            "nf_db": friis_noise_figure_db(saw_loss_db),
            "basis": "calculated",
        }
    )
    return rows


@dataclass
class HardwareModel:
    """Stateful behavioural model of the switches, detector and monitors."""

    rng: np.random.Generator
    stored_gain_difference_db: float = CALIBRATION["nominal_gain_difference_db"]
    calibration_error_db: float = 0.0
    last_calibration_time_s: float | None = None
    measurement_gap_frames: int = 0
    detector_power_dbm: float | None = None
    detector_v: float | None = None
    _calibration_samples: dict[str, list[float]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Seed the sample-and-hold detector with a nominal calibration value."""
        if self.detector_v is None:
            nominal_gain = _channel_gain("direct", 0.0, 0, True)
            self.detector_power_dbm = (
                RF["cal_tone_dbm"] + nominal_gain - RF["detector_coupling_loss_db"]
            )
            self.detector_v = _detector_voltage(self.detector_power_dbm)

    def _mode_and_switches(
        self, frame_index: int, cal_tone_leak: bool
    ) -> tuple[str, tuple[int, int, int, int], int]:
        """Return mode, S1-S4 state and position in the calibration window."""
        cal_position = frame_index % CAL_INTERVAL_FRAMES
        in_calibration = (
            frame_index >= CAL_INTERVAL_FRAMES
            and cal_position < CAL_DURATION_FRAMES
        )
        if in_calibration:
            s4 = 0 if cal_position < CAL_DURATION_FRAMES // 2 else 1
            return "rf_calibration", (0, 0, 1, s4), cal_position

        s3 = 1 if cal_tone_leak else 0
        return "measurement", (1, 1, s3, CALIBRATION["measurement_s4"]), cal_position

    def _finish_calibration(self, timestamp_s: float, temperature_c: float) -> None:
        """Update the stored gain difference at the end of a calibration run."""
        direct_samples = self._calibration_samples.get("direct", [])
        reflected_samples = self._calibration_samples.get("reflected", [])
        if direct_samples and reflected_samples:
            measured_gain_difference = float(
                np.mean(reflected_samples) - np.mean(direct_samples)
            )
            drift = float(
                np.clip(
                    CALIBRATION["temperature_drift_db_per_c"]
                    * (temperature_c - NOMINAL_TEMPERATURE_C),
                    -CALIBRATION["temperature_drift_max_db"],
                    CALIBRATION["temperature_drift_max_db"],
                )
            )
            repeatability = float(
                self.rng.normal(0.0, CALIBRATION["detector_noise_db"])
            )
            self.stored_gain_difference_db = (
                measured_gain_difference + drift + repeatability
            )
            self.calibration_error_db = (
                self.stored_gain_difference_db
                - CALIBRATION["nominal_gain_difference_db"]
            )
            self.last_calibration_time_s = timestamp_s
        self._calibration_samples.clear()

    def step(self, frame_index: int, effects: FaultEffects) -> HardwareSample:
        """Advance one simulated second and return MCU-side data."""
        timestamp_s = frame_index * DEMO["frame_interval_s"]
        mode, switches, cal_position = self._mode_and_switches(
            frame_index, effects.cal_tone_leak
        )

        direct_gain_db = _channel_gain(
            "direct", effects.direct_gain_db, switches[3], effects.lna_direct_enabled
        )
        reflected_gain_db = _channel_gain(
            "reflected",
            effects.reflected_gain_db,
            switches[3],
            effects.lna_reflected_enabled,
        )

        temperature_c = (
            NOMINAL_TEMPERATURE_C
            + HARDWARE["temperature_drift_c"]
            * np.sin(
                2.0
                * np.pi
                * timestamp_s
                / HARDWARE["temperature_drift_period_s"]
            )
            + self.rng.normal(0.0, HARDWARE["temperature_noise_c"])
            + effects.temperature_rise_c
        )
        supply_v = (
            NOMINAL_SUPPLY_V
            + HARDWARE["supply_variation_v"]
            * np.sin(
                2.0 * np.pi * timestamp_s / HARDWARE["supply_drift_period_s"]
            )
            + self.rng.normal(0.0, HARDWARE["supply_noise_v"])
            - effects.supply_sag_v
        )
        disabled_count = int(not effects.lna_direct_enabled) + int(
            not effects.lna_reflected_enabled
        )
        current_ma = (
            NOMINAL_CURRENT_MA
            + self.rng.normal(0.0, HARDWARE["current_noise_ma"])
            - HARDWARE["lna_current_ma"] * disabled_count
        )

        calibration_channel: str | None = None
        if mode == "rf_calibration":
            calibration_channel = "direct" if switches[3] == 0 else "reflected"
            selected_gain = (
                direct_gain_db
                if calibration_channel == "direct"
                else reflected_gain_db
            )
            detector_power = (
                RF["cal_tone_dbm"]
                + selected_gain
                - RF["detector_coupling_loss_db"]
                + self.rng.normal(0.0, CALIBRATION["detector_noise_db"])
            )
            detector_v = _detector_voltage(detector_power)
        elif switches[2] == 1:
            selected_channel = "direct" if switches[3] == 0 else "reflected"
            selected_gain = (
                direct_gain_db if selected_channel == "direct" else reflected_gain_db
            )
            detector_power = (
                RF["cal_tone_dbm"]
                + selected_gain
                - RF["detector_coupling_loss_db"]
                + self.rng.normal(0.0, CALIBRATION["detector_noise_db"])
            )
            detector_v = _detector_voltage(detector_power)
        else:
            detector_v = float(self.detector_v) + self.rng.normal(
                0.0, HARDWARE["detector_hold_noise_v"]
            )
            detector_v = float(
                np.clip(detector_v, RF["detector_min_v"], RF["detector_max_v"])
            )
            detector_power = _detector_power(detector_v)

        if effects.detector_stuck_v is not None:
            detector_v = float(effects.detector_stuck_v)
            detector_power = _detector_power(detector_v)

        self.detector_v = float(detector_v)
        self.detector_power_dbm = float(detector_power)
        if calibration_channel is not None:
            self._calibration_samples.setdefault(calibration_channel, []).append(
                float(detector_power)
            )

        calibration_finished = (
            mode == "rf_calibration"
            and cal_position == CAL_DURATION_FRAMES - 1
        )
        if calibration_finished:
            self._finish_calibration(timestamp_s, float(temperature_c))

        calibration_age_s = (
            None
            if self.last_calibration_time_s is None
            else timestamp_s - self.last_calibration_time_s
        )

        if mode == "measurement":
            self.measurement_gap_frames = 0
        else:
            self.measurement_gap_frames += 1

        max_counts = 2 ** RF["adc_bits"] - 1
        adc_raw = (
            detector_v / RF["adc_vref_v"] * max_counts
            + self.rng.normal(0.0, HARDWARE["adc_noise_lsb"])
        )
        adc_counts = int(np.clip(round(adc_raw), 0, max_counts))

        return HardwareSample(
            frame_index=frame_index,
            timestamp_s=float(timestamp_s),
            mode=mode,
            switches=switches,
            direct_gain_db=float(direct_gain_db),
            reflected_gain_db=float(reflected_gain_db),
            direct_gain_offset_db=float(effects.direct_gain_db),
            reflected_gain_offset_db=float(effects.reflected_gain_db),
            stored_gain_difference_db=float(self.stored_gain_difference_db),
            calibration_error_db=float(self.calibration_error_db),
            calibration_age_s=calibration_age_s,
            measurement_gap_frames=self.measurement_gap_frames,
            calibration_started=mode == "rf_calibration" and cal_position == 0,
            calibration_finished=calibration_finished,
            detector_power_dbm=float(detector_power),
            detector_v=float(detector_v),
            adc_counts=adc_counts,
            temperature_c=float(temperature_c),
            supply_v=float(supply_v),
            current_ma=float(current_ma),
            lna_direct_enabled=effects.lna_direct_enabled,
            lna_reflected_enabled=effects.lna_reflected_enabled,
            cal_tone_leak=bool(mode == "measurement" and switches[2] == 1),
        )
