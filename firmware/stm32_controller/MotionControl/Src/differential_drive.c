#include "differential_drive.h"
#include <math.h>
#include <stddef.h>

bool dd_geometry_valid(const dd_geometry_t *g)
{
    if (g == NULL || g->cpr_right == 0 || g->cpr_left == 0 ||
        !isfinite(g->diameter_right_m) || g->diameter_right_m <= 0.0 ||
        !isfinite(g->diameter_left_m) || g->diameter_left_m <= 0.0 ||
        !isfinite(g->track_m) || g->track_m <= 0.0) return false;
    double r = DD_PI * g->diameter_right_m, l = DD_PI * g->diameter_left_m;
    double inv = 1.0 / g->track_m;
    double kr = r / (double)g->cpr_right, kl = l / (double)g->cpr_left;
    return isfinite(r) && isfinite(l) && isfinite(inv) && inv > 0.0 &&
        isfinite(kr) && isfinite(kl) && kr > 0.0 && kl > 0.0;
}
bool dd_from_twist(const dd_geometry_t *g, double v, double omega,
                   float max_rpm, dd_targets_t *out)
{
    if (out == NULL) return false;
    *out = (dd_targets_t){0};
    if (!dd_geometry_valid(g) || !isfinite(v) || !isfinite(omega) ||
        !isfinite(max_rpm) || max_rpm <= 0.0f) return false;
    double turn = omega * (g->track_m * 0.5);
    double vr = v + turn, vl = v - turn;
    if (!isfinite(turn) || !isfinite(vr) || !isfinite(vl) ||
        (omega != 0.0 && turn == 0.0)) return false;
    double r = (vr / (DD_PI * g->diameter_right_m)) * 60.0;
    double l = (vl / (DD_PI * g->diameter_left_m)) * 60.0;
    if (!isfinite(r) || !isfinite(l) || (vr != 0.0 && r == 0.0) ||
        (vl != 0.0 && l == 0.0)) return false;
    bool nonzero_r = r != 0.0, nonzero_l = l != 0.0;
    double peak = fmax(fabs(r),fabs(l));
    bool limited = peak > (double)max_rpm;
    if (limited) { double scale = (double)max_rpm / peak; r *= scale; l *= scale; }
    /* Bounded by a finite float max before conversions. */
    if ((nonzero_r && r == 0.0) || (nonzero_l && l == 0.0)) return false;
    float rf = (float)r, lf = (float)l;
    if (!isfinite(rf) || !isfinite(lf) || (r != 0.0 && rf == 0.0f) ||
        (l != 0.0 && lf == 0.0f)) return false;
    *out = (dd_targets_t){rf,lf,limited};
    return true;
}
bool dd_demo_targets(const dd_geometry_t *g, motion_intent_t intent,
                     float nominal, dd_targets_t *out)
{
    if (out == NULL) return false;
    *out = (dd_targets_t){0};
    if (!dd_geometry_valid(g) || !isfinite(nominal) || nominal <= 0.0f) return false;
    if (intent == MOTION_INTENT_STOP) return true;
    double v0 = (fmin(g->diameter_right_m,g->diameter_left_m) * DD_PI) *
        ((double)nominal / 60.0);
    if (!isfinite(v0) || v0 <= 0.0) return false;
    double v = 0.0, omega = 0.0;
    switch (intent) {
    case MOTION_INTENT_FORWARD: v = v0; break;
    case MOTION_INTENT_BACKWARD: v = -v0; break;
    case MOTION_INTENT_TURN_LEFT: omega = (v0 / g->track_m) * 2.0; break;
    case MOTION_INTENT_TURN_RIGHT: omega = -(v0 / g->track_m) * 2.0; break;
    default: return false;
    }
    if (v == 0.0 && omega == 0.0) return false; /* Non-STOP intent underflow. */
    return dd_from_twist(g,v,omega,nominal,out);
}
