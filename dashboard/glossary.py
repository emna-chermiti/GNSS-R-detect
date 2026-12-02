"""Plain-English definitions shared by tooltips and the glossary card.

Keeping the wording in one place means a KPI tooltip and the Telemetry/About
glossary can never drift apart.  Keys are the exact labels shown in the UI.
"""

from __future__ import annotations

# Tooltip definitions.  Short enough to read in a hover card, specific enough
# to explain the number rather than just expanding the acronym.
TERM_TIPS: dict[str, str] = {
    # Units and signal notation
    "dB": (
        "Decibel: a logarithmic ratio between two power levels. "
        "+3 dB is about twice the power; -3 dB is about half."
    ),
    "dBm": (
        "Absolute power relative to 1 milliwatt (0 dBm = 1 mW). "
        "A typical GPS L1 signal at the antenna is about -130 dBm."
    ),
    "SNR": (
        "Signal-to-noise ratio: how far the wanted correlation peak sits "
        "above the background noise, in dB. Higher is better; below 6 dB "
        "is flagged as low."
    ),
    "Direct SNR": (
        "Signal-to-noise ratio of the direct (sky-facing) channel after "
        "correlation. Full confidence score at 14 dB; warning below 6 dB."
    ),
    "Reflected SNR": (
        "Signal-to-noise ratio of the reflected (ground-facing) channel "
        "after correlation. Usually lower than direct because the surface "
        "absorbs and scatters some power."
    ),
    "chips": (
        "One chip is one bit-period of the GPS spreading code (about 293 m "
        "in space). A 0.5-chip delay is roughly 150 m of extra path length."
    ),
    "RCI": (
        "Reflectivity Change Index: corrected reflected/direct power minus "
        "its baseline, in dB. Near 0 dB means no surface change; a large "
        "shift suggests the surface changed."
    ),
    "R raw": (
        "Reflectivity change before calibration correction, in dB. It "
        "contains both real surface change and any hardware gain drift."
    ),
    "R_raw": (
        "Reflectivity change before calibration correction, in dB. It "
        "contains both real surface change and any hardware gain drift."
    ),
    "R corrected": (
        "Reflectivity change after subtracting the stored calibration "
        "correction, in dB. Positive means the surface became more "
        "reflective. This is the value used to judge surface change."
    ),
    "R_corrected": (
        "Reflectivity change after subtracting the stored calibration "
        "correction, in dB. Positive means the surface became more "
        "reflective. This is the value used to judge surface change."
    ),
    "Baseline": (
        "Reference level built from the first valid measurements. RCI and "
        "the raw/corrected changes are all measured relative to it."
    ),
    "baseline": (
        "Reference level built from the first valid measurements. RCI and "
        "the raw/corrected changes are all measured relative to it."
    ),
    "Direct power": (
        "Power received by the direct channel at the antenna, in dBm. "
        "Typical GPS L1 power is around -130 dBm."
    ),
    "Reflected power": (
        "Power received by the reflected channel at the antenna, in dBm. "
        "Usually lower than direct by the surface reflection loss."
    ),
    "Noise floor": (
        "Correlation noise level when no signal peak is present, in dBm. "
        "It is the reference used to calculate SNR."
    ),
    "Correlation peak": (
        "Highest correlation amplitude found for this channel in the "
        "current frame. It is a single-period diagnostic, not the "
        "host-integrated value used for R_raw."
    ),
    "Correlation noise": (
        "Root-mean-square correlation noise measured away from the peak. "
        "The peak-to-noise ratio becomes the reported SNR."
    ),
    "Peak": (
        "Highest correlation amplitude for this channel in the current "
        "frame."
    ),
    "Noise RMS": (
        "Root-mean-square noise level measured away from the correlation "
        "peak."
    ),
    "Lag": (
        "Delay of the correlation peak in code chips. The reflected path is "
        "expected near +0.5 chip."
    ),

    # RF hardware
    "RF": (
        "Radio frequency: the analogue signal path between the antenna and "
        "the digitiser."
    ),
    "LNA": (
        "Low-noise amplifier: the first gain stage after the antenna. "
        "It boosts the tiny signal without adding much noise."
    ),
    "Direct LNA": (
        "Low-noise amplifier on the direct (sky) channel. It should be "
        "enabled for normal measurements."
    ),
    "Reflected LNA": (
        "Low-noise amplifier on the reflected (ground) channel. It should "
        "be enabled for normal measurements."
    ),
    "SAW": (
        "Surface-acoustic-wave filter: a passive band-pass filter that "
        "removes out-of-band interference before the tap and detector."
    ),
    "Tap": (
        "Directional coupler: samples a small copy of the RF signal for the "
        "detector while most of the power continues along the main path."
    ),
    "TAP": (
        "Directional coupler: samples a small copy of the RF signal for the "
        "detector while most of the power continues along the main path."
    ),
    "Switch": (
        "RF switch that selects the antenna or internal path (S1/S2), the "
        "calibration tone (S3), or the detector tap (S4)."
    ),
    "Switches": (
        "States of S1-S4 as binary digits: S1 direct input, S2 reflected "
        "input, S3 calibration tone, S4 detector tap (0 = direct)."
    ),
    "Switch state": (
        "S1-S4 packed into one byte, shown in hex and binary."
    ),
    "S1": "Direct-channel input switch: 1 = antenna, 0 = internal path.",
    "S2": "Reflected-channel input switch: 1 = antenna, 0 = internal path.",
    "S3": "Calibration-tone switch: 1 = tone on, 0 = tone off.",
    "S4": "Detector tap select: 0 = direct channel, 1 = reflected channel.",
    "Detector": (
        "ADL5513 RF power detector: converts RF power into a DC voltage "
        "that the ADC can read."
    ),
    "Detector in": "RF power arriving at the detector input, in dBm.",
    "Detector out": (
        "DC voltage produced by the detector. The usable window is "
        "0.55-1.95 V."
    ),
    "Detector input": "RF power arriving at the detector input, in dBm.",
    "Detector output": (
        "DC voltage produced by the detector. The usable window is "
        "0.55-1.95 V."
    ),
    "Usable window": (
        "Detector voltages where the measurement is accurate: 0.55-1.95 V."
    ),
    "Range status": (
        "Whether the detector output is inside or outside its usable "
        "voltage window."
    ),
    "ADC": (
        "Analogue-to-digital converter: turns the detector voltage into "
        "digital counts. This board uses a 12-bit ADC (0-4095)."
    ),
    "ADC counts": (
        "Raw 12-bit ADC reading from the detector, from 0 to 4095."
    ),
    "ADC voltage": (
        "Detector voltage reconstructed from the raw ADC counts and the "
        "3.3 V reference."
    ),
    "ADC LSB": (
        "Voltage represented by one ADC count (least-significant bit)."
    ),
    "Oversampling": (
        "Number of ADC samples averaged into one reading. Averaging lowers "
        "noise."
    ),
    "Direct gain": (
        "Total gain of the direct channel in dB, including switch, LNA and "
        "SAW losses plus any injected fault offset."
    ),
    "Reflected gain": (
        "Total gain of the reflected channel in dB, including switch, LNA "
        "and SAW losses plus any injected fault offset."
    ),
    "Gain (dB)": (
        "Signal gain or loss contributed by this stage, in dB. Positive is "
        "gain; negative is loss."
    ),
    "NF (dB)": (
        "Noise figure in dB: how much noise this stage adds. Lower is "
        "better."
    ),
    "Stage": "One block in the receive chain, from switch to tap.",
    "Total": "Combined gain and noise figure of the full receive chain.",
    "Basis": (
        "Where the number comes from: datasheet, typical value, or an "
        "engineering assumption."
    ),

    # Calibration
    "Calibration": (
        "A short internal test that measures the gain difference between "
        "the two RF channels using a known tone, then stores a correction."
    ),
    "Cal error": (
        "How far the stored channel correction is from the expected "
        "matched-channel value, in dB. Large values suggest hardware drift."
    ),
    "Calibration error": (
        "How far the stored channel correction is from the expected "
        "matched-channel value, in dB. 1 dB warns; 2 dB faults."
    ),
    "Cal age": "Seconds since the last successful calibration finished.",
    "Calibration age": (
        "Seconds since the last successful calibration finished."
    ),
    "Stored gain difference": (
        "The correction stored by the last calibration, in dB. It is "
        "subtracted from R_raw to produce R_corrected."
    ),
    "Gain difference": (
        "The stored correction between the direct and reflected channels, "
        "in dB. It is subtracted from R_raw to produce R_corrected."
    ),
    "Warning / fault limits": (
        "Calibration thresholds: 1.0 dB warns and 2.0 dB faults."
    ),
    "Schedule": "How often calibration runs and how long each run lasts.",
    "Status": (
        "Whether the calibration error is inside its warning and fault "
        "limits."
    ),
    "Cal tone": (
        "A known -40 dBm test tone injected during calibration to measure "
        "the gain difference between the two channels."
    ),
    "Cal tone leak": (
        "Whether the calibration tone is still on during a measurement. "
        "It should be off; a leak corrupts the reflected signal."
    ),
    "Calibration status": (
        "The stored correction, its error, its age and the configured "
        "limits."
    ),

    # Health and confidence
    "Confidence": (
        "0-100 % health score. It combines SNR, calibration, temperature "
        "and supply, then subtracts points for active health flags."
    ),
    "Flags": (
        "Active health warnings or faults, such as high temperature, gain "
        "drift or a disabled LNA."
    ),
    "Active flags": (
        "Number of health warnings or faults currently active. Each one "
        "subtracts points from confidence."
    ),
    "Weighted base": (
        "Confidence points from the four weighted sub-scores before any "
        "flag penalties are applied."
    ),
    "Flag penalty": (
        "Points subtracted from confidence by the active health flags."
    ),
    "Worst SNR": (
        "The lower of the direct and reflected SNR. It drives the SNR part "
        "of the confidence score."
    ),
    "Correlation SNR": (
        "The reflected-channel SNR used as the signal input to the "
        "confidence score, in dB."
    ),
    "Temperature": (
        "RF-section temperature sub-score. It is best at 25 C and falls "
        "toward zero near the 60 C warning limit."
    ),
    "Score": "Sub-score from 0 to 1 for this confidence term.",
    "Weight": "How much this term contributes to the overall confidence.",
    "Points": "Weighted points this term contributes to the confidence base.",
    "Term": "One input to the confidence formula.",
    "Measurement": (
        "Whether the current frame contains a fresh, valid measurement. "
        "Calibration frames hold the previous value."
    ),
    "Measurement gap": (
        "Consecutive frames with no fresh valid measurement, usually "
        "during calibration."
    ),
    "Channel": "Signal path: direct (sky-facing) or reflected (ground-facing).",
    "Quantity": "Name of the measured quantity in this row.",
    "Value": "Value reported for this row, in the units shown.",
    "Field": "Name of the field carried in the decoded payload.",
    "State": "Current digital level of the switch: 0 or 1.",
    "Meaning": "What this switch position connects.",
    "Mode expects": "Switch position expected for the current instrument mode.",
    "Time": "Simulated time at which the event occurred.",
    "Time (s)": "Simulated event time in seconds.",
    "Frame #": "Frame number counted from the start of the scenario.",
    "Level": "Event severity: info, warning or fault.",
    "Event": "One-line description of what happened.",
    "Mode": (
        "Current instrument mode: Measurement (normal), RF calibration "
        "(internal tone) or Noise reference (terminated inputs)."
    ),
    "Supply": (
        "Board 5 V rail measured by the INA219 monitor. The acceptable "
        "range is 4.5-5.5 V."
    ),
    "Board current": (
        "Total current drawn by the board, in milliamps. The limit is "
        "150 mA."
    ),
    "Current": "Board current draw in milliamps; the limit is 150 mA.",
    "RF temp": (
        "Temperature of the RF section from the TMP117 sensor. The warning "
        "limit is 60 C."
    ),
    "RF temperature": (
        "Temperature of the RF section from the TMP117 sensor. The warning "
        "limit is 60 C."
    ),

    # Telemetry and data
    "Packet": (
        "A framed block of bytes with a sync word, header, payload and CRC."
    ),
    "Packet overview": (
        "Size and integrity of the host and MCU packets in the current "
        "frame."
    ),
    "Host packet": (
        "Packet built by the host and sent to the MCU. OK means its CRC "
        "check passed."
    ),
    "MCU packet": (
        "Packet built by the board firmware. OK means its CRC check passed."
    ),
    "Host frame": "Total encoded host-packet size in bytes.",
    "MCU frame": "Total encoded MCU-packet size in bytes.",
    "Overhead": (
        "Fixed sync, header and CRC bytes added to each packet, excluding "
        "the payload."
    ),
    "Type": "Packet type identifier on the wire.",
    "Header": "Fixed packet-header size in bytes.",
    "Payload": "Field data carried inside the packet, in bytes.",
    "Frame": "Total encoded packet size in bytes.",
    "CRC": (
        "Cyclic redundancy check: a checksum that detects corrupted "
        "packets. OK/PASS means the bytes arrived intact."
    ),
    "CRC errors": (
        "Total host-packet CRC failures since the session started."
    ),
    "Host CRC": "Result of the host-packet CRC check. PASS = intact packet.",
    "Bit": "Bit mask for this flag inside the channel-flags byte.",
    "Direct LNA disabled": (
        "Channel-flag bit 0x01: set when the direct-channel LNA is "
        "switched off."
    ),
    "Reflected LNA disabled": (
        "Channel-flag bit 0x02: set when the reflected-channel LNA is "
        "switched off."
    ),
    "Set": "Whether the flag bit is currently 1 (set) or 0 (clear).",
    "Flag": "One status bit decoded from the MCU channel-flags byte.",
    "Channel flags": "Packed status bits from the MCU channel monitor.",
    "Events logged": "Number of entries in the session event log.",
    "Baseline R_raw": "Raw reflectivity at the baseline reference point.",
    "Raw change": "Change in raw reflectivity since the baseline.",
    "Baseline R_corrected": (
        "Corrected reflectivity at the baseline reference point."
    ),
    "Corrected change": (
        "Change in corrected reflectivity since the baseline. This is the "
        "surface-change evidence."
    ),
    "Baseline window": (
        "Number of valid frames used to build the starting reference."
    ),
    "Direct": "The sky-facing channel that receives the direct GPS signal.",
    "Reflected": "The ground-facing channel that receives the reflected signal.",
    "Host": "The host computer packet direction.",
    "MCU": (
        "Microcontroller unit: the board firmware that measures the RF "
        "hardware and builds the MCU packet."
    ),
}

