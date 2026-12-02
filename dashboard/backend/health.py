"""Health flags, confidence score and a simple evidence classifier."""

from __future__ import annotations

from dataclasses import dataclass

from .config import HEALTH


@dataclass(frozen=True)
class HealthInputs:
    """One monitoring snapshot used for health evaluation."""

    calibration_error_db: float
    rf_temperature_c: float
    supply_v: float
    current_ma: float
    detector_v: float
    direct_snr_db: float
    reflected_snr_db: float
    lna_direct_enabled: bool = True
    lna_reflected_enabled: bool = True
    cal_tone_on_in_measurement: bool = False


@dataclass(frozen=True)
class HealthFlag:
    """An active flag with severity and a one-line explanation."""

    code: str
    severity: str
    message: str


@dataclass(frozen=True)
class ConfidenceTerm:
    """One weighted term in the confidence formula."""

    label: str
    value: str
    score: float
    weight: float
    points: float


@dataclass(frozen=True)
class HealthReport:
    """Result of one health evaluation."""

    flags: tuple[HealthFlag, ...]
    confidence: float
    confidence_terms: tuple[ConfidenceTerm, ...]
    flag_penalty: float
    formula: str


@dataclass(frozen=True)
class Classification:
    """Plain-language classifier verdict and its evidence."""

    verdict: str
    explanation: str


def _clamp(value: float, low: float, high: float) -> float:
    """Limit a value to the inclusive range [low, high]."""
    return max(low, min(high, value))


def _flag(code: str, message: str) -> HealthFlag:
    """Build a flag using the severity configured for its code."""
    return HealthFlag(code=code, severity=HEALTH["flag_severity"][code], message=message)


def evaluate_health(inputs: HealthInputs) -> HealthReport:
    """Evaluate active flags, confidence and the confidence terms."""
    flags: list[HealthFlag] = []
    abs_cal = abs(inputs.calibration_error_db)

    if abs_cal > HEALTH["gain_fault_db"]:
        flags.append(
            _flag(
                "GAIN_FAULT",
                f"Calibration error {inputs.calibration_error_db:+.1f} dB "
                f"> {HEALTH['gain_fault_db']:.1f} dB fault limit.",
            )
        )
    elif abs_cal > HEALTH["gain_drift_warn_db"]:
        flags.append(
            _flag(
                "GAIN_DRIFT_WARN",
                f"Calibration error {inputs.calibration_error_db:+.1f} dB "
                f"> {HEALTH['gain_drift_warn_db']:.1f} dB warning limit.",
            )
        )

    if inputs.rf_temperature_c > HEALTH["temp_high_c"]:
        flags.append(
            _flag(
                "TEMP_HIGH",
                f"RF temperature {inputs.rf_temperature_c:.1f} °C "
                f"> {HEALTH['temp_high_c']:.0f} °C limit.",
            )
        )

    if inputs.supply_v < HEALTH["supply_low_v"]:
        flags.append(
            _flag(
                "SUPPLY_LOW",
                f"Supply {inputs.supply_v:.2f} V "
                f"< {HEALTH['supply_low_v']:.1f} V limit.",
            )
        )
    elif inputs.supply_v > HEALTH["supply_high_v"]:
        flags.append(
            _flag(
                "SUPPLY_HIGH",
                f"Supply {inputs.supply_v:.2f} V "
                f"> {HEALTH['supply_high_v']:.1f} V limit.",
            )
        )

    if inputs.current_ma > HEALTH["current_high_ma"]:
        flags.append(
            _flag(
                "CURRENT_HIGH",
                f"Current {inputs.current_ma:.1f} mA "
                f"> {HEALTH['current_high_ma']:.0f} mA limit.",
            )
        )

    if not (
        HEALTH["detector_min_v"]
        <= inputs.detector_v
        <= HEALTH["detector_max_v"]
    ):
        flags.append(
            _flag(
                "DETECTOR_RANGE",
                f"Detector {inputs.detector_v:.2f} V outside "
                f"{HEALTH['detector_min_v']:.2f}-{HEALTH['detector_max_v']:.2f} V.",
            )
        )

    disabled = []
    if not inputs.lna_direct_enabled:
        disabled.append("direct")
    if not inputs.lna_reflected_enabled:
        disabled.append("reflected")
    if disabled:
        flags.append(
            _flag("LNA_DISABLED", f"LNA disabled on: {', '.join(disabled)}.")
        )

    if inputs.cal_tone_on_in_measurement:
        flags.append(
            _flag("CAL_TONE_LEAK", "Calibration tone is on in measurement mode.")
        )

    low_snr = []
    if inputs.direct_snr_db < HEALTH["low_snr_db"]:
        low_snr.append(f"direct {inputs.direct_snr_db:.1f} dB")
    if inputs.reflected_snr_db < HEALTH["low_snr_db"]:
        low_snr.append(f"reflected {inputs.reflected_snr_db:.1f} dB")
    if low_snr:
        flags.append(
            _flag(
                "LOW_SNR",
                f"Peak SNR below {HEALTH['low_snr_db']:.0f} dB: "
                f"{', '.join(low_snr)}.",
            )
        )

    weights = HEALTH["confidence_weights"]
    worst_snr = min(inputs.direct_snr_db, inputs.reflected_snr_db)
    worst_channel = (
        "direct" if inputs.direct_snr_db <= inputs.reflected_snr_db else "reflected"
    )
    snr_score = _clamp(
        (worst_snr - HEALTH["low_snr_db"])
        / (HEALTH["snr_full_db"] - HEALTH["low_snr_db"]),
        0.0,
        1.0,
    )
    cal_score = _clamp(1.0 - abs_cal / HEALTH["gain_fault_db"], 0.0, 1.0)
    temp_score = _clamp(
        1.0
        - max(0.0, inputs.rf_temperature_c - HEALTH["nominal_temperature_c"])
        / (HEALTH["temp_high_c"] - HEALTH["nominal_temperature_c"]),
        0.0,
        1.0,
    )
    supply_score = _clamp(
        1.0
        - abs(inputs.supply_v - HEALTH["nominal_supply_v"])
        / HEALTH["supply_confidence_span_v"],
        0.0,
        1.0,
    )

    term_data = (
        ("Correlation SNR", f"{worst_snr:.1f} dB ({worst_channel})", snr_score, weights["snr"]),
        ("Calibration error", f"{abs_cal:.2f} dB absolute", cal_score, weights["calibration"]),
        ("Temperature", f"{inputs.rf_temperature_c:.1f} °C", temp_score, weights["temperature"]),
        ("Supply", f"{inputs.supply_v:.2f} V", supply_score, weights["supply"]),
    )
    terms = tuple(
        ConfidenceTerm(
            label=label,
            value=value,
            score=round(score, 3),
            weight=weight,
            points=round(100.0 * weight * score, 1),
        )
        for label, value, score, weight in term_data
    )
    base_points = sum(term.points for term in terms)
    penalty = sum(HEALTH["flag_penalties"][flag.code] for flag in flags)
    confidence = round(_clamp(base_points - penalty, 0.0, 100.0), 1)

    weighted_terms = " + ".join(
        f"{weights[key]:.2f} x {name}"
        for key, name in (
            ("snr", "SNR"),
            ("calibration", "calibration"),
            ("temperature", "temperature"),
            ("supply", "supply"),
        )
    )
    formula = (
        f"confidence = 100 x ({weighted_terms}) "
        "- active flag penalties, clipped to 0-100"
    )

    return HealthReport(
        flags=tuple(flags),
        confidence=confidence,
        confidence_terms=terms,
        flag_penalty=penalty,
        formula=formula,
    )


