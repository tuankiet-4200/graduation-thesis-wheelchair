#ifndef PI_SPEED_H
#define PI_SPEED_H
#include <stdbool.h>
#include <stdint.h>

/* M7.2A software limits only, not experimentally validated control settings. */
/* Default preserves accepted20% firmware. Explicit candidates select only these
 * reviewed ceilings; this is PI saturation, not an open-loop requested duty. */
#ifndef B2_PWM_CAP_PERMILLE
#define B2_PWM_CAP_PERMILLE 200
#endif
#if B2_PWM_CAP_PERMILLE != 200 && B2_PWM_CAP_PERMILLE != 300 && B2_PWM_CAP_PERMILLE != 400 && B2_PWM_CAP_PERMILLE != 500
#error "B2 PWM cap must be200,300,400 or500 permille"
#endif
#define PI_SPEED_DUTY_CAP ((uint32_t)B2_PWM_CAP_PERMILLE)
#define PI_SPEED_MAX_DT_MS UINT32_C(100)
typedef enum {
    PI_OK, PI_UNINITIALIZED, PI_BAD_CONFIG, PI_DISABLED, PI_ENABLED,
    PI_STOPPED, PI_RESET, PI_ZERO_TARGET, PI_DIRECTION_CHANGE,
    PI_BAD_DIRECTION, PI_BAD_STATE, PI_BAD_TARGET, PI_BAD_FEEDBACK,
    PI_BAD_DT, PI_ARITHMETIC, PI_ARGUMENT
} pi_speed_reason_t;
typedef enum { PI_SAT_NONE, PI_SAT_LOWER, PI_SAT_UPPER } pi_speed_saturation_t;
typedef struct {
    float kp; /* permille/RPM, finite >=0 */
    float ki; /* permille/(RPM*s), finite >=0; no hardware default gains */
    uint32_t max_duty_permille; /* 1..PI_SPEED_DUTY_CAP */
    uint32_t max_dt_ms; /* 1..100, provisional; nominal update20ms */
} pi_speed_config_t;
typedef struct {
    float measured_rpm; /* Already vehicle-normalized, NOT raw electrical sign. */
    uint32_t valid, fresh; /* Both must equal1; caller owns clock/age checks. */
} pi_speed_feedback_t;
typedef struct {
    float target_rpm, measured_rpm, error_rpm;
    float p_permille, integral_permille, unsaturated_permille;
    int32_t signed_duty_permille, permitted_direction;
    uint32_t enabled, target_valid, feedback_usable, elapsed_ms;
    uint32_t integration_blocked, integral_limited;
    pi_speed_saturation_t saturation;
    pi_speed_reason_t reason, fault;
} pi_speed_result_t;
/* Caller-owned, serialized single-owner state. Use APIs; do not edit members.
 * Two pi_speed_t instances provide independent RIGHT/A and LEFT/B controllers.
 * No global state, HAL, scheduling, physical direction mapping or authority. */
typedef struct {
    pi_speed_config_t config;
    pi_speed_result_t result;
    bool configured;
} pi_speed_t;

bool pi_speed_init(pi_speed_t *p, const pi_speed_config_t *config);
/* Only disabled, configured, nonfaulted instances can enable. Direction is
 * normalized -1/+1. Repeated enable while enabled faults and disarms. */
pi_speed_reason_t pi_speed_enable(pi_speed_t *p, int32_t direction);
void pi_speed_stop(pi_speed_t *p);
void pi_speed_disable(pi_speed_t *p);
/* Valid config retained, fault cleared, DISABLED. Explicit enable still required.
 * Bad config needs successful init; reset never invents configuration. */
void pi_speed_reset(pi_speed_t *p);
pi_speed_reason_t pi_speed_update(pi_speed_t *p, float target_rpm,
                                const pi_speed_feedback_t *feedback, uint32_t elapsed_ms);
/* External bounded startup effort: validate/compute proportional output normally,
 * but hold the existing integral (no accumulation or output-tracking seed).
 * elapsed_ms=0 is allowed ONLY here for a same-clock proportional recomputation
 * when removing that external effort; no time/integration credit is invented.
 * Caller still owns all authority/output guards. Normal update is unchanged. */
pi_speed_reason_t pi_speed_update_hold_integral(pi_speed_t *p, float target_rpm,
                                const pi_speed_feedback_t *feedback, uint32_t elapsed_ms);
bool pi_speed_get(const pi_speed_t *p, pi_speed_result_t *out);
#endif
