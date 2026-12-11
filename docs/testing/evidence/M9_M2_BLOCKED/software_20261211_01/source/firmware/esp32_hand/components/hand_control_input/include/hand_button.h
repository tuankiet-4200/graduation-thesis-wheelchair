#ifndef HAND_BUTTON_H
#define HAND_BUTTON_H
#include "hand_control_input.h"
#include "momentary_button.h"
typedef struct {
    momentary_button_t physical;
    uint32_t generation, arm_seq;
    uint8_t phase;
    bool initialized, arm_level, arm_offered;
    uint32_t presses, rejected, releases;
} hand_button_t;
/* Sole Hand policy owner; GPIO read has just happened at now. Restrictive
 * events do not wait for a new gesture; ARM must use the current Grant only. */
void hb_step(hand_button_t *button,hand_control_input_t *input,hand_policy_t *hand,
             const hc_snapshot_t *sample,bool raw_high,uint32_t now);
#endif