# Definitions shown in the Telemetry/About glossary.  Labels are resolved
# against TERM_TIPS so the wording stays identical to the tooltips.
GLOSSARY_GROUPS: list[tuple[str, list[str]]] = [
    (
        "Signal & units",
        ["dB", "dBm", "SNR", "chips", "RCI", "R_raw", "R_corrected", "Baseline"],
    ),
    (
        "RF chain",
        ["RF", "LNA", "SAW", "Tap", "Switch", "Detector", "ADC"],
    ),
    (
        "Health & data",
        ["Confidence", "Flags", "Calibration", "CRC", "MCU", "Packet"],
    ),
]

# Panel-header definitions, looked up automatically by ui.panel_header.
PANEL_TIPS: dict[str, str] = {
    "RF signal history": (
        "Direct and reflected SNR over the selected time window. The dotted "
        "line is the low-SNR warning limit."
    ),
    "Channel quality": (
        "Current SNR of both channels against the low-SNR and full-score "
        "limits. Longer bars are better."
    ),
    "Reflectivity / RCI": (
        "RCI over time. The shaded band is the anomaly threshold around "
        "zero; a sustained excursion means the surface changed."
    ),
    "Calibration / hardware stability": (
        "Calibration error over time with the warning and fault limits. "
        "Use it to separate hardware drift from a real surface change."
    ),
    "Diagnostics": "Live pass, warning and fault states from configured limits.",
    "Event timeline": "Newest health and scenario events first.",
    "Correlation profile": (
        "Correlation amplitude versus code delay. The two peaks mark the "
        "direct and reflected paths."
    ),
    "Channel SNR history": (
        "Direct and reflected SNR over the selected window."
    ),
    "Peak diagnostics": (
        "Single-period correlation peak, noise and delay for each channel."
    ),
    "Reflectivity budget": (
        "How raw reflectivity becomes corrected reflectivity: baseline, "
        "raw change, stored correction and corrected change."
    ),
    "Integration state": (
        "Whether this frame is a valid measurement and which reference "
        "window produced the baseline."
    ),
    "Confidence history": "The overall health score over the selected window.",
    "Confidence composition": (
        "The four weighted terms that build the confidence score, before "
        "flag penalties."
    ),
    "Classifier verdict": (
        "The diagnostic classifier's conclusion and the evidence behind it."
    ),
    "Active flags": "Health warnings and faults currently raised by the monitor.",
    "Monitor matrix": (
        "Every monitored hardware value compared with its configured limits."
    ),
    "RF chain topology": (
        "Live signal path from antenna switch through LNA and SAW filter to "
        "the detector tap."
    ),
    "RF chain budget": (
        "Typical gain and noise figure of each stage, excluding detector "
        "tap loading."
    ),
    "Switch states": "S1-S4 switch positions and what each position selects.",
    "Calibration status": (
        "The stored gain correction, calibration error, age and limits."
    ),
    "Detector and ADC": (
        "Detector input power, output voltage and the 12-bit ADC reading."
    ),
    "Calibration history": (
        "Calibration error over time with the configured warning and fault "
        "limits."
    ),
    "Detector stability": (
        "Detector output over time. The green band is the usable voltage "
        "window."
    ),
    "Recent calibration events": "Calibration runs from the event log.",
    "Packet overview": "Size and CRC status of the encoded packets.",
    "Host packet": "The packet sent from the host, shown as raw bytes.",
    "MCU packet": "The packet built by the board firmware, shown as raw bytes.",
    "Decoded host payload": "Signal values unpacked from the host packet.",
    "Decoded MCU payload": "Monitor values unpacked from the MCU packet.",
    "MCU channel flags": "Status bits decoded from the MCU channel-flags byte.",
    "Event log": "Full session event log, newest first.",
    "About & glossary": (
        "What the instrument does and plain-English definitions of every "
        "symbol and unit used in the dashboard."
    ),
}

