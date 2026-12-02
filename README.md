# GNSS-R Smart Instrument — Simulated Dashboard

> **SIMULATED DATA — NO PHYSICAL HARDWARE OR REAL SDR CONNECTED**

A compact Python project that simulates a two-channel L1 GNSS-R reflectometer, its RF calibration loop, health monitoring, fault classification, and packed telemetry. The Streamlit dashboard consumes only the `Frame` objects produced by the backend.

The project is intentionally small and readable: plain functions and dataclasses, short modules, type hints, and no database, web server, authentication, async code, or soil-moisture retrieval.

## Quick start

Requirements: Python 3.11 or newer (tested with Python 3.14).

```powershell
python -m pip install -r requirements.txt
streamlit run dashboard/app.py
```

Run the tests from the repository root:

```powershell
python -m pytest -q
```

The suite covers protocol round trips, signal processing, hardware faults, scenarios, frame composition, and headless Streamlit rendering.

## Dashboard

The interface is a compact dark RF monitoring workstation: a persistent status toolbar, scenario controls in the sidebar, and five tab consoles.

| Tab | Role | What it shows |
| --- | --- | --- |
| **01 · Overview** | Showcase | Scenario status, compact metric strip, RF signal history, current channel quality, reflectivity/RCI, calibration and hardware stability, classifier diagnostics, and event timeline. |
| **02 · Signal** | Analysis workstation | Direct/reflected SNR and power, noise floor, correlation around the expected delay, peak diagnostics, SNR history, reflectivity budget, and integration state. |
| **03 · Hardware** | Instrumentation panel | Live RF topology, stage gain/noise budget, S1–S4 switch states, detector and ADC detail, calibration status, calibration history, detector stability, and calibration events. |
| **04 · Health** | Reliability console | Confidence history and weighted terms, flag penalty, classifier verdict, active flags, and a monitor matrix using the configured limits. |
| **05 · Telemetry** | Embedded-engineering console | Encoded host and MCU packets, hex dumps, decoded payloads, channel flags, CRC status, event CSV export, and the full event log. |

The toolbar carries the health and channel indicators, simulated clock, `DEMO STREAM` source badge, time-window selector, pause/resume control, and settings. Available windows are 15 minutes, 1 hour, and 3 hours. Settings also expose playback rate, frames per refresh, and a history CSV export; the telemetry console exports the event log as CSV.

Every KPI, panel title, table column, and unit carries a small `?` with a plain-English definition on hover. The Telemetry tab ends with an **About & glossary** card that explains the instrument and the core signal, RF, health, and telemetry terms.

The session, and every scenario or seed switch, opens with 180 s of preloaded demo history so charts and diagnostics are populated immediately. Reset returns the selected scenario to frame zero. Playback advances five simulated seconds per refresh at 4 Hz by default, and Step advances one frame. Live updates are scoped to the active tab and keep the existing Plotly canvases visible, so resumed playback does not blank or fade the charts at any time window.

The source badge never says `LIVE`: the dashboard uses `SimulatedSource` only. A full synthetic-data disclosure remains visible in the sidebar.

## Demo scenarios

| Scenario | Behaviour |
| --- | --- |
| **Normal operation** | Stable electronics and surface; no health flags and confidence stays high. |
| **Hardware degradation** | A +2.5 dB direct-channel gain step starts at frame 90. Calibration at frames 120–124 measures the change, raises `GAIN_FAULT`, drops confidence, and the classifier reports `HARDWARE suspected`. |
| **Surface change** | Reflectivity ramps by about 3 dB starting at frame 90 while the electronics stay healthy. RCI becomes anomalous and the classifier reports `ENVIRONMENT / SURFACE change likely`. |

All scenarios run for 600 simulated seconds with one frame per second. The first calibration window is frames 60–64, so the baseline frames are clean; calibration repeats every 60 s for 5 s.

## How a frame is built

```text
fault schedule
    -> hardware model (switches, detector, monitors, calibration)
    -> signal model (direct/reflected correlation, SNR, R_raw)
    -> health model (flags, confidence)
    -> classifier (hardware vs environment)
    -> RCI (baseline, trend, anomaly)
    -> host + MCU payloads
    -> packed packets with CRC-16
    -> one Frame dataclass
```

The dashboard reads the resulting frame. It does not run the simulation or decode packets independently.

## Signal model

- Deterministic 1023-chip GPS C/A-style LFSR code at eight samples per chip.
- Full-code FFT correlation for the direct and reflected channels.
- The reflected path has a configured excess delay of 0.5 chips.
- Reported SNR and `R_raw` are host-integrated values; the plotted correlation peaks are single-period diagnostics.
- SNR is measured at the expected code delay, not the global correlation maximum, so a dead channel reports low SNR rather than a noise peak.
- `R_raw` is the reflected/direct power ratio plus 0.05 dB residual noise.
- RCI uses the median of the first 60 valid corrected values as its baseline, a 60-frame trend window, and a 3×MAD anomaly threshold with a 0.05 dB floor.

## Hardware model and calibration

The RF chain per channel is modelled as:

```text
switch loss -> LNA -> SAW -> tap
-0.5 dB      +20.5 dB  -1.3 dB  -0.5 dB  = 18.2 dB nominal gain
```

