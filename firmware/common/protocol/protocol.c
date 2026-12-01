#include "protocol.h"
#include "cobs.h"

/* Callers establish field bounds before these private offset operations. */
static uint64_t read_le(const uint8_t *data, size_t bytes)
{
    uint64_t value = 0;
    for (size_t i = 0; i < bytes; ++i)
        value |= (uint64_t)data[i] << (8u * i);
    return value;
}

static void write_le(uint8_t *data, uint64_t value, size_t bytes)
{
    for (size_t i = 0; i < bytes; ++i)
        data[i] = (uint8_t)(value >> (8u * i));
}

static size_t payload_length(uint8_t type)
{
    switch (type) {
    case PROTO_GRANT: return 9;
    case PROTO_REPORT: return 10;
    case PROTO_STOP_REQUEST: return 0;
    case PROTO_BRIDGE_HELLO: return 8;
    case PROTO_GESTURE_OBSERVATION: return 16;
    default: return PROTO_PAYLOAD_MAX + 1u;
    }
}

proto_status_t proto_crc16(const uint8_t *data, size_t length, uint16_t *crc)
{
    uint16_t value = UINT16_C(0xffff);
    if (crc == NULL || (data == NULL && length != 0)) return PROTO_ERR_ARGUMENT;
    for (size_t i = 0; i < length; ++i) {
        value ^= (uint16_t)((uint16_t)data[i] << 8);
        for (unsigned bit = 0; bit < 8; ++bit)
            value = (uint16_t)((uint32_t)value << 1) ^
                    ((value & UINT16_C(0x8000)) != 0 ? UINT16_C(0x1021) : 0u);
    }
    *crc = value;
    return PROTO_OK;
}

proto_status_t proto_packet_validate(const proto_packet_t *p)
{
    if (p == NULL) return PROTO_ERR_ARGUMENT;
    if (p->version != PROTO_VERSION) return PROTO_ERR_VERSION;
    switch (p->type) {
    case PROTO_GRANT:
        if (p->source != PROTO_STM32) return PROTO_ERR_SOURCE;
        if (p->epoch == 0 || p->body.grant.phase > PROTO_RUN ||
            p->body.grant.bridge_boot_id == 0) return PROTO_ERR_SCHEMA;
        break;
    case PROTO_REPORT:
        if (p->source != PROTO_GESTURE) return PROTO_ERR_SOURCE;
        if (p->epoch == 0 || p->body.report.tx_boot_id == 0)
            return PROTO_ERR_SCHEMA;
        if (p->body.report.command_id == PROTO_STOP) {
            if (p->body.report.flags != 0 && p->body.report.flags != PROTO_ARM_EDGE)
                return PROTO_ERR_SCHEMA;
        } else if (p->body.report.command_id > PROTO_RIGHT ||
                   p->body.report.flags != PROTO_ENABLE_HELD) {
            return PROTO_ERR_SCHEMA;
        }
        break;
    case PROTO_STOP_REQUEST:
        if (p->source != PROTO_GESTURE) return PROTO_ERR_SOURCE;
        if (p->epoch != 0 || p->seq != 0) return PROTO_ERR_SCHEMA;
        break;
    case PROTO_BRIDGE_HELLO:
        if (p->source != PROTO_BRIDGE) return PROTO_ERR_SOURCE;
        if (p->epoch != 0 || p->seq != 0 || p->body.hello.bridge_boot_id == 0)
            return PROTO_ERR_SCHEMA;
        break;
    case PROTO_GESTURE_OBSERVATION: {
        uint8_t state = p->body.observation.state;
        uint8_t flags = p->body.observation.status;
        uint16_t age = p->body.observation.sample_age_ms;
        if (p->source != PROTO_GESTURE) return PROTO_ERR_SOURCE;
        if (p->epoch != 0 || p->body.observation.hand_boot_id == 0 ||
            state > PROTO_OBS_AMBIGUOUS ||
            (flags & ~(PROTO_OBS_CALIBRATED | PROTO_OBS_READY)) != 0)
            return PROTO_ERR_SCHEMA;
        if ((flags & PROTO_OBS_CALIBRATED) == 0 &&
            (state != PROTO_OBS_INVALID || (flags & PROTO_OBS_READY) != 0))
            return PROTO_ERR_SCHEMA;
        if (state >= PROTO_OBS_FORWARD && state <= PROTO_OBS_RIGHT &&
            flags != (PROTO_OBS_CALIBRATED | PROTO_OBS_READY))
            return PROTO_ERR_SCHEMA;
        if ((state == PROTO_OBS_INVALID || state == PROTO_OBS_AMBIGUOUS) &&
            (flags & PROTO_OBS_READY) != 0)
            return PROTO_ERR_SCHEMA;
        if (age == PROTO_OBS_NO_SAMPLE_AGE) {
            if (state != PROTO_OBS_INVALID || p->body.observation.sample_ms != 0)
                return PROTO_ERR_SCHEMA;
        } else if (age >= PROTO_OBS_SAMPLE_AGE_LIMIT_MS) return PROTO_ERR_SCHEMA;
        break;
    }
    default: return PROTO_ERR_TYPE;
    }
    return PROTO_OK;
}

