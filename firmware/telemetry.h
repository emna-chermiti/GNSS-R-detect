/*
 * telemetry.h - packed wire structs shared with backend/protocol.py.
 *
 * All multi-byte fields are little-endian. The CRC is CRC-16/CCITT-FALSE
 * (poly 0x1021, init 0xFFFF) over version, type, length and payload.
 */
#ifndef TELEMETRY_H
#define TELEMETRY_H

#include <stdint.h>

#define TELEMETRY_SYNC_0 0xA5u
#define TELEMETRY_SYNC_1 0x5Au
#define TELEMETRY_VERSION 1u

#define TELEMETRY_TYPE_HOST 0x01u
#define TELEMETRY_TYPE_MCU  0x02u

#define TELEMETRY_CRC_POLY 0x1021u
#define TELEMETRY_CRC_INIT 0xFFFFu

/* channel_flags bits */
#define TELEMETRY_CHANNEL_LNA_DIRECT_DISABLED    (1u << 0)
#define TELEMETRY_CHANNEL_LNA_REFLECTED_DISABLED (1u << 1)
#define TELEMETRY_CHANNEL_CAL_TONE_LEAK          (1u << 2)

/* mode field values (S1-S3 truth table lives in backend/config.py) */
#define TELEMETRY_MODE_MEASUREMENT    0u
#define TELEMETRY_MODE_RF_CALIBRATION 1u
#define TELEMETRY_MODE_NOISE_REFERENCE 2u

typedef struct __attribute__((packed)) {
    uint8_t  sync[2];   /* 0xA5, 0x5A */
    uint8_t  version;
    uint8_t  type;
    uint16_t length;    /* payload length in bytes */
} telemetry_header_t;

/* Type 0x01: host-supplied signal-processing results. 20 bytes. */
typedef struct __attribute__((packed)) {
    float direct_power_dbm;
    float reflected_power_dbm;
    float noise_floor_dbm;
    float correlation_peak;
    float correlation_noise;
} telemetry_host_payload_t;

/* Type 0x02: MCU-computed monitoring results. 17 bytes. */
typedef struct __attribute__((packed)) {
    float    rf_temperature_c;
    float    calibration_error_db;
    uint8_t  channel_flags;
    uint8_t  mode;
    uint8_t  switch_state;  /* bit0=S1, bit1=S2, bit2=S3, bit3=S4 */
    uint16_t adc_counts;
    uint16_t supply_mv;
    uint16_t current_ma;
} telemetry_mcu_payload_t;

/* CRC-16/CCITT-FALSE over version..payload; implemented by the MCU. */
uint16_t telemetry_crc16(const uint8_t *data, uint16_t length);

#endif /* TELEMETRY_H */
