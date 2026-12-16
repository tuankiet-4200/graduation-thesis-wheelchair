#ifndef OBSTACLE_ACQUISITION_H
#define OBSTACLE_ACQUISITION_H
#include "obstacle_monitor.h"
/* Asynchronous bus: start returns immediately, poll returns pending/done/error.
 * Buffer belongs to this owner until terminal/cancel. One transaction globally.
 * Addresses are canonical 7-bit. cancel must synchronously retire callbacks. */
typedef enum { OA_PENDING, OA_DONE, OA_ERROR } oa_bus_result_t;
typedef struct {
    void *context;
    bool (*start)(void *,uint8_t,uint8_t,bool,uint8_t *,uint8_t);
    oa_bus_result_t (*poll)(void *);
    void (*cancel)(void *);
    void (*xshut)(void *,unsigned,bool); /* true = release, false = LOW */
} oa_bus_t;
typedef struct {
    uint32_t i2c_timeout_ms, init_timeout_ms, range_timeout_ms, cycle_ms, boot_ms;
    bool io_2v8;
} oa_config_t;
enum { OA_E_BUS=1, OA_E_I2C_TIMEOUT, OA_E_INIT_TIMEOUT, OA_E_RANGE_TIMEOUT,
       OA_E_IDENTITY, OA_E_SPADS, OA_E_CLOCK, OA_E_ID_EXHAUSTED };
typedef struct {
    uint32_t sample_id, acquired_ms, errors, last_error, last_event_ms, distance_mm;
    uint8_t address, model, revision, raw_status;
    bool initialized, valid;
} oa_sensor_t;
typedef struct {
    oa_bus_t bus; oa_config_t config; oa_sensor_t sensor[2];
    uint32_t last_now, deadline_start, transaction_at, poll_at, boot_at, range_at, cycle_at;
    uint16_t pc;
    uint8_t side, init_side, phase, stop_variable[2], scratch[32], data[12], spad_count;
    bool configured, busy, waiting, aperture, have_poll, init_failed;
} oa_t;
/* Host-tested default timing is an engineering candidate, not physical WCET. */
void oa_defaults(oa_config_t *c);
bool oa_init(oa_t *a,const oa_bus_t *bus,const oa_config_t *c,uint32_t now);
/* Fixed work per call, at most one bus start/poll; emits at most one event.
 * During startup holds the other default-address sensor down until reassignment.
 * Runtime transient errors are re-probed on the next bounded cycle, no reset,
 * no init/address retry loop. Successful fresh results recover monitoring. */
bool oa_step(oa_t *a,uint32_t now,om_event_t *event);
/* Explicit off-state re-enumeration only; never a consequence of a read error. */
bool oa_reinitialize(oa_t *a,bool qualified_off,uint32_t now);
#endif