proto_status_t proto_validate_ingress(const proto_packet_t *p, proto_ingress_t ingress)
{
    proto_status_t status = proto_packet_validate(p);
    if (status != PROTO_OK) return status;
    switch (ingress) {
    case PROTO_HAND_FROM_BRIDGE_RF:
    case PROTO_BRIDGE_FROM_STM32_UART:
        return p->type == PROTO_GRANT ? PROTO_OK : PROTO_ERR_INGRESS;
    case PROTO_BRIDGE_FROM_HAND_RF:
        return (p->type == PROTO_REPORT || p->type == PROTO_STOP_REQUEST)
               ? PROTO_OK : PROTO_ERR_INGRESS;
    case PROTO_STM32_FROM_BRIDGE_UART:
        /* Keep the legacy control allowlist when the generic codec grows. */
        return (p->type == PROTO_REPORT || p->type == PROTO_STOP_REQUEST ||
                p->type == PROTO_BRIDGE_HELLO) ? PROTO_OK : PROTO_ERR_INGRESS;
    default: return PROTO_ERR_ARGUMENT;
    }
}

proto_status_t proto_raw_encode(const proto_packet_t *p, uint8_t *output,
                               size_t capacity, size_t *length)
{
    size_t payload;
    uint16_t crc;
    proto_status_t status;
    if (length == NULL) return PROTO_ERR_ARGUMENT;
    *length = 0;
    if (output == NULL) return PROTO_ERR_ARGUMENT;
    status = proto_packet_validate(p);
    if (status != PROTO_OK) return status;
    payload = payload_length(p->type);
    if (capacity < PROTO_RAW_MIN + payload) return PROTO_ERR_CAPACITY;
    output[0] = p->version;
    output[1] = p->type;
    output[2] = p->source;
    output[3] = (uint8_t)payload;
    write_le(output + 4, p->epoch, 8);
    write_le(output + 12, p->seq, 4);
    switch (p->type) {
    case PROTO_GRANT:
        output[16] = p->body.grant.phase;
        write_le(output + 17, p->body.grant.bridge_boot_id, 8);
        break;
    case PROTO_REPORT:
        write_le(output + 16, p->body.report.tx_boot_id, 8);
        output[24] = p->body.report.command_id;
        output[25] = p->body.report.flags;
        break;
    case PROTO_BRIDGE_HELLO:
        write_le(output + 16, p->body.hello.bridge_boot_id, 8);
        break;
    case PROTO_GESTURE_OBSERVATION:
        write_le(output + 16, p->body.observation.hand_boot_id, 8);
        write_le(output + 24, p->body.observation.sample_ms, 4);
        output[28] = p->body.observation.state;
        output[29] = p->body.observation.status;
        write_le(output + 30, p->body.observation.sample_age_ms, 2);
        break;
    default: break; /* STOP_REQUEST has no payload. */
    }
    (void)proto_crc16(output, PROTO_HEADER_SIZE + payload, &crc);
    write_le(output + PROTO_HEADER_SIZE + payload, crc, 2);
    *length = PROTO_RAW_MIN + payload;
    return PROTO_OK;
}