META_TIPS: dict[str, str] = {
    "SNR": "SNR = signal-to-noise ratio.",
    "CAL ERROR": "Calibration error, in dB.",
    "FULL-CODE INTEGRATION": (
        "SNR and R_raw are integrated over the full 1023-chip code, not "
        "read from the single-period plot."
    ),
    "TYPICAL SAW": "Calculated with the typical SAW insertion loss.",
    "S1–S4": "S1-S4 are the four RF switches in the signal path.",
    "STORED CORRECTION": (
        "Values stored by the most recent calibration cycle."
    ),
    "MONITOR PATH": "The detector tap and ADC used for hardware monitoring.",
    "WEIGHTED TERMS": "Each term's weight and contribution to confidence.",
    "DECODED BITS": "One status bit per channel-flag condition.",
    "ENCODED FRAMES": "Packets exactly as they appear on the wire.",
    "HEX DUMP": "Raw bytes with hexadecimal offset addresses.",
    "SIGNAL RESULTS": "Host-side signal results carried in the payload.",
    "MONITOR RESULTS": "Board-side monitor results carried in the payload.",
    "LIVE SWITCH STATE": "Switch positions in the current frame.",
    "CURRENT FRAME": "Values from the frame currently on screen.",
    "LIVE MONITOR": "Pass, warning and fault states for the current frame.",
    "USABLE OUTPUT WINDOW": "Detector voltages where the measurement is valid.",
    "EVIDENCE": "The measurements the classifier used to reach this verdict.",
    "PLAIN ENGLISH": "Definitions written for readers new to GNSS-R.",
    "BASELINE-RELATIVE": (
        "Values are plotted relative to the calibrated baseline rather than "
        "as absolute levels."
    ),
    "±3 CHIPS · FULL-CODE INTEGRATION": (
        "The plot spans 3 chips either side of the peak. SNR and R_raw come "
        "from the full 1023-chip code, not from this single-period view."
    ),
    "MEASUREMENT": "Current measurement state and integration source.",
    "CONFIGURED LIMITS": "Thresholds stored in backend/config.py.",
}


def meta_tip(meta: str) -> str | None:
    """Resolve right-side panel metadata, including dynamic counts."""
    if meta in META_TIPS:
        return META_TIPS[meta]
    if meta.endswith(" ACTIVE"):
        return "Number of health flags currently active."
    if meta.endswith(" LOGGED") or meta.endswith(" EVENTS"):
        return "Number of events recorded in the session log."
    if meta.startswith("15 MIN"):
        return "Rolling display window used by this chart."
    return None
