"""Central configuration for the simulated GNSS-R smart instrument.

Every physical assumption, threshold, weight and nominal value lives here.
Values marked "datasheet" come from a component data sheet. Values marked
"assumption" are engineering estimates for this university project and have
not been measured on fabricated hardware.
"""

# ---------------------------------------------------------------------------
# Project identity
# ---------------------------------------------------------------------------
PROJECT_NAME = "GNSS-R Smart Instrument"
PROJECT_TAGLINE = "Two-channel L1 reflectometry with conducted RF calibration"
SIMULATION_BANNER = "SIMULATED DATA - NO PHYSICAL HARDWARE OR REAL SDR CONNECTED"
L1_FREQUENCY_MHZ = 1575.42  # datasheet: GPS/Galileo L1 carrier

# ---------------------------------------------------------------------------
# Nominal operating points (shared by the hardware and health models)
# ---------------------------------------------------------------------------
NOMINAL_TEMPERATURE_C = 25.0  # assumption: laboratory ambient temperature
NOMINAL_SUPPLY_V = 5.0        # assumption: 5 V rail nominal
NOMINAL_CURRENT_MA = 100.0    # assumption: board current at 5 V

# ---------------------------------------------------------------------------
# RF chain, per channel (direct and reflected are assumed identical)
# ---------------------------------------------------------------------------
RF = {
    "switch_loss_db": 0.5,             # assumption: RF switch insertion loss
    "lna_gain_db": 20.5,               # assumption: selected LNA gain
    "lna_nf_db": 0.9,                  # assumption: LNA noise figure
    "saw_loss_typical_db": 1.3,        # datasheet: SAW insertion loss, typical
    "saw_loss_worst_db": 1.8,          # datasheet: SAW insertion loss, worst case
    "tap_loss_db": 0.5,                # assumption: tap insertion loss on the RF path
    "s4_loading_db": 0.4,              # assumption: detector tap loading; needs RF validation
    "cal_tone_dbm": -40.0,             # assumption: conducted CW calibration level
    # Tap coupling is large, so the detector sees -45.4 dBm for a -40 dBm tone
    # after the nominal 18.2 dB channel gain and the 0.4 dB S4 load.
    "detector_coupling_loss_db": 23.2,  # assumption: resistive tap + detector path
    "detector_slope_v_per_db": 0.021,   # datasheet: ADL5513 nominal slope
    "detector_zero_dbm": -88.0,         # datasheet: V = slope * (Pin + 88)
    "detector_min_v": 0.5,              # datasheet: ADL5513 output clip, low
    "detector_max_v": 2.0,              # datasheet: ADL5513 output clip, high
    "adc_bits": 12,                     # datasheet: STM32 ADC resolution
    "adc_vref_v": 3.3,                  # assumption: ADC reference voltage
    "adc_oversample": 16,               # design choice: 16x oversampling
}

# ---------------------------------------------------------------------------
# Switch modes. This is the only place where the S1-S3 table is defined.
# S4 is separate: 0 = direct detector tap, 1 = reflected detector tap.
# ---------------------------------------------------------------------------
MODES = {
    "measurement": (1, 1, 0),
    "rf_calibration": (0, 0, 1),
    "noise_reference": (0, 0, 0),
}
MODE_IDS = {name: index for index, name in enumerate(MODES)}
S4_CHANNELS = {0: "direct", 1: "reflected"}

# Human-readable switch roles for the dashboard. MODES remains the only
# S1-S3 mode table; this dict only labels what each switch does.
SWITCHES = {
    "S1": {"label": "Direct input", "states": {0: "internal path", 1: "antenna"}},
    "S2": {"label": "Reflected input", "states": {0: "internal path", 1: "antenna"}},
    "S3": {"label": "Cal tone", "states": {0: "off", 1: "on"}},
    "S4": {"label": "Detector tap", "states": S4_CHANNELS},
}