proto_status_t proto_raw_decode(const uint8_t *raw, size_t length, proto_packet_t *p)
{
    proto_packet_t decoded = {0};
    size_t payload;
    uint16_t crc;
    proto_status_t status;
    if (raw == NULL || p == NULL) return PROTO_ERR_ARGUMENT;
    if (length < PROTO_RAW_MIN || length > PROTO_RAW_MAX) return PROTO_ERR_LENGTH;
    payload = raw[3];
    if (payload > PROTO_PAYLOAD_MAX || length != PROTO_RAW_MIN + payload)
        return PROTO_ERR_LENGTH;
    (void)proto_crc16(raw, length - 2u, &crc);
    if (read_le(raw + length - 2u, 2) != crc) return PROTO_ERR_CRC;
    decoded.version = raw[0];
    decoded.type = raw[1];
    decoded.source = raw[2];
    if (decoded.version != PROTO_VERSION) return PROTO_ERR_VERSION;
    if (payload_length(decoded.type) > PROTO_PAYLOAD_MAX) return PROTO_ERR_TYPE;
    if (payload != payload_length(decoded.type)) return PROTO_ERR_LENGTH;
    decoded.epoch = read_le(raw + 4, 8);
    decoded.seq = (uint32_t)read_le(raw + 12, 4);
    switch (decoded.type) {
    case PROTO_GRANT:
        decoded.body.grant.phase = raw[16];
        decoded.body.grant.bridge_boot_id = read_le(raw + 17, 8);
        break;
    case PROTO_REPORT:
        decoded.body.report.tx_boot_id = read_le(raw + 16, 8);
        decoded.body.report.command_id = raw[24];
        decoded.body.report.flags = raw[25];
        break;
    case PROTO_BRIDGE_HELLO:
        decoded.body.hello.bridge_boot_id = read_le(raw + 16, 8);
        break;
    case PROTO_GESTURE_OBSERVATION:
        decoded.body.observation.hand_boot_id = read_le(raw + 16, 8);
        decoded.body.observation.sample_ms = (uint32_t)read_le(raw + 24, 4);
        decoded.body.observation.state = raw[28];
        decoded.body.observation.status = raw[29];
        decoded.body.observation.sample_age_ms = (uint16_t)read_le(raw + 30, 2);
        break;
    default: break;
    }
    status = proto_packet_validate(&decoded);
    if (status == PROTO_OK) *p = decoded;
    return status;
}

proto_status_t proto_uart_encode(const proto_packet_t *p, uint8_t *output,
                                size_t capacity, size_t *length)
{
    uint8_t raw[PROTO_RAW_MAX];
    size_t raw_length, encoded_length;
    proto_status_t status;
    if (length == NULL) return PROTO_ERR_ARGUMENT;
    *length = 0;
    if (output == NULL) return PROTO_ERR_ARGUMENT;
    status = proto_raw_encode(p, raw, sizeof raw, &raw_length);
    if (status != PROTO_OK) return status;
    if (capacity < 3) return PROTO_ERR_CAPACITY;
    status = proto_cobs_encode(raw, raw_length, output + 1, capacity - 2u,
                               &encoded_length);
    if (status != PROTO_OK) return status;
    output[0] = 0;
    output[encoded_length + 1u] = 0;
    *length = encoded_length + 2u;
    return PROTO_OK;
}

const char *proto_status_name(proto_status_t status)
{
    switch (status) {
    case PROTO_OK: return "OK";
    case PROTO_ERR_ARGUMENT: return "ARGUMENT";
    case PROTO_ERR_LENGTH: return "LENGTH";
    case PROTO_ERR_CAPACITY: return "CAPACITY";
    case PROTO_ERR_CRC: return "CRC";
    case PROTO_ERR_VERSION: return "VERSION";
    case PROTO_ERR_TYPE: return "TYPE";
    case PROTO_ERR_SOURCE: return "SOURCE";
    case PROTO_ERR_SCHEMA: return "SCHEMA";
    case PROTO_ERR_COBS: return "COBS";
    case PROTO_ERR_INGRESS: return "INGRESS";
    case PROTO_ERR_GAP: return "GAP";
    case PROTO_ERR_OVERSIZE: return "OVERSIZE";
    case PROTO_ERR_STREAM: return "STREAM";
    default: return "UNKNOWN";
    }
}