def classify(
    cal_error_change_db: float,
    raw_change_db: float,
    corrected_change_db: float,
    flags: tuple[HealthFlag, ...],
) -> Classification:
    """Classify the likely cause from calibration and reflectivity evidence."""
    cal_threshold = HEALTH["classifier_cal_change_db"]
    reflectivity_threshold = HEALTH["classifier_reflectivity_change_db"]

    # LOW_SNR is a correlation-quality flag and can have an environmental cause.
    hardware_flags = tuple(flag for flag in flags if flag.code != "LOW_SNR")
    cal_moved = abs(cal_error_change_db) >= cal_threshold
    raw_moved = abs(raw_change_db) >= reflectivity_threshold
    corrected_moved = abs(corrected_change_db) >= reflectivity_threshold

    if cal_moved or hardware_flags:
        evidence = []
        if cal_moved:
            evidence.append(f"calibration error changed {cal_error_change_db:+.1f} dB")
        if hardware_flags:
            codes = ", ".join(flag.code for flag in hardware_flags)
            evidence.append(f"active hardware flag(s): {codes}")
        if raw_moved or corrected_moved:
            evidence.append(
                f"reflectivity changed {corrected_change_db:+.1f} dB corrected "
                f"({raw_change_db:+.1f} dB raw)"
            )
        return Classification(
            verdict="HARDWARE suspected",
            explanation="The RF chain is the likely cause: " + "; ".join(evidence) + ".",
        )

    if corrected_moved:
        return Classification(
            verdict="ENVIRONMENT / SURFACE change likely",
            explanation=(
                f"Calibration error changed only {cal_error_change_db:+.1f} dB "
                f"(below the {cal_threshold:.1f} dB hardware threshold) while "
                f"corrected reflectivity changed {corrected_change_db:+.1f} dB; "
                "the electronics look healthy."
            ),
        )

    return Classification(
        verdict="NO SIGNIFICANT CHANGE",
        explanation=(
            f"Calibration error changed {cal_error_change_db:+.1f} dB and corrected "
            f"reflectivity changed {corrected_change_db:+.1f} dB, both below the "
            "configured evidence thresholds."
        ),
    )
