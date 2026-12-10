#include "mock_sensor.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned checks, groups;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr, "FAIL %s:%d: %s\n", __func__, __LINE__, #x); exit(1); } } while (0)
#define HALF UINT32_C(0x80000000)

/* Every number below is a synthetic fixture, NOT a deployment threshold. */
static sm_t sensor;
static mock_sensor_t mock;
static void start(uint32_t timeout)
{
    sm_config_t c = {.sensor_id = 7, .stale_ms = timeout};
    CHECK(sm_init(&sensor, &c));
    mock = (mock_sensor_t){0};
}
static sm_measurement_t sample(uint32_t id, uint32_t at, uint32_t mm)
{
    return (sm_measurement_t){.sensor_id = 7, .distance_mm = mm, .sample_id = id,
        .acquired_ms = at, .status = SM_MEAS_VALID};
}
static sm_status_t feed(sm_measurement_t s, uint32_t now)
{
    mock_sensor_sample(&mock, s);
    return mock_sensor_poll(&mock, &sensor, now);
}
static sm_result_t get(uint32_t now)
{
    sm_result_t r;
    CHECK(sm_get(&sensor, now, &r) == SM_OK);
    return r;
}
static void good_unchanged(sm_result_t r, uint32_t id, uint32_t at, uint32_t mm)
{
    CHECK(r.have_good);
    CHECK(r.last_good.sensor_id == 7);
    CHECK(r.last_good.sample_id == id);
    CHECK(r.last_good.acquired_ms == at);
    CHECK(r.last_good.distance_mm == mm);
    CHECK(r.last_good.status == SM_MEAS_VALID && r.last_good.error == 0);
}

static void initial(void)
{
    ++groups;
    sensor = (sm_t){0};
    sm_result_t r;
    CHECK(sm_get(&sensor, 0, &r) == SM_NOT_INITIALIZED);
    CHECK(r.state == SM_NOT_READY && !r.configured && !r.clock_valid && !r.valid);
    CHECK(!r.have_good && !r.good_fresh && r.good_age_ms == UINT32_MAX);
    CHECK(sm_update(&sensor, NULL, 0) == SM_NOT_INITIALIZED);
    CHECK(sm_read_error(&sensor, 1, 0) == SM_NOT_INITIALIZED);
    start(10);
    r = get(100);
    CHECK(r.state == SM_NOT_READY && r.configured && r.clock_valid);
    CHECK(r.latest_event == SM_EVENT_NONE && !r.have_good && !r.valid);
    CHECK(mock_sensor_poll(&mock, &sensor, 110) == SM_OK);
    CHECK(get(110).state == SM_NOT_READY);
}

static void valid_samples(void)
{
    ++groups;
    start(10);
    CHECK(feed(sample(0, 100, 500), 100) == SM_OK);
    sm_result_t r = get(100);
    CHECK(r.state == SM_VALID && r.valid && r.good_fresh && r.good_age_ms == 0);
    CHECK(r.latest_event == SM_EVENT_VALID_SAMPLE && r.event_ms == 100 && r.error == 0);
    good_unchanged(r, 0, 100, 500);
    CHECK(feed(sample(1, 102, 400), 103) == SM_OK);
    r = get(103);
    CHECK(r.valid && r.good_age_ms == 1);
    good_unchanged(r, 1, 102, 400);
    /* A different acquisition ID can share an integer millisecond tick. */
    CHECK(feed(sample(2, 102, 0), 103) == SM_OK);
    CHECK(get(103).valid && get(103).last_good.distance_mm == 0);
    CHECK(feed(sample(3, 104, UINT32_MAX), 104) == SM_OK);
    good_unchanged(get(104), 3, 104, UINT32_MAX);
}

