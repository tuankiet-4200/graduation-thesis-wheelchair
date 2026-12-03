#ifndef M6_ENCODER_COUNT_H
#define M6_ENCODER_COUNT_H
#include <stdbool.h>
#include <stdint.h>

typedef enum {
    EC_OK, EC_ARGUMENT, EC_NOT_INITIALIZED, EC_RAW_RANGE,
    EC_HALF_RANGE, EC_POSITION_OVERFLOW
} ec_error_t;
typedef struct {
    uint32_t previous;
    int32_t delta;
    int64_t position;
    uint8_t width;
    bool initialized;
    ec_error_t error;
} encoder_count_t;

/* One main-loop owner. Reset establishes raw baseline and position=0, not a
 * mechanically calibrated zero. Errors latch until reset. width is 16 or 32.
 * Count travel between samples MUST be < 2^(width-1); exact half is rejected.
 * No modulo algorithm can detect every hidden full turn of the counter. */
ec_error_t encoder_count_reset(encoder_count_t *c, uint8_t width, uint32_t raw);
ec_error_t encoder_count_sample(encoder_count_t *c, uint32_t raw);
#endif
