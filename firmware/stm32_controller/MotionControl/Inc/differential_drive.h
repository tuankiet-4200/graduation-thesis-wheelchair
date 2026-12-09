#ifndef DIFFERENTIAL_DRIVE_H
#define DIFFERENTIAL_DRIVE_H
#include <stdbool.h>
#include <stdint.h>
#define DD_PI 3.14159265358979323846264338327950288
/* SI geometry; no default track or claim of calibration. */
typedef struct {
    double diameter_right_m, diameter_left_m, track_m;
    uint32_t cpr_right, cpr_left;
} dd_geometry_t;
typedef enum {
    MOTION_INTENT_STOP, MOTION_INTENT_FORWARD, MOTION_INTENT_BACKWARD,
    MOTION_INTENT_TURN_LEFT, MOTION_INTENT_TURN_RIGHT
} motion_intent_t;
typedef struct {
    float right_rpm, left_rpm;
    bool limited; /* Common-ratio limiting, never independent wheel clipping. */
} dd_targets_t;
bool dd_geometry_valid(const dd_geometry_t *g);
/* +x forward, +omega CCW/left. max_rpm limits both wheels proportionally.
 * Reject nonfinite/overflow/underflow; output cleared on every rejection.
 * Targets are mathematical references, NOT permission to move. */
bool dd_from_twist(const dd_geometry_t *g, double v_mps, double omega_radps,
                   float max_rpm, dd_targets_t *out);
bool dd_demo_targets(const dd_geometry_t *g, motion_intent_t intent,
                     float nominal_rpm, dd_targets_t *out);
#endif
