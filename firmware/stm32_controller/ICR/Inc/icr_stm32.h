#ifndef ICR_STM32_H
#define ICR_STM32_H
#include "main.h"
#include "icr.h"
typedef struct {
    uint32_t publication, tick, loops, rx_bytes, max_slice, overflows, uart_errors, parse_errors, recoveries;
    icr_runtime_t runtime;
    icr_packet_t last_packet;
    const char *build;
    uint32_t parse_reason, parse_ms; /* Positive ICR_PARSE_* magnitude; observation only. */
#if ICR_HAND_INTERACTIVE_V2
    icr_packet_t last_hand;
    uint32_t last_hand_ms, stop_source, stop_at, service_gap, service_gap_max;
    uint32_t rx_pending_max, rx_oldest_age_max, rx_slice_ms_max;
    uint32_t rx_tail_batches, rx_tail_bytes, rx_left_max;
    uint32_t rx_incident_depth, rx_incident_byte_at, rx_incident_at;
    uint32_t feedback_ms_max, publish_ms_max;
#endif
} icr_stm32_status_t;
extern volatile icr_stm32_status_t g_icr_stm32;
void icr_stm32_init(UART_HandleTypeDef *uart);
void icr_stm32_step(void);
#if STM32_OBSTACLE
/* Explicit application maintenance API; never called on ordinary sensor loss. */
bool icr_stm32_obstacle_reinitialize(void);
#endif
void icr_stm32_fatal(void);
#endif
