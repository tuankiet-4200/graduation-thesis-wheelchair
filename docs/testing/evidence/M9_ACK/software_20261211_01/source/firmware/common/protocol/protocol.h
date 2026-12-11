#ifndef WHEELCHAIR_PROTOCOL_H
#define WHEELCHAIR_PROTOCOL_H

#include <stddef.h>
#include <stdint.h>

#define PROTO_VERSION 1u
#define PROTO_PAYLOAD_MAX 16u
#define PROTO_HEADER_SIZE 16u
#define PROTO_RAW_MIN 18u
#define PROTO_RAW_MAX 34u
#define PROTO_ENCODED_MAX 35u
#define PROTO_UART_MAX 37u

typedef enum {
    PROTO_OK = 0,
    PROTO_ERR_ARGUMENT,
    PROTO_ERR_LENGTH,
    PROTO_ERR_CAPACITY,
    PROTO_ERR_CRC,
    PROTO_ERR_VERSION,
    PROTO_ERR_TYPE,
    PROTO_ERR_SOURCE,
    PROTO_ERR_SCHEMA,
    PROTO_ERR_COBS,
    PROTO_ERR_INGRESS,
    PROTO_ERR_GAP,
    PROTO_ERR_OVERSIZE,
    PROTO_ERR_STREAM
} proto_status_t;

enum {
    PROTO_GRANT = 0x01,
    PROTO_REPORT = 0x02,
    PROTO_STOP_REQUEST = 0x03,
    PROTO_BRIDGE_HELLO = 0x04,
    PROTO_GESTURE_OBSERVATION = 0x05
};
enum { PROTO_GESTURE = 1, PROTO_BRIDGE = 2, PROTO_STM32 = 3 };
enum { PROTO_PROBE = 0, PROTO_ARM_GATE = 1, PROTO_RUN = 2 };
enum {
    PROTO_STOP = 0,
    PROTO_FORWARD = 1,
    PROTO_REVERSE = 2,
    PROTO_LEFT = 3,
    PROTO_RIGHT = 4
};
enum { PROTO_ENABLE_HELD = 1, PROTO_ARM_EDGE = 2 };

/* Observation wire values, NOT command IDs or classifier enums. Never cast
 * gesture/control enums into these values; map explicitly at integration. */
enum {
    PROTO_OBS_INVALID = 0, PROTO_OBS_NEUTRAL = 1,
    PROTO_OBS_FORWARD = 2, PROTO_OBS_BACKWARD = 3,
    PROTO_OBS_LEFT = 4, PROTO_OBS_RIGHT = 5, PROTO_OBS_AMBIGUOUS = 6
};
/* Quality flags only. No relationship to ENABLE_HELD/ARM_EDGE authorization. */
enum { PROTO_OBS_CALIBRATED = 1, PROTO_OBS_READY = 2 };
#define PROTO_OBS_NO_SAMPLE_AGE UINT16_C(0xffff)
#define PROTO_OBS_SAMPLE_AGE_LIMIT_MS UINT16_C(100)

/* Application values, NOT a wire representation. Padding is never transmitted. */
typedef struct {
    uint8_t version;
    uint8_t type;
    uint8_t source;
    uint64_t epoch;
    uint32_t seq; /* GRANT/REPORT token, or independent observation_seq by type. */
    union {
        struct { uint8_t phase; uint64_t bridge_boot_id; } grant;
        struct { uint64_t tx_boot_id; uint8_t command_id; uint8_t flags; } report;
        struct { uint64_t bridge_boot_id; } hello;
        struct {
            uint64_t hand_boot_id;
            uint32_t sample_ms;
            uint8_t state, status;
            uint16_t sample_age_ms;
        } observation; /* epoch=0, payload=16; never consumed by control ingress. */
    } body;
} proto_packet_t;

typedef enum {
    PROTO_HAND_FROM_BRIDGE_RF,
    PROTO_BRIDGE_FROM_STM32_UART,
    PROTO_BRIDGE_FROM_HAND_RF,
    PROTO_STM32_FROM_BRIDGE_UART
} proto_ingress_t;

/* NULL data is permitted only for length 0. All buffers must be non-overlapping.
 * On failure, output lengths are 0; decoded packets remain unchanged.
 * Output byte buffers may be partially written unless documented otherwise. */
proto_status_t proto_crc16(const uint8_t *data, size_t length, uint16_t *crc);
proto_status_t proto_packet_validate(const proto_packet_t *packet);
proto_status_t proto_validate_ingress(const proto_packet_t *packet,
                                      proto_ingress_t ingress);
proto_status_t proto_raw_encode(const proto_packet_t *packet, uint8_t *output,
                               size_t capacity, size_t *length);
proto_status_t proto_raw_decode(const uint8_t *raw, size_t length,
                               proto_packet_t *packet);
proto_status_t proto_uart_encode(const proto_packet_t *packet, uint8_t *output,
                                size_t capacity, size_t *length);
const char *proto_status_name(proto_status_t status);

#endif
