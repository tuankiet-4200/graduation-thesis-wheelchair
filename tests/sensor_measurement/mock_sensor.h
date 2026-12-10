#ifndef MOCK_SENSOR_H
#define MOCK_SENSOR_H
#include "sensor_measurement.h"

/* Host-only, one pending event, caller chooses all synthetic values and time.
 * No event means no acquisition: poll merely ages the validator. */
typedef struct {
    sm_measurement_t sample;
    uint32_t error;
    bool pending, failed;
} mock_sensor_t;
void mock_sensor_sample(mock_sensor_t *m, sm_measurement_t sample);
void mock_sensor_error(mock_sensor_t *m, uint32_t error);
sm_status_t mock_sensor_poll(mock_sensor_t *m, sm_t *validator, uint32_t now);
#endif
