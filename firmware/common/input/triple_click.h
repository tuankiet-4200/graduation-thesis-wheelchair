#ifndef TRIPLE_CLICK_H
#define TRIPLE_CLICK_H
#include "momentary_button.h"
typedef struct {uint32_t press_min_ms,press_max_ms,gap_min_ms,gap_max_ms,total_ms;} tc_config_t;
typedef enum {TC_PRESS,TC_RELEASE,TC_REJECT} tc_edge_t;
typedef enum {
    TC_OK,TC_COMPLETE,TC_ELIGIBILITY_LOST,TC_CLOCK_REVERSED,TC_TOTAL_EXPIRED,
    TC_GAP_EXPIRED,TC_GAP_SHORT,TC_GAP_LONG,TC_PRESS_SHORT,TC_PRESS_LONG,TC_RELEASE_BOUNCE
} tc_reason_t;
typedef struct {
    uint32_t at_ms,press_ms,gap_ms,total_ms;
    uint8_t clicks;
    tc_edge_t edge;tc_reason_t reason;
} tc_diag_t;
typedef struct {
    momentary_button_t button;tc_config_t config;
    uint32_t first_low,press_low,last_high,last_now;
    uint8_t clicks;
    bool configured,clock_set,pending_release,cooldown;
    tc_diag_t diagnostic;bool diagnostic_ready;
    bool manual_prepare,manual_commit,manual_cancel,manual_reserved,mode_prefix,manual_committed;
} tc_t;
bool tc_init(tc_t *,const tc_config_t *);
void tc_defaults(tc_config_t *);
/* Observer only. No IO or dead-man mutation. neutral_fresh must be true on EVERY
 * observation; ordinary dead-man processing/release STOP precedes this call. */
bool tc_step(tc_t *,bool high,bool neutral_fresh,uint32_t now);
/* mode_eligible is independent of old Neutral; cal_safe still controls the
 * separate calibration hold path. Same short-click timing; third hold is reserved for manual calibration.
 * cal_safe is fresh valid raw IMU + nonmoving central state, NOT old Neutral. */
bool tc_manual_step(tc_t *,bool high,bool mode_eligible,bool cal_safe,uint32_t now);
/* At most one diagnostic per step; read after ordinary STOP/report publication.
 * PRESS/RELEASE are emitted only after20ms stable qualification. Durations use
 * first observed LOW/HIGH candidates; total ends at third qualified release. */
bool tc_diag_take(tc_t *,tc_diag_t *);
const char *tc_edge_name(tc_edge_t);
const char *tc_reason_name(tc_reason_t);
#endif
