#include "mock_sensor.h"

void mock_sensor_sample(mock_sensor_t *m, sm_measurement_t sample)
{ *m = (mock_sensor_t){.sample = sample, .pending = true}; }
void mock_sensor_error(mock_sensor_t *m, uint32_t error)
{ *m = (mock_sensor_t){.error = error, .pending = true, .failed = true}; }
sm_status_t mock_sensor_poll(mock_sensor_t *m, sm_t *validator, uint32_t now)
{
    if (!m->pending) {
        sm_result_t unused;
        return sm_get(validator, now, &unused);
    }
    m->pending = false;
    return m->failed ? sm_read_error(validator, m->error, now) : sm_update(validator, &m->sample, now);
}
