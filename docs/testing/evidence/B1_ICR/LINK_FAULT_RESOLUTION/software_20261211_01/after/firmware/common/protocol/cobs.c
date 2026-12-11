#include "cobs.h"

proto_status_t proto_cobs_encode(const uint8_t *input, size_t input_length,
                                uint8_t *output, size_t capacity, size_t *length)
{
    size_t read = 0, write = 1, code_index = 0;
    uint8_t code = 1;
    if (length == NULL) return PROTO_ERR_ARGUMENT;
    *length = 0;
    if ((input == NULL && input_length != 0) || output == NULL)
        return PROTO_ERR_ARGUMENT;
    if (capacity == 0) return PROTO_ERR_CAPACITY;

    while (read < input_length) {
        if (input[read] == 0) {
            output[code_index] = code;
            if (write == capacity) return PROTO_ERR_CAPACITY;
            code_index = write++;
            code = 1;
        } else {
            if (write == capacity) return PROTO_ERR_CAPACITY;
            output[write++] = input[read];
            ++code;
            if (code == 0xff) {
                output[code_index] = code;
                if (write == capacity) return PROTO_ERR_CAPACITY;
                code_index = write++;
                code = 1;
            }
        }
        ++read;
    }
    output[code_index] = code;
    *length = write;
    return PROTO_OK;
}

proto_status_t proto_cobs_decode(const uint8_t *input, size_t input_length,
                                uint8_t *output, size_t capacity, size_t *length)
{
    size_t read = 0, write = 0;
    if (length == NULL) return PROTO_ERR_ARGUMENT;
    *length = 0;
    if ((input == NULL && input_length != 0) || output == NULL)
        return PROTO_ERR_ARGUMENT;
    if (input_length == 0) return PROTO_ERR_COBS;

    while (read < input_length) {
        const uint8_t code = input[read++];
        size_t count;
        if (code == 0) return PROTO_ERR_COBS;
        count = (size_t)code - 1u;
        if (count > input_length - read) return PROTO_ERR_COBS;
        if (count > capacity - write) return PROTO_ERR_CAPACITY;
        for (size_t i = 0; i < count; ++i) {
            if (input[read] == 0) return PROTO_ERR_COBS;
            output[write++] = input[read++];
        }
        if (code != 0xff && read < input_length) {
            if (write == capacity) return PROTO_ERR_CAPACITY;
            output[write++] = 0;
        }
    }
    *length = write;
    return PROTO_OK;
}