# ---------------------------------------------------------------------------
# Calibration schedule and error model
# ---------------------------------------------------------------------------
CALIBRATION = {
    "interval_s": 60.0,                   # design choice: calibrate every 60 s
    "duration_s": 5.0,                    # design choice: 5 s per calibration
    "nominal_gain_difference_db": 0.0,    # assumption: matched channel gains
    "detector_noise_db": 0.03,            # assumption: detector repeatability
    "temperature_drift_db_per_c": 0.01,   # assumption: gain drift with temperature
    "temperature_drift_max_db": 0.4,      # assumption: worst-case drift magnitude
    "measurement_s4": 0,                  # design choice: monitor direct tap while measuring
}

# ---------------------------------------------------------------------------
# Signal model defaults (all values are simulation assumptions)
# ---------------------------------------------------------------------------
SIGNAL = {
    "code_length_chips": 1023,        # design choice: GPS C/A-style code length
    "samples_per_chip": 8,            # simulation choice: resolves a 0.2 chip delay
    "direct_snr_db": 18.0,            # assumption: post-correlation peak SNR
    "direct_power_dbm": -130.0,       # assumption: typical L1 power at the antenna
    "reflectivity_loss_db": 6.0,      # assumption: baseline reflected/direct ratio
    "excess_delay_chips": 0.5,        # assumption: surface-path excess delay
    "peak_exclusion_chips": 2.0,      # correlation noise is measured outside this window
    "noise_window_chips": 50.0,       # local window used for the away-from-peak RMS
    "r_raw_noise_db": 0.05,           # assumption: residual noise after host averaging
    "snr_noise_db": 0.2,              # assumption: residual SNR noise after host averaging
    "snr_floor_db": -20.0,            # assumption: reported SNR floor when no peak is found
    "baseline_frames": 60,            # default RCI baseline length
    "trend_frames": 60,               # recent window used for the dB/hour trend
    "anomaly_k": 3.0,                 # default MAD anomaly multiplier
    "mad_floor_db": 0.05,             # assumption: avoids a zero anomaly threshold
}

# ---------------------------------------------------------------------------
# Hardware monitoring defaults (all values are simulation assumptions)
# ---------------------------------------------------------------------------
HARDWARE = {
    "temperature_drift_c": 1.5,           # slow ambient drift around nominal
    "temperature_drift_period_s": 600.0,  # one drift cycle per 600 s scenario
    "temperature_noise_c": 0.05,          # TMP117 read noise
    "supply_variation_v": 0.15,           # +/-3 % around 5 V
    "supply_drift_period_s": 300.0,       # slow supply wander
    "supply_noise_v": 0.005,              # INA219 read noise
    "current_noise_ma": 1.5,              # INA219 read noise
    "lna_current_ma": 20.0,               # assumption: current saved per disabled LNA
    "detector_hold_noise_v": 0.001,       # sample-and-hold noise in measurement mode
    "adc_noise_lsb": 0.5,                 # residual noise after 16x oversampling
}

