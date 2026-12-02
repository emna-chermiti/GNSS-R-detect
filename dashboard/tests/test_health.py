"""Health flag, confidence and classifier tests."""

import pytest

from dashboard.backend.config import HEALTH
from dashboard.backend.health import HealthInputs, classify, evaluate_health


def healthy_inputs(**overrides) -> HealthInputs:
    """Return a healthy baseline with optional field overrides."""
    values = {
        "calibration_error_db": 0.1,
        "rf_temperature_c": 25.0,
        "supply_v": 5.0,
        "current_ma": 100.0,
        "detector_v": 0.89,
        "direct_snr_db": 18.0,
        "reflected_snr_db": 12.0,
    }
    values.update(overrides)
    return HealthInputs(**values)


def test_healthy_snapshot_has_no_flags_and_high_confidence():
    report = evaluate_health(healthy_inputs())

    assert report.flags == ()
    assert report.confidence > 85.0


@pytest.mark.parametrize(
    ("overrides", "code"),
    [
        ({"calibration_error_db": 1.5}, "GAIN_DRIFT_WARN"),
        ({"calibration_error_db": -2.5}, "GAIN_FAULT"),
        ({"rf_temperature_c": 61.0}, "TEMP_HIGH"),
        ({"supply_v": 4.4}, "SUPPLY_LOW"),
        ({"supply_v": 5.6}, "SUPPLY_HIGH"),
        ({"current_ma": 151.0}, "CURRENT_HIGH"),
        ({"detector_v": 0.54}, "DETECTOR_RANGE"),
        ({"detector_v": 1.96}, "DETECTOR_RANGE"),
        ({"lna_direct_enabled": False}, "LNA_DISABLED"),
        ({"lna_reflected_enabled": False}, "LNA_DISABLED"),
        ({"cal_tone_on_in_measurement": True}, "CAL_TONE_LEAK"),
        ({"direct_snr_db": 5.9}, "LOW_SNR"),
        ({"reflected_snr_db": 5.9}, "LOW_SNR"),
    ],
)
def test_each_flag_triggers_and_clears(overrides, code):
    active = evaluate_health(healthy_inputs(**overrides))
    assert code in {flag.code for flag in active.flags}

    cleared = evaluate_health(healthy_inputs())
    assert code not in {flag.code for flag in cleared.flags}


def test_gain_fault_supersedes_warning():
    report = evaluate_health(healthy_inputs(calibration_error_db=2.5))
    codes = {flag.code for flag in report.flags}

    assert "GAIN_FAULT" in codes
    assert "GAIN_DRIFT_WARN" not in codes


def test_flags_carry_severity_and_one_line_explanation():
    report = evaluate_health(healthy_inputs(calibration_error_db=2.5))
    flag = next(flag for flag in report.flags if flag.code == "GAIN_FAULT")

    assert flag.severity == "fault"
    assert flag.message
    assert "\n" not in flag.message


def test_confidence_drops_with_flags_and_stays_in_range():
    healthy = evaluate_health(healthy_inputs())
    faulty = evaluate_health(
        healthy_inputs(
            calibration_error_db=2.5,
            rf_temperature_c=65.0,
            supply_v=4.3,
        )
    )

    assert 0.0 <= faulty.confidence < healthy.confidence <= 100.0


def test_confidence_subtracts_active_flag_penalty():
    healthy = evaluate_health(healthy_inputs())
    leak = evaluate_health(healthy_inputs(cal_tone_on_in_measurement=True))
    penalty = HEALTH["flag_penalties"]["CAL_TONE_LEAK"]

    assert leak.flag_penalty == penalty
    assert leak.confidence == pytest.approx(healthy.confidence - penalty, abs=0.1)


def test_confidence_terms_are_explainable():
    report = evaluate_health(healthy_inputs())

    assert len(report.confidence_terms) == 4
    assert report.formula.startswith("confidence = 100 x")
    assert sum(term.points for term in report.confidence_terms) == pytest.approx(
        report.confidence + report.flag_penalty, abs=0.2
    )


def test_confidence_is_clipped_to_zero():
    report = evaluate_health(
        healthy_inputs(
            calibration_error_db=10.0,
            rf_temperature_c=100.0,
            supply_v=3.0,
            current_ma=300.0,
            detector_v=0.1,
            direct_snr_db=0.0,
            reflected_snr_db=0.0,
            lna_direct_enabled=False,
            lna_reflected_enabled=False,
            cal_tone_on_in_measurement=True,
        )
    )

    assert report.confidence == 0.0


def test_classifier_suspects_hardware_for_gain_fault():
    flags = evaluate_health(healthy_inputs(calibration_error_db=2.5)).flags
    result = classify(2.3, -2.5, -0.2, flags)

    assert result.verdict == "HARDWARE suspected"
    assert "GAIN_FAULT" in result.explanation


def test_classifier_favours_environment_when_electronics_are_healthy():
    result = classify(0.1, 3.0, 3.0, ())

    assert result.verdict == "ENVIRONMENT / SURFACE change likely"


def test_classifier_reports_no_significant_change():
    result = classify(0.1, 0.2, 0.2, ())

    assert result.verdict == "NO SIGNIFICANT CHANGE"


def test_low_snr_alone_does_not_imply_hardware():
    flags = evaluate_health(healthy_inputs(direct_snr_db=5.0)).flags
    result = classify(0.1, 3.0, 3.0, flags)

    assert result.verdict == "ENVIRONMENT / SURFACE change likely"


def test_hardware_flag_alone_is_enough_for_hardware_suspicion():
    flags = evaluate_health(healthy_inputs(lna_direct_enabled=False)).flags
    result = classify(0.0, 0.0, 0.0, flags)

    assert result.verdict == "HARDWARE suspected"
