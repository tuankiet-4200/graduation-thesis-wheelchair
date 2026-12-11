#ifndef WHEELCHAIR_COBS_H
#define WHEELCHAIR_COBS_H

#include "protocol.h"

/* Pure COBS, no delimiters. Empty input encodes as 01; empty encoded input is
 * invalid. General-purpose sizes; UART limits are enforced by the parser.
 * Non-overlapping buffers. NULL input is allowed only when length is 0.
 * On failure *length is 0; output can contain a partial result. */
proto_status_t proto_cobs_encode(const uint8_t *input, size_t input_length,
                                uint8_t *output, size_t capacity, size_t *length);
proto_status_t proto_cobs_decode(const uint8_t *input, size_t input_length,
                                uint8_t *output, size_t capacity, size_t *length);

#endif
