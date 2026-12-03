#include "encoder_count.h"
#include <limits.h>
#include <stddef.h>

static ec_error_t fail(encoder_count_t *c, ec_error_t error)
{
    c->delta = 0;
    c->error = error;
    return error;
}

ec_error_t encoder_count_reset(encoder_count_t *c, uint8_t width, uint32_t raw)
{
    if (c == NULL) return EC_ARGUMENT;
    *c = (encoder_count_t){0};
    if (width != 16 && width != 32) return fail(c, EC_ARGUMENT);
    c->width = width;
    if (width == 16 && raw > UINT16_MAX) return fail(c, EC_RAW_RANGE);
    c->previous = raw;
    c->initialized = true;
    return EC_OK;
}

ec_error_t encoder_count_sample(encoder_count_t *c, uint32_t raw)
{
    if (c == NULL) return EC_ARGUMENT;
    if (c->error != EC_OK) return c->error;
    if (!c->initialized) return fail(c, EC_NOT_INITIALIZED);
    if (c->width != 16 && c->width != 32) return fail(c, EC_ARGUMENT);
    if (c->width == 16 && raw > UINT16_MAX) return fail(c, EC_RAW_RANGE);
    const uint64_t modulus = UINT64_C(1) << c->width;
    const uint64_t difference = ((uint64_t)raw + modulus - c->previous) % modulus;
    const uint64_t half = modulus / 2u;
    if (difference == half) return fail(c, EC_HALF_RANGE);
    /* Every cast below is within its destination's representable range. */
    const int64_t delta = difference < half ? (int64_t)difference :
                          (int64_t)difference - (int64_t)modulus;
    if ((delta > 0 && c->position > INT64_MAX - delta) ||
        (delta < 0 && c->position < INT64_MIN - delta))
        return fail(c, EC_POSITION_OVERFLOW);
    c->position += delta;
    c->delta = (int32_t)delta;
    c->previous = raw;
    return EC_OK;
}
