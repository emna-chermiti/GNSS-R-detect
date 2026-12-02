"""Deterministic spreading-code, correlation and RCI calculations."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.signal import fftconvolve

from .config import SIGNAL


@dataclass(frozen=True)
class SignalResult:
    """One pair of correlated direct/reflected channel observations."""

    direct_power_dbm: float
    reflected_power_dbm: float
    noise_floor_dbm: float
    direct_snr_db: float
    reflected_snr_db: float
    correlation_peak_direct: float
    correlation_noise_direct: float
    correlation_peak_reflected: float
    correlation_noise_reflected: float
    direct_peak_lag_chips: float
    reflected_peak_lag_chips: float
    correlation_direct: np.ndarray
    correlation_reflected: np.ndarray
    lags_chips: np.ndarray
    r_raw_db: float


@dataclass(frozen=True)
class RciResult:
    """Baseline-relative reflectivity change, trend and anomaly state."""

    baseline_db: float | None
    rci_db: float | None
    trend_db_per_hour: float
    mad_db: float
    anomaly_threshold_db: float
    is_anomaly: bool


def generate_code(length: int = SIGNAL["code_length_chips"]) -> np.ndarray:
    """Return a deterministic +/-1 maximal-length LFSR spreading code."""
    state = 0x3FF  # non-zero 10-bit seed
    chips = np.empty(length, dtype=float)
    for index in range(length):
        bit = ((state >> 9) ^ (state >> 2)) & 1  # x^10 + x^3 + 1
        state = ((state << 1) | bit) & 0x3FF
        chips[index] = 1.0 if bit else -1.0
    return chips


def correlate(signal: np.ndarray, code: np.ndarray, samples_per_chip: int = 1) -> np.ndarray:
    """Return the full cross-correlation of a signal with an upsampled code."""
    local = np.repeat(code, samples_per_chip)
    return fftconvolve(signal, local[::-1], mode="full")


def _peak_metrics(
    correlation: np.ndarray,
    zero_index: int,
    samples_per_chip: int,
    expected_lag_chips: float,
) -> tuple[float, float, float]:
    """Return peak, local noise RMS and lag at the expected delay."""
    offset = int(round(expected_lag_chips * samples_per_chip))
    peak_index = int(
        np.clip(zero_index + offset, 0, correlation.size - 1)
    )
    peak = float(correlation[peak_index])

    exclusion = int(round(SIGNAL["peak_exclusion_chips"] * samples_per_chip))
    window = int(round(SIGNAL["noise_window_chips"] * samples_per_chip))
    start = max(0, peak_index - window)
    stop = min(correlation.size, peak_index + window + 1)
    mask = np.zeros(correlation.size, dtype=bool)
    mask[start:stop] = True
    mask[max(0, peak_index - exclusion) : min(
        correlation.size, peak_index + exclusion + 1
    )] = False

    noise = float(np.sqrt(np.mean(correlation[mask] ** 2))) if mask.any() else 0.0
    return peak, noise, expected_lag_chips


def simulate_signal(
    rng: np.random.Generator,
    *,
    reflectivity_loss_db: float,
    excess_delay_chips: float,
    direct_gain_db: float = 0.0,
    reflected_gain_db: float = 0.0,
    direct_snr_db: float = SIGNAL["direct_snr_db"],
    reflected_snr_db: float | None = None,
    code: np.ndarray | None = None,
) -> SignalResult:
    """Simulate both channels, correlate them and return measured metrics."""
    code = generate_code() if code is None else code
    samples_per_chip = SIGNAL["samples_per_chip"]
    local = np.repeat(code, samples_per_chip)
    sample_count = local.size

    direct_amplitude = 10.0 ** (direct_gain_db / 20.0)
    reflected_amplitude = 10.0 ** ((reflected_gain_db - reflectivity_loss_db) / 20.0)
    baseline_loss_db = SIGNAL["reflectivity_loss_db"]
    if reflected_snr_db is None:
        reflected_snr_db = direct_snr_db - baseline_loss_db

    # Noise stays fixed when gain or surface loss changes; only the signal scales.
    direct_sigma = np.sqrt(sample_count) / 10.0 ** (direct_snr_db / 20.0)
    reflected_sigma = (
        10.0 ** (-baseline_loss_db / 20.0)
        * np.sqrt(sample_count)
        / 10.0 ** (reflected_snr_db / 20.0)
    )

    direct_signal = direct_amplitude * local + rng.normal(0.0, direct_sigma, sample_count)

    delay_samples = int(round(excess_delay_chips * samples_per_chip))
    delay_samples = max(1, min(delay_samples, sample_count - 1))
    reflected_signal = np.zeros(sample_count, dtype=float)
    reflected_signal[delay_samples:] = reflected_amplitude * local[:-delay_samples]
    reflected_signal += rng.normal(0.0, reflected_sigma, sample_count)

    correlation_direct = correlate(direct_signal, code, samples_per_chip)
    correlation_reflected = correlate(reflected_signal, code, samples_per_chip)
    zero_index = local.size - 1
    lags_chips = (np.arange(correlation_direct.size) - zero_index) / samples_per_chip

    direct_peak, direct_noise, direct_lag = _peak_metrics(
        correlation_direct, zero_index, samples_per_chip, 0.0
    )
    reflected_peak, reflected_noise, reflected_lag = _peak_metrics(
        correlation_reflected,
        zero_index,
        samples_per_chip,
        delay_samples / samples_per_chip,
    )

    # Reported SNR and R_raw are host-integrated; the peaks above are one period.
    direct_snr = (
        direct_snr_db
        + direct_gain_db
        + rng.normal(0.0, SIGNAL["snr_noise_db"])
    )
    reflected_snr = (
        reflected_snr_db
        + reflected_gain_db
        + baseline_loss_db
        - reflectivity_loss_db
        + rng.normal(0.0, SIGNAL["snr_noise_db"])
    )
    direct_snr = max(float(direct_snr), SIGNAL["snr_floor_db"])
    reflected_snr = max(float(reflected_snr), SIGNAL["snr_floor_db"])

    direct_power_dbm = SIGNAL["direct_power_dbm"] + direct_gain_db
    reflected_power_dbm = (
        SIGNAL["direct_power_dbm"] + reflected_gain_db - reflectivity_loss_db
    )
    noise_floor_dbm = SIGNAL["direct_power_dbm"] + 20.0 * np.log10(direct_sigma)
    r_raw_db = (
        reflected_power_dbm
        - direct_power_dbm
        + rng.normal(0.0, SIGNAL["r_raw_noise_db"])
    )

    return SignalResult(
        direct_power_dbm=float(direct_power_dbm),
        reflected_power_dbm=float(reflected_power_dbm),
        noise_floor_dbm=float(noise_floor_dbm),
        direct_snr_db=float(direct_snr),
        reflected_snr_db=float(reflected_snr),
        correlation_peak_direct=direct_peak,
        correlation_noise_direct=direct_noise,
        correlation_peak_reflected=reflected_peak,
        correlation_noise_reflected=reflected_noise,
        direct_peak_lag_chips=float(direct_lag),
        reflected_peak_lag_chips=float(reflected_lag),
        correlation_direct=correlation_direct,
        correlation_reflected=correlation_reflected,
        lags_chips=lags_chips,
        r_raw_db=float(r_raw_db),
    )


def compute_rci(
    r_corrected_history: list[float],
    times_s: list[float],
    baseline_frames: int = SIGNAL["baseline_frames"],
    anomaly_k: float = SIGNAL["anomaly_k"],
    trend_frames: int = SIGNAL["trend_frames"],
) -> RciResult:
    """Compute baseline, RCI, recent dB/hour trend and MAD anomaly state."""
    if len(r_corrected_history) != len(times_s):
        raise ValueError("history and time lists must have equal length")
    if not r_corrected_history:
        return RciResult(None, None, 0.0, SIGNAL["mad_floor_db"], 0.0, False)

    values = np.asarray(r_corrected_history, dtype=float)
    baseline_count = max(1, int(baseline_frames))
    baseline_values = values[:baseline_count]
    baseline = float(np.median(baseline_values))
    rci_values = values - baseline
    current_rci = float(rci_values[-1])

    trend_count = max(2, int(trend_frames))
    trend_values = rci_values[-trend_count:]
    trend_times = np.asarray(times_s[-trend_count:], dtype=float)
    if len(trend_values) >= 2 and trend_times[-1] > trend_times[0]:
        hours = trend_times / 3600.0
        trend_db_per_hour = float(np.polyfit(hours, trend_values, 1)[0])
    else:
        trend_db_per_hour = 0.0

    baseline_rci = baseline_values - baseline
    mad = float(np.median(np.abs(baseline_rci - np.median(baseline_rci))))
    mad = max(mad, SIGNAL["mad_floor_db"])
    threshold = float(anomaly_k * mad)

    return RciResult(
        baseline_db=baseline,
        rci_db=current_rci,
        trend_db_per_hour=trend_db_per_hour,
        mad_db=mad,
        anomaly_threshold_db=threshold,
        is_anomaly=bool(abs(current_rci) > threshold),
    )