# ---------------------------------------------------------------------------
# Health thresholds, confidence weights and classifier thresholds.
# This is the ONE dict for health thresholds and weights.
# ---------------------------------------------------------------------------
HEALTH = {
    # Flag thresholds
    "gain_drift_warn_db": 1.0,     # assumption: warning threshold
    "gain_fault_db": 2.0,          # assumption: fault threshold
    "temp_high_c": 60.0,           # assumption: RF section temperature limit
    "supply_low_v": 4.5,           # assumption: -10 % rail limit
    "supply_high_v": 5.5,          # assumption: +10 % rail limit
    "current_high_ma": 150.0,      # assumption: board current limit
    "detector_min_v": 0.55,        # assumption: usable ADL5513 lower limit
    "detector_max_v": 1.95,        # assumption: usable ADL5513 upper limit
    "low_snr_db": 6.0,             # assumption: minimum useful correlation SNR

    # Confidence model: four sub-scores in [0, 1], then flag penalties.
    "confidence_weights": {
        "snr": 0.40,
        "calibration": 0.30,
        "temperature": 0.15,
        "supply": 0.15,
    },
    "snr_full_db": 14.0,              # assumption: SNR for a full SNR sub-score
    "nominal_temperature_c": NOMINAL_TEMPERATURE_C,
    "nominal_supply_v": NOMINAL_SUPPLY_V,
    "supply_confidence_span_v": 0.5,  # supply sub-score reaches 0 at +/-0.5 V

    # Points subtracted for each active flag (assumption: tuned for demo clarity)
    "flag_penalties": {
        "GAIN_DRIFT_WARN": 8.0,
        "GAIN_FAULT": 20.0,
        "TEMP_HIGH": 10.0,
        "SUPPLY_LOW": 10.0,
        "SUPPLY_HIGH": 10.0,
        "CURRENT_HIGH": 8.0,
        "DETECTOR_RANGE": 8.0,
        "LNA_DISABLED": 20.0,
        "CAL_TONE_LEAK": 15.0,
        "LOW_SNR": 12.0,
    },

    # Classifier evidence thresholds (assumption: tuned for demo clarity)
    "classifier_cal_change_db": 0.8,
    "classifier_reflectivity_change_db": 1.5,

    # Severity used by the dashboard chips
    "flag_severity": {
        "GAIN_DRIFT_WARN": "warn",
        "GAIN_FAULT": "fault",
        "TEMP_HIGH": "warn",
        "SUPPLY_LOW": "warn",
        "SUPPLY_HIGH": "warn",
        "CURRENT_HIGH": "warn",
        "DETECTOR_RANGE": "warn",
        "LNA_DISABLED": "fault",
        "CAL_TONE_LEAK": "fault",
        "LOW_SNR": "warn",
    },
}

# ---------------------------------------------------------------------------
# Fault-injection defaults (all magnitudes are simulation assumptions)
# ---------------------------------------------------------------------------
FAULTS = {
    "direct_gain_step_db": 2.5,
    "direct_gain_ramp_db": 2.5,
    "reflected_gain_step_db": 2.5,
    "reflected_gain_ramp_db": 2.5,
    "temperature_rise_c": 40.0,
    "supply_sag_v": 0.8,
    "detector_stuck_v": 0.52,
    "ramp_frames": 60,
}

# ---------------------------------------------------------------------------
# Scenario presets: numbers here, scenario composition in scenarios.py
# ---------------------------------------------------------------------------
SCENARIO_DEFAULTS = {
    "normal": {
        "reflectivity_ramp_db": 0.0,
        "ramp_start_frame": 0,
        "ramp_frames": 1,
        "seasonal_trend_db": 0.0,
    },
    "hardware_degradation": {
        "reflectivity_ramp_db": 0.0,
        "ramp_start_frame": 0,
        "ramp_frames": 1,
        "seasonal_trend_db": 0.0,
        "fault_kind": "direct_gain_step",
        "fault_magnitude_db": FAULTS["direct_gain_step_db"],
        "fault_start_frame": 90,
    },
    "surface_change": {
        "reflectivity_ramp_db": 3.0,
        "ramp_start_frame": 90,
        "ramp_frames": 300,
        "seasonal_trend_db": 0.3,
    },
}

# ---------------------------------------------------------------------------
# Demo playback (the scenario clock advances one second per frame)
# ---------------------------------------------------------------------------
DEMO = {
    "scenario_frames": 600,        # design choice: 600 frames per scenario
    "frame_interval_s": 1.0,       # design choice: one simulated second per frame
    "frames_per_refresh": 5,       # demo playback: 5 frames per refresh
    "refresh_hz": 4.0,             # demo playback: about 4 refreshes per second
    "prefill_frames": 180,         # dashboard opens with a populated history
}