static void invalid_samples(void)
{
    ++groups;
    start(100);
    CHECK(feed(sample(10, 100, 700), 100) == SM_OK);
    sm_measurement_t bad = sample(11, 110, UINT32_MAX);
    bad.status = SM_MEAS_INVALID;
    bad.error = 33;
    CHECK(feed(bad, 110) == SM_INVALID_SAMPLE);
    sm_result_t r = get(110);
    CHECK(r.state == SM_INVALID && !r.valid && r.good_fresh);
    CHECK(r.error == 33 && r.latest_event == SM_EVENT_INVALID_SAMPLE && r.good_age_ms == 10);
    good_unchanged(r, 10, 100, 700);
    /* A valid replay of an invalid acquisition cannot become a good sample. */
    CHECK(feed(sample(11, 111, 900), 111) == SM_DUPLICATE);
    CHECK(get(111).state == SM_INVALID);
    CHECK(feed(sample(10, 112, 900), 112) == SM_OUT_OF_ORDER);
    CHECK(get(112).state == SM_INVALID);
    CHECK(feed(sample(12, 113, 600), 113) == SM_OK);
    r = get(113);
    CHECK(r.valid && r.error == 0 && r.good_age_ms == 0);
    good_unchanged(r, 12, 113, 600);
}

static void duplicates(void)
{
    ++groups;
    start(10);
    CHECK(feed(sample(20, 100, 50), 100) == SM_OK);
    CHECK(feed(sample(20, 109, 999), 109) == SM_DUPLICATE);
    sm_result_t r = get(109);
    CHECK(r.valid && r.good_age_ms == 9 && r.event_ms == 100);
    CHECK(r.last_submission == SM_DUPLICATE);
    good_unchanged(r, 20, 100, 50);
    CHECK(feed(sample(20, 110, 999), 110) == SM_DUPLICATE);
    r = get(110);
    CHECK(r.state == SM_STALE && !r.valid && !r.good_fresh && r.good_age_ms == 10);
    good_unchanged(r, 20, 100, 50);
    CHECK(sm_update(&sensor, &sensor.good, 111) == SM_DUPLICATE);
    CHECK(get(111).state == SM_STALE);
}

static void sequence_order(void)
{
    ++groups;
    start(100);
    CHECK(feed(sample(100, 10, 300), 10) == SM_OK);
    CHECK(feed(sample(99, 11, 999), 11) == SM_OUT_OF_ORDER);
    CHECK(feed(sample(100 + HALF, 12, 999), 12) == SM_OUT_OF_ORDER);
    good_unchanged(get(12), 100, 10, 300);
    CHECK(get(12).valid);
    CHECK(feed(sample(100 + HALF - 1u, 13, 250), 13) == SM_OK);
    CHECK(get(13).valid);
    start(100);
    CHECK(feed(sample(UINT32_MAX - 1u, 10, 300), 10) == SM_OK);
    CHECK(feed(sample(UINT32_MAX, 11, 290), 11) == SM_OK);
    CHECK(feed(sample(0, 12, 280), 12) == SM_OK);
    CHECK(feed(sample(1, 13, 270), 13) == SM_OK);
    CHECK(feed(sample(UINT32_MAX, 14, 999), 14) == SM_OUT_OF_ORDER);
    CHECK(feed(sample(1, 15, 999), 15) == SM_DUPLICATE);
    good_unchanged(get(15), 1, 13, 270);
}

static void freshness(void)
{
    ++groups;
    start(10);
    CHECK(feed(sample(1, 100, 20), 105) == SM_OK);
    CHECK(get(109).valid && get(109).good_age_ms == 9);
    CHECK(mock_sensor_poll(&mock, &sensor, 110) == SM_OK); /* No new event. */
    sm_result_t r = get(110);
    CHECK(r.state == SM_STALE && !r.valid && !r.good_fresh);
    good_unchanged(r, 1, 100, 20);
    CHECK(feed(sample(2, 110, 30), 120) == SM_STALE_SAMPLE);
    r = get(120);
    CHECK(r.latest_event == SM_EVENT_STALE_SAMPLE && r.state == SM_STALE);
    good_unchanged(r, 1, 100, 20);
    CHECK(feed(sample(2, 120, 40), 120) == SM_DUPLICATE);
    CHECK(!get(120).valid);
    CHECK(feed(sample(3, 121, 40), 121) == SM_OK);
    CHECK(get(121).valid);
    /* Receipt time is never substituted for acquisition time. */
    start(10);
    CHECK(feed(sample(1, 100, 1), 110) == SM_STALE_SAMPLE);
    r = get(110);
    CHECK(r.state == SM_NOT_READY && !r.have_good && !r.valid);
    CHECK(r.latest_event == SM_EVENT_STALE_SAMPLE);
}

