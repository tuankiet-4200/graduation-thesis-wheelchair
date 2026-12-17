#ifndef TRIPLE_CLICK_H
#define TRIPLE_CLICK_H
#include "momentary_button.h"
typedef struct {uint32_t press_min_ms,press_max_ms,gap_min_ms,gap_max_ms,total_ms;} tc_config_t;
typedef struct {
    momentary_button_t button;tc_config_t config;
    uint32_t first_low,press_low,last_high,last_now;
    uint8_t clicks;
    bool configured,clock_set,pending_release,cooldown;
} tc_t;
bool tc_init(tc_t *,const tc_config_t *);
void tc_defaults(tc_config_t *);
/* Observer only. No IO or dead-man mutation. neutral_fresh must be true on EVERY
 * observation; ordinary dead-man processing/release STOP precedes this call. */
bool tc_step(tc_t *,bool high,bool neutral_fresh,uint32_t now);
#endif