The typical Friis noise figure is about 1.42 dB. A −40 dBm calibration tone, the 18.2 dB channel gain, 23.2 dB detector coupling loss, and 0.4 dB S4 loading produce −45.4 dBm at the detector, or about 0.8946 V.

Switch roles:

- **S1 / S2** select the direct/reflected antenna or internal path.
- **S3** enables the calibration tone.
- **S4** selects the detector tap: `0 = direct`, `1 = reflected`.

Calibration measures the reflected-minus-direct detector power, adds a temperature-drift term clamped to ±0.4 dB, and stores the result. Measurement correction is:

```text
R_corrected = R_raw - stored_gain_difference
calibration_error = stored_gain_difference - nominal
```

The detector is an ADL5513-style linear-in-dB model with 21 mV/dB slope, −88 dBm zero, 0.5–2.0 V output clipping, and a 12-bit ADC with 16× oversampling.

## Health and classification

Confidence is a weighted score:

```text
confidence = 100 × (0.40 × SNR + 0.30 × calibration
                    + 0.15 × temperature + 0.15 × supply)
             - active flag penalties
```

The result is clipped to 0–100. Flags cover gain drift/fault, temperature, supply, current, detector range, disabled LNAs, calibration-tone leakage, and low SNR.

The classifier uses two evidence thresholds:

- Hardware evidence: calibration error change ≥ 0.8 dB, or any active hardware flag other than `LOW_SNR`.
- Surface evidence: corrected reflectivity change ≥ 1.5 dB without hardware evidence.

`LOW_SNR` is excluded from hardware evidence because it can have an environmental cause.

## Telemetry protocol

Frames are little-endian and use CRC-16/CCITT-FALSE (polynomial `0x1021`, initial value `0xFFFF`).

```text
sync (2 B) | version (1 B) | type (1 B) | length (2 B) | payload (N B) | CRC (2 B)
```

| Packet | Type | Payload struct | Payload size | Frame size |
| --- | --- | --- | --- | --- |
| Host signal results | `0x01` | `<5f` | 20 B | 28 B |
| MCU monitoring results | `0x02` | `<ffBBBHHH` | 17 B | 25 B |

Host payload: direct power, reflected power, noise floor, correlation peak, correlation noise.

MCU payload: RF temperature, calibration error, channel flags, mode ID, switch state, ADC counts, supply in mV, current in mA.

Channel flag bits: `0x01` direct LNA disabled, `0x02` reflected LNA disabled, `0x04` calibration tone leaking in measurement mode.

The C mirror of the packed structs is in `firmware/telemetry.h`. A corrupted host packet increments the visible CRC error count and invalidates that frame while the MCU packet remains valid.

## Project layout

```text
dashboard/
  backend/
    config.py          All assumptions, thresholds, RF budget, modes and health weights
    protocol.py        Packed structs, framing, CRC and typed payloads
    signal_model.py    Code generation, correlation, SNR, R_raw and RCI
    hardware_model.py  Switches, detector, monitors, calibration and RF helpers
    scenarios.py       Fault injection and the three demo presets
    health.py          Flags, confidence and the evidence classifier
    source.py          Frame composition, event log and serial reader
  app.py             Streamlit entry point, persistent toolbar, playback and session state
  theme.py           Dark aerospace workstation CSS and design tokens
  ui.py              Toolbar, chips, panels, diagnostics, feeds and RF topology
  common.py          Shared formatting, CSV builders and event helpers
  views.py           Overview, Signal and Health tabs
  hardware_view.py   Hardware and calibration tab
  telemetry_view.py  Telemetry and event-log tab
  figures.py         Plotly figures and shared chart template
  tests/             Protocol, signal, hardware, scenario, source and dashboard tests
firmware/
  telemetry.h        C mirror of the packed payload structs
```

## Configuration

Every physical assumption, threshold, weight, nominal value, and scenario magnitude lives in `backend/config.py`:

- `RF` — RF chain and detector assumptions.
- `MODES` — the only S1–S3 mode table.
- `SWITCHES` — human-readable switch roles for the UI.
- `CALIBRATION` — schedule, drift and repeatability.
- `SIGNAL` — code, correlation, SNR, baseline and anomaly settings.
- `HARDWARE` — monitor noise and drift.
- `HEALTH` — the single dict for health thresholds, confidence weights, flag penalties and classifier thresholds.
- `FAULTS` and `SCENARIO_DEFAULTS` — fault magnitudes and scenario composition.
- `DEMO` — scenario length, playback defaults and the dashboard preload length.

No hardware is opened by the demo. `SerialSource` can wrap any `BinaryIO` stream, but the dashboard always uses `SimulatedSource`.

## Limitations

- All data is simulated. No physical hardware, SDR, antenna, or RF calibration measurement is used.
- Component values marked as assumptions in `config.py` are engineering estimates, not measurements from fabricated hardware.
- The detector coupling, switch semantics, fault magnitudes, and noise values are illustrative.
- No soil-moisture product is computed or displayed.
- No persistence, database, authentication, or remote API is included.
- The demo is a teaching and integration exercise, not a calibrated scientific instrument.

See `LICENSE` for the repository licence.