static void read_errors(void)
{
    ++groups;
    start(10);
    CHECK(feed(sample(1, 100, 88), 100) == SM_OK);
    mock_sensor_error(&mock, 77);
    CHECK(mock_sensor_poll(&mock, &sensor, 101) == SM_OK);
    sm_result_t r = get(101);
    CHECK(r.state == SM_READ_ERROR && !r.valid && r.good_fresh && r.error == 77);
    CHECK(r.event_ms == 101 && r.latest_event == SM_EVENT_READ_ERROR);
    good_unchanged(r, 1, 100, 88);
    CHECK(feed(sample(1, 102, 999), 102) == SM_DUPLICATE);
    r = get(102);
    CHECK(r.state == SM_READ_ERROR && r.error == 77 && r.event_ms == 101);
    CHECK(feed(sample(0, 103, 999), 103) == SM_OUT_OF_ORDER);
    CHECK(get(103).state == SM_READ_ERROR);
    CHECK(sm_read_error(&sensor, UINT32_MAX, 110) == SM_OK);
    r = get(110);
    CHECK(!r.good_fresh && !r.valid && r.error == UINT32_MAX);
    CHECK(r.state == SM_READ_ERROR && r.good_age_ms == 10);
    good_unchanged(r, 1, 100, 88);
    CHECK(feed(sample(2, 111, 99), 111) == SM_OK);
    CHECK(get(111).valid && get(111).error == 0);
}

static void no_good_failures(void)
{
    ++groups;
    start(10);
    CHECK(sm_read_error(&sensor, 9, 0) == SM_OK);
    sm_result_t r = get(0);
    CHECK(r.state == SM_NOT_READY && r.latest_event == SM_EVENT_READ_ERROR && r.error == 9);
    sm_measurement_t bad = sample(0, 1, 1000);
    bad.status = SM_MEAS_INVALID;
    CHECK(feed(bad, 1) == SM_INVALID_SAMPLE);
    r = get(1);
    CHECK(r.state == SM_NOT_READY && r.latest_event == SM_EVENT_INVALID_SAMPLE && !r.have_good);
    CHECK(feed(sample(1, 2, 1000), 12) == SM_STALE_SAMPLE);
    CHECK(get(12).state == SM_NOT_READY);
    CHECK(feed(sample(2, 13, 1000), 13) == SM_OK);
    CHECK(get(13).valid);
}

static void timestamp_order(void)
{
    ++groups;
    start(100);
    CHECK(feed(sample(1, 100, 10), 100) == SM_OK);
    CHECK(feed(sample(2, 102, 999), 101) == SM_TIMESTAMP_ORDER); /* Future. */
    CHECK(get(101).state == SM_INPUT_ERROR && !get(101).valid);
    good_unchanged(get(101), 1, 100, 10);
    CHECK(feed(sample(2, 99, 999), 102) == SM_TIMESTAMP_ORDER);
    CHECK(feed(sample(2, 103 - HALF, 999), 103) == SM_TIMESTAMP_ORDER);
    /* Bad timestamps did not consume the new ID. */
    CHECK(feed(sample(2, 104, 20), 104) == SM_OK);
    CHECK(get(104).valid);
    start(100);
    CHECK(feed(sample(1, UINT32_MAX - 4u, 10), UINT32_MAX - 4u) == SM_OK);
    CHECK(get(0).valid && get(0).good_age_ms == 5);
    CHECK(feed(sample(2, 1, 20), 2) == SM_OK);
    CHECK(get(2).valid && get(2).good_age_ms == 1);
    CHECK(feed(sample(3, UINT32_MAX, 999), 3) == SM_TIMESTAMP_ORDER);
    good_unchanged(get(3), 2, 1, 20);
}

