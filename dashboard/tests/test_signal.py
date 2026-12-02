"""Signal generation, correlation, SNR and RCI tests."""

import numpy as np
import pytest

from dashboard.backend.config import SIGNAL
from dashboard.backend.signal_model import (
    compute_rci,
    correlate,
    generate_code,
    simulate_signal,
)


def test_code_is_deterministic_and_bipolar():
    code = generate_code()

    assert code.shape == (SIGNAL["code_length_chips"],)
    assert set(code) == {-1.0, 1.0}
    assert np.array_equal(code, generate_code())


def test_code_repeats_with_lfsr_period():
    period = SIGNAL["code_length_chips"]
    long_code = generate_code(2 * period)

    assert np.array_equal(long_code[:period], long_code[period:])


def test_correlation_peak_is_at_known_delay():
    code = generate_code()
    samples_per_chip = SIGNAL["samples_per_chip"]
    local = np.repeat(code, samples_per_chip)
    delay_samples = 5

    signal = np.zeros_like(local)
    signal[delay_samples:] = local[:-delay_samples]
    correlation = correlate(signal, code, samples_per_chip)
    peak_lag_chips = (
        int(np.argmax(correlation)) - (local.size - 1)
    ) / samples_per_chip

    assert peak_lag_chips == pytest.approx(
        delay_samples / samples_per_chip, abs=1e-9
    )


def test_simulated_snr_is_close_to_requested_value():
    result = simulate_signal(
        np.random.default_rng(7),
        reflectivity_loss_db=6.0,
        excess_delay_chips=0.5,
    )

    assert result.direct_snr_db == pytest.approx(SIGNAL["direct_snr_db"], abs=4.0)
    assert result.reflected_snr_db == pytest.approx(
        SIGNAL["direct_snr_db"] - 6.0, abs=4.0
    )
    assert result.reflected_snr_db < result.direct_snr_db


def test_r_raw_tracks_reflectivity_change():
    differences = []
    for seed in range(10):
        weak = simulate_signal(
            np.random.default_rng(seed),
            reflectivity_loss_db=6.0,
            excess_delay_chips=0.5,
        )
        strong = simulate_signal(
            np.random.default_rng(seed),
            reflectivity_loss_db=3.0,
            excess_delay_chips=0.5,
        )
        differences.append(strong.r_raw_db - weak.r_raw_db)

    assert float(np.mean(differences)) == pytest.approx(3.0, abs=0.5)


def test_r_raw_contains_measurement_noise():
    values = [
        simulate_signal(
            np.random.default_rng(seed),
            reflectivity_loss_db=6.0,
            excess_delay_chips=0.5,
        ).r_raw_db
        for seed in range(5)
    ]

    assert float(np.std(values)) > 0.01


def test_gain_step_improves_direct_snr():
    nominal = simulate_signal(
        np.random.default_rng(9),
        reflectivity_loss_db=6.0,
        excess_delay_chips=0.5,
    )
    boosted = simulate_signal(
        np.random.default_rng(9),
        reflectivity_loss_db=6.0,
        excess_delay_chips=0.5,
        direct_gain_db=2.5,
    )

    assert boosted.direct_snr_db > nominal.direct_snr_db + 1.5
    assert boosted.r_raw_db < nominal.r_raw_db


def test_same_seed_gives_identical_signal_output():
    first = simulate_signal(
        np.random.default_rng(42),
        reflectivity_loss_db=6.0,
        excess_delay_chips=0.5,
    )
    second = simulate_signal(
        np.random.default_rng(42),
        reflectivity_loss_db=6.0,
        excess_delay_chips=0.5,
    )

    assert np.array_equal(first.correlation_direct, second.correlation_direct)
    assert np.array_equal(first.correlation_reflected, second.correlation_reflected)
    assert first.r_raw_db == second.r_raw_db


def test_three_db_step_produces_visible_rci_and_anomaly():
    values = [0.0] * 60 + [3.0] * 10
    times = [float(index) for index in range(len(values))]

    result = compute_rci(values, times, baseline_frames=60, anomaly_k=3.0)

    assert result.baseline_db == pytest.approx(0.0)
    assert result.rci_db == pytest.approx(3.0)
    assert result.is_anomaly
    assert result.trend_db_per_hour > 0.0


def test_small_change_is_not_an_anomaly():
    values = [0.0] * 60 + [0.1] * 10
    times = [float(index) for index in range(len(values))]

    result = compute_rci(values, times, baseline_frames=60, anomaly_k=3.0)

    assert not result.is_anomaly


def test_baseline_uses_first_n_frames_only():
    values = [1.0] * 60 + [4.0] * 10
    times = [float(index) for index in range(len(values))]

    result = compute_rci(values, times, baseline_frames=60)

    assert result.baseline_db == pytest.approx(1.0)
    assert result.rci_db == pytest.approx(3.0)


def test_trend_uses_only_the_recent_window():
    values = [0.0] * 120 + [3.0] * 60
    times = [float(index) for index in range(len(values))]

    result = compute_rci(values, times, baseline_frames=60, trend_frames=60)

    assert result.trend_db_per_hour == pytest.approx(0.0, abs=1.0)


def test_empty_history_has_no_baseline():
    result = compute_rci([], [])

    assert result.baseline_db is None
    assert result.rci_db is None
    assert not result.is_anomaly
