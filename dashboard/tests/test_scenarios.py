"""Scenario, fault-injection and hardware-model tests."""

import numpy as np
import pytest

from dashboard.backend.config import FAULTS, RF, SIGNAL
from dashboard.backend.hardware_model import HardwareModel, rf_budget_rows
from dashboard.backend.scenarios import (
    FAULT_TYPES,
    SCENARIOS,
    Fault,
    FaultEffects,
    apply_faults,
    reflectivity_loss_db,
)


def test_normal_scenario_has_no_faults_and_stable_surface():
    scenario = SCENARIOS["normal"]

    assert apply_faults(scenario.faults, 300) == FaultEffects()
    assert reflectivity_loss_db(scenario, 300) == pytest.approx(
        SIGNAL["reflectivity_loss_db"]
    )


def test_hardware_scenario_injects_gain_step_after_baseline():
    scenario = SCENARIOS["hardware_degradation"]

    assert apply_faults(scenario.faults, 89).direct_gain_db == 0.0
    assert apply_faults(scenario.faults, 90).direct_gain_db == pytest.approx(
        FAULTS["direct_gain_step_db"]
    )


def test_surface_scenario_ramps_about_three_db():
    scenario = SCENARIOS["surface_change"]
    baseline_loss = reflectivity_loss_db(scenario, 0)
    ramped_loss = reflectivity_loss_db(scenario, 390)

    assert baseline_loss == pytest.approx(SIGNAL["reflectivity_loss_db"])
    assert 2.5 < ramped_loss < 3.1
    assert baseline_loss - ramped_loss == pytest.approx(3.0, abs=0.3)


def test_gain_ramp_reaches_full_magnitude():
    fault = Fault("direct_gain_ramp", FAULTS["direct_gain_ramp_db"], 10)
    first = apply_faults((fault,), 10).direct_gain_db
    full = apply_faults((fault,), 10 + FAULTS["ramp_frames"] - 1).direct_gain_db

    assert 0.0 < first < 0.1
    assert full == pytest.approx(FAULTS["direct_gain_ramp_db"])


def test_corrupt_packet_fault_is_one_shot():
    fault = Fault("corrupt_packet", 1.0, 10)

    assert apply_faults((fault,), 10).corrupt_packet
    assert not apply_faults((fault,), 11).corrupt_packet


def test_each_fault_type_changes_its_effect():
    for kind, field in (
        ("direct_gain_step", "direct_gain_db"),
        ("direct_gain_ramp", "direct_gain_db"),
        ("reflected_gain_step", "reflected_gain_db"),
        ("reflected_gain_ramp", "reflected_gain_db"),
        ("temperature_rise", "temperature_rise_c"),
        ("supply_sag", "supply_sag_v"),
    ):
        fault = Fault(kind, FAULT_TYPES[kind].default, 10)
        assert getattr(apply_faults((fault,), 10), field) != 0.0

    stuck = apply_faults((Fault("detector_stuck", 0.52, 10),), 10)
    assert stuck.detector_stuck_v == pytest.approx(0.52)

    direct_lna = apply_faults((Fault("lna_direct_disabled", 1.0, 10),), 10)
    assert not direct_lna.lna_direct_enabled
    reflected_lna = apply_faults((Fault("lna_reflected_disabled", 1.0, 10),), 10)
    assert not reflected_lna.lna_reflected_enabled
    assert apply_faults((Fault("cal_tone_leak", 1.0, 10),), 10).cal_tone_leak


def test_rf_budget_matches_nominal_and_worst_case():
    typical = rf_budget_rows(RF["saw_loss_typical_db"])
    worst = rf_budget_rows(RF["saw_loss_worst_db"])

    assert typical[-1]["stage"] == "Total"
    assert typical[-1]["gain_db"] == pytest.approx(18.2)
    assert typical[-1]["nf_db"] == pytest.approx(1.42, abs=0.05)
    assert worst[-1]["gain_db"] == pytest.approx(17.7)
    assert worst[-1]["nf_db"] > typical[-1]["nf_db"]


def test_detector_nominal_operating_point():
    model = HardwareModel(np.random.default_rng(1))
    sample = model.step(1, FaultEffects())

    assert sample.mode == "measurement"
    assert sample.switches == (1, 1, 0, 0)
    assert sample.detector_power_dbm == pytest.approx(-45.4, abs=0.1)
    assert sample.detector_v == pytest.approx(0.8946, abs=0.01)
    assert sample.adc_counts == pytest.approx(1110, abs=10)


def test_calibration_schedule_updates_switches_and_gap():
    model = HardwareModel(np.random.default_rng(2))
    samples = [model.step(frame, FaultEffects()) for frame in range(66)]

    assert samples[0].mode == "measurement"
    assert samples[60].mode == "rf_calibration"
    assert samples[60].switches == (0, 0, 1, 0)
    assert samples[60].calibration_started
    assert samples[60].measurement_gap_frames == 1
    assert samples[64].switches == (0, 0, 1, 1)
    assert samples[64].calibration_finished
    assert samples[64].measurement_gap_frames == 5
    assert samples[65].mode == "measurement"
    assert samples[65].measurement_gap_frames == 0
    assert samples[65].calibration_age_s == pytest.approx(1.0)


def test_calibration_measures_injected_gain_step():
    model = HardwareModel(np.random.default_rng(3))
    effects = FaultEffects(direct_gain_db=2.5)
    sample = model.step(0, effects)
    for frame in range(1, 65):
        sample = model.step(frame, effects)

    assert sample.calibration_finished
    assert sample.calibration_error_db == pytest.approx(-2.5, abs=0.2)
    assert sample.stored_gain_difference_db == pytest.approx(-2.5, abs=0.2)


def test_detector_stuck_fault_forces_reading():
    model = HardwareModel(np.random.default_rng(4))
    sample = model.step(1, FaultEffects(detector_stuck_v=0.52))

    assert sample.detector_v == pytest.approx(0.52)


def test_lna_disabled_changes_gain_and_current():
    model = HardwareModel(np.random.default_rng(5))
    sample = model.step(1, FaultEffects(lna_direct_enabled=False))

    assert sample.direct_gain_db < sample.reflected_gain_db
    assert sample.current_ma < 100.0


def test_cal_tone_leak_changes_switch_state():
    model = HardwareModel(np.random.default_rng(6))
    sample = model.step(1, FaultEffects(cal_tone_leak=True))

    assert sample.switches[2] == 1
    assert sample.cal_tone_leak


def test_temperature_rise_and_supply_sag_are_visible():
    model = HardwareModel(np.random.default_rng(7))
    sample = model.step(1, FaultEffects(temperature_rise_c=40.0, supply_sag_v=0.8))

    assert sample.temperature_c == pytest.approx(65.0, abs=0.2)
    assert sample.supply_v == pytest.approx(4.2, abs=0.2)


def test_same_seed_gives_identical_hardware_samples():
    def collect(seed: int) -> list:
        model = HardwareModel(np.random.default_rng(seed))
        return [model.step(frame, FaultEffects()) for frame in range(70)]

    assert collect(42) == collect(42)