static void clock_faults(void)
{
    ++groups;
    start(10);
    CHECK(feed(sample(1, 100, 10), 100) == SM_OK);
    sm_result_t r;
    CHECK(sm_get(&sensor, 99, &r) == SM_BAD_TIME);
    CHECK(r.state == SM_TIME_ERROR && !r.valid && !r.clock_valid && !r.good_fresh);
    good_unchanged(r, 1, 100, 10);
    CHECK(sm_get(&sensor, 101, &r) == SM_BAD_TIME); /* Explicit reset required. */
    CHECK(feed(sample(2, 102, 20), 102) == SM_BAD_TIME);
    CHECK(sm_read_error(&sensor, 1, 103) == SM_BAD_TIME);
    CHECK(sm_init(&sensor, &sensor.config));
    CHECK(feed(sample(0, 0, 20), 0) == SM_OK);
    CHECK(sm_get(&sensor, HALF, &r) == SM_BAD_TIME);
    start(10);
    CHECK(get(100).state == SM_NOT_READY);
    CHECK(sm_get(&sensor, 99, &r) == SM_BAD_TIME);
    CHECK(r.state == SM_NOT_READY && !r.clock_valid && !r.valid);
}

static void long_outage(void)
{
    ++groups;
    start(10);
    CHECK(feed(sample(0, 0, 10), 0) == SM_OK);
    CHECK(get(HALF - 1u).state == SM_STALE);
    CHECK(get(UINT32_MAX - 1u).good_age_ms == UINT32_MAX - 1u);
    sm_result_t r = get(1); /* Full wall-clock wrap while still servicing. */
    CHECK(r.state == SM_STALE && r.good_age_ms == UINT32_MAX && !r.valid);
    CHECK(get(HALF).good_age_ms == UINT32_MAX);
    CHECK(get(UINT32_MAX).good_age_ms == UINT32_MAX);
    CHECK(get(0).state == SM_STALE); /* A second wrap cannot resurrect history. */
    good_unchanged(get(0), 0, 0, 10);
}

static void bad_arguments_and_reset(void)
{
    ++groups;
    sm_result_t r;
    CHECK(!sm_init(NULL, NULL));
    CHECK(sm_update(NULL, NULL, 0) == SM_BAD_INPUT);
    CHECK(sm_read_error(NULL, 1, 0) == SM_BAD_INPUT);
    CHECK(sm_get(NULL, 0, &r) == SM_BAD_INPUT && !r.valid && r.state == SM_NOT_READY);
    CHECK(sm_get(NULL, 0, NULL) == SM_BAD_INPUT);
    CHECK(!sm_init(&sensor, NULL));
    CHECK(sm_get(&sensor, 0, &r) == SM_BAD_CONFIG && !r.configured);
    const uint32_t bad_timeout[] = {0, HALF, UINT32_MAX};
    for (unsigned i = 0; i < sizeof bad_timeout / sizeof bad_timeout[0]; ++i) {
        sm_config_t c = {.sensor_id = 7, .stale_ms = bad_timeout[i]};
        CHECK(!sm_init(&sensor, &c));
        CHECK(sm_get(&sensor, 0, &r) == SM_BAD_CONFIG && !r.valid && !r.have_good);
    }
    start(100);
    CHECK(feed(sample(1, 10, 40), 10) == SM_OK);
    CHECK(sm_get(&sensor, 11, NULL) == SM_BAD_INPUT);
    CHECK(get(10).valid); /* NULL out did not move the clock. */
    CHECK(sm_update(&sensor, NULL, 11) == SM_BAD_INPUT);
    CHECK(get(11).state == SM_INPUT_ERROR && !get(11).valid);
    CHECK(feed(sample(2, 12, 40), 12) == SM_OK);
    CHECK(sm_read_error(&sensor, 0, 13) == SM_BAD_INPUT);
    CHECK(get(13).state == SM_INPUT_ERROR);
    CHECK(sm_init(&sensor, &sensor.config));
    CHECK(get(0).state == SM_NOT_READY && !get(0).have_good);
    CHECK(feed(sample(0, 1, 40), 1) == SM_OK); /* Intentional stream restart. */
    for (unsigned kind = 0; kind < 4; ++kind) {
        sm_measurement_t bad = sample(1, 2, 999);
        if (kind == 0) bad.sensor_id = 8;
        if (kind == 1) bad.status = SM_MEAS_UNKNOWN;
        if (kind == 2) bad.status = (sm_measurement_status_t)-1;
        if (kind == 3) bad.error = 1;
        CHECK(feed(bad, 2) == SM_BAD_INPUT);
        r = get(2);
        CHECK(!r.valid && r.state == SM_INPUT_ERROR);
        good_unchanged(r, 0, 1, 40);
    }
    CHECK(feed(sample(1, 2, 50), 2) == SM_OK);
    CHECK(get(2).valid);
}

