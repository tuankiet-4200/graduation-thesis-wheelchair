#include "runtime_profile.h"
#if !STM32_M9_LOCAL_ACK || !STM32_DEMO_RUNTIME
#error M9_local_ACK_requires_its_isolated_inhibited_Demo_profile
#endif
#include "m9_local_ack.h"
#include "momentary_button.h"
#include "stm32_app.h"
#include "main.h"
static momentary_button_t button;
static m9_ack_status_t status;
volatile m9_ack_status_t g_m9_ack_status;
void m9_local_ack_init(void)
{
    if (__get_IPSR()!=0 || __get_PRIMASK()!=0 || status.initialized) return;
    __HAL_RCC_GPIOE_CLK_ENABLE();
    GPIO_InitTypeDef config={0};
    config.Pin=GPIO_PIN_4; config.Mode=GPIO_MODE_INPUT; config.Pull=GPIO_PULLUP;
    HAL_GPIO_Init(GPIOE,&config);
    mb_reset(&button); status.initialized=true;
    status.state=(uint32_t)button.state; g_m9_ack_status=status;
}
void m9_local_ack_poll(void)
{
    if (__get_IPSR()!=0 || __get_PRIMASK()!=0) {
        ++status.rejected_context; g_m9_ack_status=status; return;
    }
    if (!status.initialized) return;
#if SF_ACK_DIAGNOSTICS
    uint32_t now=HAL_GetTick();
    mb_event_t edge=mb_poll(&button,HAL_GPIO_ReadPin(GPIOE,GPIO_PIN_4)==GPIO_PIN_SET,now);
    if (edge.pressed || edge.released) sf_ack_diag_physical(edge.pressed,edge.released,now);
#else
    mb_event_t edge=mb_poll(&button,HAL_GPIO_ReadPin(GPIOE,GPIO_PIN_4)==GPIO_PIN_SET,HAL_GetTick());
#endif
    ++status.polls;
    if (edge.pressed) ++status.presses;
    if (edge.released) ++status.releases;
    bool held=button.state==MB_HELD;
    /* Deliver BOTH edges, once. An early press is consumed by Safety, never
     * saved/retried when neutral or recovery becomes eligible later. */
    if (held!=status.held && stm32_app_demo_ack_input(held)) ++status.delivered;
    status.held=held; status.state=(uint32_t)button.state; g_m9_ack_status=status;
}
