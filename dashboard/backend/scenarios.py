"""Fault injection and one-click demo scenarios."""

from __future__ import annotations

from dataclasses import dataclass

from .config import DEMO, FAULTS, SCENARIO_DEFAULTS, SIGNAL


@dataclass(frozen=True)
class Fault:
    """One scheduled fault: type, magnitude and first affected frame."""

    kind: str
    magnitude: float
    start_frame: int


@dataclass(frozen=True)
class FaultEffects:
    """Combined effects of all faults active on one frame."""

    direct_gain_db: float = 0.0
    reflected_gain_db: float = 0.0
    temperature_rise_c: float = 0.0
    supply_sag_v: float = 0.0
    detector_stuck_v: float | None = None
    lna_direct_enabled: bool = True
    lna_reflected_enabled: bool = True
    cal_tone_leak: bool = False
    corrupt_packet: bool = False


@dataclass(frozen=True)
class FaultType:
    """UI metadata for one injectable fault type."""

    label: str
    unit: str
    default: float


FAULT_TYPES = {
    "direct_gain_step": FaultType("Direct gain step", "dB", FAULTS["direct_gain_step_db"]),
    "direct_gain_ramp": FaultType("Direct gain ramp", "dB", FAULTS["direct_gain_ramp_db"]),
    "reflected_gain_step": FaultType(
        "Reflected gain step", "dB", FAULTS["reflected_gain_step_db"]
    ),
    "reflected_gain_ramp": FaultType(
        "Reflected gain ramp", "dB", FAULTS["reflected_gain_ramp_db"]
    ),
    "temperature_rise": FaultType("Temperature rise", "°C", FAULTS["temperature_rise_c"]),
    "supply_sag": FaultType("Supply sag", "V", FAULTS["supply_sag_v"]),
    "detector_stuck": FaultType("Detector stuck", "V", FAULTS["detector_stuck_v"]),
    "lna_direct_disabled": FaultType("Direct LNA disabled", "0/1", 1.0),
    "lna_reflected_disabled": FaultType("Reflected LNA disabled", "0/1", 1.0),
    "cal_tone_leak": FaultType("Cal tone left on", "0/1", 1.0),
    "corrupt_packet": FaultType("Corrupted packet", "0/1", 1.0),
}


@dataclass(frozen=True)
class Scenario:
    """One deterministic 600-frame demonstration preset."""

    key: str
    label: str
    description: str
    faults: tuple[Fault, ...]
    reflectivity_ramp_db: float
    ramp_start_frame: int
    ramp_frames: int
    seasonal_trend_db: float


def _scenario(key: str, label: str, description: str, faults: tuple[Fault, ...]) -> Scenario:
    """Build a scenario from its config defaults."""
    values = SCENARIO_DEFAULTS[key]
    return Scenario(
        key=key,
        label=label,
        description=description,
        faults=faults,
        reflectivity_ramp_db=values["reflectivity_ramp_db"],
        ramp_start_frame=values["ramp_start_frame"],
        ramp_frames=values["ramp_frames"],
        seasonal_trend_db=values["seasonal_trend_db"],
    )


_hardware = SCENARIO_DEFAULTS["hardware_degradation"]
SCENARIOS = {
    "normal": _scenario(
        "normal",
        "Normal operation",
        "Stable electronics and surface; confidence stays high.",
        (),
    ),
    "hardware_degradation": _scenario(
        "hardware_degradation",
        "Hardware degradation",
        "A 2.5 dB direct-channel gain step should be caught by calibration.",
        (
            Fault(
                _hardware["fault_kind"],
                _hardware["fault_magnitude_db"],
                _hardware["fault_start_frame"],
            ),
        ),
    ),
    "surface_change": _scenario(
        "surface_change",
        "Surface change",
        "Reflectivity ramps about 3 dB while the electronics stay healthy.",
        (),
    ),
}


def apply_faults(faults: tuple[Fault, ...], frame_index: int) -> FaultEffects:
    """Combine all faults active on a frame into hardware effects."""
    direct_gain_db = 0.0
    reflected_gain_db = 0.0
    temperature_rise_c = 0.0
    supply_sag_v = 0.0
    detector_stuck_v: float | None = None
    lna_direct_enabled = True
    lna_reflected_enabled = True
    cal_tone_leak = False
    corrupt_packet = False

    ramp_frames = max(1, int(FAULTS["ramp_frames"]))
    for fault in faults:
        if frame_index < fault.start_frame:
            continue
        ramp = min(1.0, (frame_index - fault.start_frame + 1) / ramp_frames)

        if fault.kind == "direct_gain_step":
            direct_gain_db += fault.magnitude
        elif fault.kind == "direct_gain_ramp":
            direct_gain_db += fault.magnitude * ramp
        elif fault.kind == "reflected_gain_step":
            reflected_gain_db += fault.magnitude
        elif fault.kind == "reflected_gain_ramp":
            reflected_gain_db += fault.magnitude * ramp
        elif fault.kind == "temperature_rise":
            temperature_rise_c += fault.magnitude * ramp
        elif fault.kind == "supply_sag":
            supply_sag_v += fault.magnitude
        elif fault.kind == "detector_stuck":
            detector_stuck_v = fault.magnitude
        elif fault.kind == "lna_direct_disabled":
            lna_direct_enabled = False
        elif fault.kind == "lna_reflected_disabled":
            lna_reflected_enabled = False
        elif fault.kind == "cal_tone_leak":
            cal_tone_leak = True
        elif fault.kind == "corrupt_packet":
            corrupt_packet = corrupt_packet or frame_index == fault.start_frame
        else:
            raise ValueError(f"unknown fault kind: {fault.kind}")

    return FaultEffects(
        direct_gain_db=direct_gain_db,
        reflected_gain_db=reflected_gain_db,
        temperature_rise_c=temperature_rise_c,
        supply_sag_v=supply_sag_v,
        detector_stuck_v=detector_stuck_v,
        lna_direct_enabled=lna_direct_enabled,
        lna_reflected_enabled=lna_reflected_enabled,
        cal_tone_leak=cal_tone_leak,
        corrupt_packet=corrupt_packet,
    )


def reflectivity_loss_db(scenario: Scenario, frame_index: int) -> float:
    """Return the simulated surface loss for one scenario frame."""
    loss = SIGNAL["reflectivity_loss_db"]
    if scenario.ramp_frames > 0 and frame_index >= scenario.ramp_start_frame:
        progress = min(
            1.0,
            (frame_index - scenario.ramp_start_frame + 1) / scenario.ramp_frames,
        )
        loss -= scenario.reflectivity_ramp_db * progress

    seasonal_progress = frame_index / max(1, DEMO["scenario_frames"])
    loss -= scenario.seasonal_trend_db * seasonal_progress
    return max(0.0, loss)