static void independent_sensors(void)
{
    ++groups;
    sm_t a, b;
    sm_config_t ca = {.sensor_id = 0, .stale_ms = 10};
    sm_config_t cb = {.sensor_id = UINT8_MAX, .stale_ms = 20};
    CHECK(sm_init(&a, &ca) && sm_init(&b, &cb));
    sm_measurement_t s = sample(0, 0, 123);
    s.sensor_id = 0;
    CHECK(sm_update(&a, &s, 0) == SM_OK);
    s.sensor_id = UINT8_MAX;
    s.distance_mm = 456;
    CHECK(sm_update(&b, &s, 0) == SM_OK);
    CHECK(sm_read_error(&a, 22, 1) == SM_OK);
    sm_result_t ra, rb;
    CHECK(sm_get(&a, 10, &ra) == SM_OK && sm_get(&b, 10, &rb) == SM_OK);
    CHECK(!ra.valid && !ra.good_fresh && ra.error == 22);
    CHECK(rb.valid && rb.last_good.distance_mm == 456 && rb.good_age_ms == 10);
    CHECK(sm_get(&b, 20, &rb) == SM_OK && rb.state == SM_STALE);
}

static void boundary_sweeps(void)
{
    ++groups;
    const uint32_t origins[] = {0, 1, HALF - 10u, UINT32_MAX - 10u, UINT32_MAX};
    const uint32_t timeouts[] = {1, 2, 17, HALF - 1u};
    for (unsigned i = 0; i < sizeof origins / sizeof origins[0]; ++i) {
        for (unsigned j = 0; j < sizeof timeouts / sizeof timeouts[0]; ++j) {
            start(timeouts[j]);
            CHECK(feed(sample(UINT32_MAX, origins[i], 123), origins[i]) == SM_OK);
            sm_result_t r = get(origins[i] + timeouts[j] - 1u);
            CHECK(r.valid && r.good_age_ms == timeouts[j] - 1u);
            r = get(origins[i] + timeouts[j]);
            CHECK(!r.valid && r.state == SM_STALE && r.good_age_ms == timeouts[j]);
            CHECK(feed(sample(0, origins[i] + timeouts[j], 456), origins[i] + timeouts[j]) == SM_OK);
            r = get(origins[i] + timeouts[j]);
            CHECK(r.valid && r.last_good.sample_id == 0 && r.good_age_ms == 0);
        }
    }
}

int main(void)
{
    initial(); valid_samples(); invalid_samples(); duplicates(); sequence_order();
    freshness(); read_errors(); no_good_failures(); timestamp_order(); clock_faults();
    long_outage(); bad_arguments_and_reset(); independent_sensors(); boundary_sweeps();
    printf("PASS sensor_measurement: %u groups / %u checks (synthetic host data only)\n", groups, checks);
    return 0;
}
