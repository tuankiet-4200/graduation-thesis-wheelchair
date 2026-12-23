#if defined(STM32F407xx) && !STM32_ICR_MOTION
typedef int b2_hw_excluded_from_other_profiles_t;
#else
#include "icr_motion_hw.h"
#include "icr_motion.h"
#if STM32_OBSTACLE
#include "obstacle_hw.h"
#endif
#include "dual_hw.h"
#include "encoder_count.h"
#include "wheel_speed.h"
#include <math.h>
#include <limits.h>
static struct {
    b2_motion_t control;
    dual_motor_t motor;
    stm32_encoder_t encoder[2];encoder_count_t counter[2];
    wheel_speed_t speeds;
    motion_inputs_t feedback;
    uint32_t sample,last_sample,last_publish,last_request,raw[2];
    int32_t direction[2];
    bool initialized,stby;
} hw;
volatile b2_status_t g_b2_status,g_b2_snapshot;
#if ICR_HAND_INTERACTIVE_V2
volatile b2_hand_diag_t g_b2_hand_diag;
#endif
volatile uint32_t g_b2_snapshot_request;
static void output_off(void *context)
{
    (void)context;dual_motor_disable(&hw.motor);hw.stby=false;
}
static uint32_t now_ms(void *context) { (void)context;return HAL_GetTick(); }
static bool output_begin(void *context,int32_t right,int32_t left)
{
    (void)context;
    if(!dual_motor_enable(&hw.motor)) return false;
    hw.direction[0]=right;hw.direction[1]=left;
    if(B2_ALLOW_VM) {
        /* Vehicle RIGHT/A normalized+1 is electrical reverse; LEFT/B+1 forward. */
        HAL_GPIO_WritePin(GPIOD,right>0?GPIO_PIN_1:GPIO_PIN_0,GPIO_PIN_SET);
        HAL_GPIO_WritePin(GPIOD,left>0?GPIO_PIN_3:GPIO_PIN_4,GPIO_PIN_SET);
    }
    return true;
}
static bool output_apply(void *context,int32_t right,int32_t left)
{
    (void)context;
    uint32_t mask=__get_PRIMASK();__disable_irq();__DMB();
    bool ok=icr_stm32_motion_guard(HAL_GetTick()) && hw.motor.ready && hw.motor.enabled &&
        hw.motor.allow_output==(B2_ALLOW_VM!=0) && hw.control.active &&
        !hw.control.faults && hw.control.motion.output.drive_permit && !hw.control.monitor.output.inhibit;
    int32_t duty[2]={right,left};
    for(unsigned i=0;i<2;++i) ok=ok && duty[i]>=-(int32_t)PI_SPEED_DUTY_CAP && duty[i]<=(int32_t)PI_SPEED_DUTY_CAP &&
        (duty[i]==0 || (duty[i]>0?1:-1)==hw.direction[i]);
    if(ok && B2_ALLOW_VM) {
        uint32_t a=(uint32_t)(right<0?-right:right),b=(uint32_t)(left<0?-left:left);
        TIM4->CR1|=TIM_CR1_UDIS;
        TIM4->CCR1=TB_PWM_COUNTS*a/1000u;TIM4->CCR2=TB_PWM_COUNTS*b/1000u;
        TIM4->CR1&=~TIM_CR1_UDIS;TIM4->EGR=TIM_EGR_UG;
        if(TIM4->CCR1 || TIM4->CCR2) { HAL_GPIO_WritePin(GPIOD,GPIO_PIN_2,GPIO_PIN_SET);hw.stby=true; }
        hw.motor.running=true;
    } else if(ok) { dual_hw_force_safe();hw.stby=false; }
    else output_off(NULL);
    __DMB();__set_PRIMASK(mask);return ok;
}
void icr_motion_hw_init(icr_runtime_t *r)
{
    dual_hw_force_safe();
    b2_io_t io={NULL,output_off,output_begin,output_apply,now_ms};
    /* Physical track measured120mm; diameters/CPR remain nominal, not calibrated. */
    dd_geometry_t geometry={.043,.043,.120,1400,1400};
    bool ok=b2_init(&hw.control,&geometry,&io);
    wheel_speed_config_t c=wheel_speed_defaults();
    c.right_a.direction_sign=c.left_b.direction_sign=1; /* Normalize exactly ONCE below. */
    ok=wheel_speed_init(&hw.speeds,&c) && ok;
    ok=dual_motor_init(&hw.motor,B2_ALLOW_VM!=0) && ok;
    for(unsigned i=0;i<2;++i) {
        se_error_t result=i==0?stm32_encoder_init(&hw.encoder[i]):dual_encoder_b_init(&hw.encoder[i]);
        if(result!=SE_OK || !stm32_encoder_read(&hw.encoder[i],&hw.raw[i]) ||
            encoder_count_reset(&hw.counter[i],i==0?32:16,hw.raw[i])!=EC_OK) ok=false;
    }
    hw.initialized=ok;hw.last_sample=HAL_GetTick()-10u;
    if(!ok) b2_trip(&hw.control,r,B2_DRIVER);
    output_off(NULL);
#if STM32_OBSTACLE
    obstacle_hw_init(HAL_GetTick());
#endif
}
void icr_motion_hw_restrict(icr_runtime_t *r,uint32_t now)
{
    if(!hw.initialized) { dual_hw_force_safe();r->output_inhibited=true;return; }
#if STM32_OBSTACLE
    obstacle_hw_restrict(&hw.control,r,now);
#endif
    b2_restrict(&hw.control,r,now);
    r->output_inhibited=!B2_ALLOW_VM || !hw.stby || !hw.control.active;
}
#if ICR_HAND_INTERACTIVE_V2
void icr_motion_hw_check_inhibited(icr_runtime_t *r,uint32_t now)
{
    /* No raw byte can grant/change authority. The UART owner ticks deadlines
     * before this check; completed packets always take the full restriction
     * path. Do not trust a cached "off" bit: inspect physical outputs too. */
    if(!r->authorized || r->fault || r->state!=ICR_RUNNING) {
        if(!hw.initialized || hw.control.active || hw.control.input.authorized ||
           hw.control.startup_assist_a || hw.control.pi[0].result.enabled ||
           hw.control.pi[1].result.enabled || hw.motor.enabled || hw.motor.running ||
           hw.stby || (GPIOD->ODR&GPIO_PIN_2) || TIM4->CCR1 || TIM4->CCR2)
            icr_motion_hw_restrict(r,now);
        else r->output_inhibited=true;
    }
}
#endif
void icr_motion_hw_step(icr_runtime_t *r,uint32_t now)
{
    if(!hw.initialized) { icr_motion_hw_restrict(r,now);return; }
    icr_motion_hw_restrict(r,now);
#if STM32_OBSTACLE
    obstacle_hw_service(&hw.control,r,now);
#endif
    if((uint32_t)(now-hw.last_sample)<10u) return;
    hw.last_sample=now;++hw.sample;
    encoder_speed_sample_t raw[2];
    for(unsigned i=0;i<2;++i) {
        bool ok=stm32_encoder_read(&hw.encoder[i],&hw.raw[i]) &&
            encoder_count_sample(&hw.counter[i],hw.raw[i])==EC_OK;
        raw[i]=(encoder_speed_sample_t){hw.counter[i].position,hw.counter[i].delta,now,hw.sample,ok?1u:0u,ok?0u:1u,ok?0u:1u};
    }
    if(!wheel_feedback_normalize(&raw[0],&raw[1],1,&hw.feedback.feedback)) {
        hw.control.stage=B2_AT_ACQUIRE;
        b2_trip(&hw.control,r,B2_FEEDBACK);return;
    }
    wheel_speed_update(&hw.speeds,&hw.feedback.feedback.right_a,&hw.feedback.feedback.left_b);
    wheel_speed_result_t speed;wheel_speed_get(&hw.speeds,now,&speed);
    hw.feedback.right_speed=speed.right_a;hw.feedback.left_speed=speed.left_b;
    b2_step(&hw.control,r,&hw.feedback,now);
#if STM32_OBSTACLE
    bool physical_off=!hw.stby&&!hw.motor.enabled&&!hw.motor.running &&
        !(GPIOD->ODR&GPIO_PIN_2)&&!TIM4->CCR1&&!TIM4->CCR2;
    obstacle_hw_ack(&hw.control,r,physical_off,HAL_GetTick());
#endif
    icr_motion_hw_restrict(r,HAL_GetTick());
}
#if STM32_OBSTACLE
bool icr_motion_hw_obstacle_reinitialize(icr_runtime_t *r,uint32_t now)
{
    bool physical_off=hw.initialized&&!hw.stby&&!hw.motor.enabled&&!hw.motor.running &&
        !(GPIOD->ODR&GPIO_PIN_2)&&!TIM4->CCR1&&!TIM4->CCR2;
    return obstacle_hw_reinitialize(&hw.control,r,physical_off,now);
}
#endif
bool icr_motion_hw_recovery_stationary(uint32_t now)
{
    return hw.initialized && !hw.stby && !hw.motor.enabled && !hw.motor.running &&
        !(GPIOD->ODR&GPIO_PIN_2) && !TIM4->CCR1 && !TIM4->CCR2 &&
        b2_recovery_stationary(&hw.control,now);
}
bool icr_motion_hw_stationary(void)
{
    const b2_motion_t *b=&hw.control;
    return hw.initialized && b->configured && !b->faults && !b->active &&
        b->motion.output.state==MOTION_DISABLED &&
        b->motion.output.stationary_ms>=b->motion.config.stationary_ms;
}
bool icr_motion_hw_recover(icr_runtime_t *r,bool pressed,bool transport_ok,uint32_t now)
{ return hw.initialized && b2_recover(&hw.control,r,pressed,transport_ok,now); }
void icr_motion_hw_fatal(icr_runtime_t *r)
{ output_off(NULL);hw.control.stage=B2_AT_FATAL;b2_trip(&hw.control,r,B2_DRIVER); }
static int32_t milli(float v)
{ return isfinite(v) && v<2147483.0f && v>-2147483.0f ? (int32_t)(v*1000.0f) : INT32_MIN; }
void icr_motion_hw_publish(const icr_stm32_status_t *s)
{
    uint32_t request=g_b2_snapshot_request,now=HAL_GetTick();
    if(now-hw.last_publish<10u && (!request || request==hw.last_request)) return;
    hw.last_publish=now;
    const b2_motion_t *b=&hw.control;const motion_output_t *m=&b->motion.output;
    const icr_runtime_t *r=&s->runtime;
    b2_status_t v={.version=B2_SNAPSHOT_VERSION,.profile=B2_ALLOW_VM?2u:1u,.tick=now,.initialized=hw.initialized,
        .faults=b->faults,.icr_state=r->state,.icr_fault=r->fault,.command=r->command,
        .authorized=r->authorized,.output_inhibited=r->output_inhibited,
        .session_lo=(uint32_t)r->session,.session_hi=(uint32_t)(r->session>>32),
        .intent=r->intent,.sequence=r->seq,.icr_starts=r->starts,.icr_stops=r->stops,
        .rx_bytes=s->rx_bytes,.uart_errors=s->uart_errors,.parse_errors=s->parse_errors,.overflows=s->overflows,.recoveries=s->recoveries,
        .request=b->request,.generation=m->run_generation,.motion_state=(uint32_t)m->state,.motion_reason=(uint32_t)m->reason,
        .start_ms=b->motion.start_ms,.stop_ms=b->motion.stop_ms,.stationary_ms=m->stationary_ms,.drive_permit=m->drive_permit,
        .monitor_state=(uint32_t)b->monitor.output.state,.monitor_reason=(uint32_t)b->monitor.output.reason,
        .monitor_start_ms=b->monitor.output.start_ms,.monitor_trip_ms=b->monitor.output.trip_ms,
        .pi_enabled_mask=(b->pi[0].result.enabled?1u:0u)|(b->pi[1].result.enabled?2u:0u),
        .pi_enables=b->pi_enables,.starts=b->starts,.refreshes=b->refreshes,.changes=b->changes,.controls=b->controls,
        .sample_id=hw.sample,.sample_ms=hw.last_sample,.raw_a=hw.raw[0],.raw_b=hw.raw[1],
        .feedback_valid=(hw.feedback.right_speed.valid==1 && hw.feedback.left_speed.valid==1),
        .target_right_millirpm=milli(m->targets.right_rpm),.target_left_millirpm=milli(m->targets.left_rpm),
        .speed_right_millirpm=milli(hw.feedback.right_speed.rpm),.speed_left_millirpm=milli(hw.feedback.left_speed.rpm),
        .duty_right=b->duty[0],.duty_left=b->duty[1],.electrical_a=-b->duty[0],.electrical_b=b->duty[1],
        .stby=(GPIOD->ODR&GPIO_PIN_2)?1u:0u,.ccr1=TIM4->CCR1,.ccr2=TIM4->CCR2,
        .integral_right_milli=milli(b->pi[0].result.integral_permille),.integral_left_milli=milli(b->pi[1].result.integral_permille),
        .first_valid=b->first.valid,.first_tick=b->first.tick,.first_origin=b->first.origin,.first_stage=b->first.stage,
        .first_evaluation_ms=b->first.evaluation_ms,.first_motion_reason=b->first.motion_reason,
        .first_odom_reason=b->first.odom_reason,.first_motion_state=b->first.motion_state,.first_motion_last_ms=b->first.motion_last_ms,
        .first_sample_ms=b->first.sample_ms,.first_sample_id=b->first.sample_id,.first_speed_age=b->first.speed_age,
        .first_computed_age=b->first.computed_age,.first_monitor_state=b->first.monitor_state,
        .first_monitor_reason=b->first.monitor_reason,.first_monitor_status=b->first.monitor_status,
        .first_monitor_start_ms=b->first.monitor_start_ms,.first_monitor_trip_ms=b->first.monitor_trip_ms,
        .first_pi_right_reason=b->first.pi_right_reason,.first_pi_left_reason=b->first.pi_left_reason,
        .comm_hold=r->comm_hold,.comm_saved_rx=r->comm_saved_rx,.comm_start_ms=r->comm_since,
        .comm_rx_ms=r->comm_rx,.comm_beacon_ms=r->comm_beacon,.comm_soft=r->comm_soft,
        .comm_resyncs=r->comm_resyncs,.comm_hard=r->comm_hard,
        .parse_reason=s->parse_reason,.parse_ms=s->parse_ms};
    g_b2_status=v;
    if(request && request!=hw.last_request) {
#if ICR_HAND_INTERACTIVE_V2
        const icr_packet_t *p=&s->last_hand;
        b2_hand_diag_t d={.version=B2_HAND_DIAG_VERSION,.tick=now,.selected=r->selected,
            .control=r->hand_control,.neutral=r->hand_neutral,.released=r->released,
            .flags=p->flags,.command=p->command,.intent=p->intent,.seq=p->seq,.source_age=p->age,
            .received_at=s->last_hand_ms,.packet_session_lo=(uint32_t)p->session,.packet_session_hi=(uint32_t)(p->session>>32),
            .packet_bridge_lo=(uint32_t)p->bridge,.packet_bridge_hi=(uint32_t)(p->bridge>>32),
            .packet_hand_lo=(uint32_t)p->hand,.packet_hand_hi=(uint32_t)(p->hand>>32),
            .accepted=r->accepted,.rejected=r->rejected,.comm_cause=r->comm_cause,.comm_at=r->comm_at,
            .comm_rx_age=r->comm_rx_age,.comm_beacon_age=r->comm_beacon_age,
            .stop_source=s->stop_source,.stop_at=s->stop_at,.service_gap=s->service_gap,.service_gap_max=s->service_gap_max,
            .rx_pending_max=s->rx_pending_max,.rx_oldest_age_max=s->rx_oldest_age_max,.rx_slice_bytes_max=s->max_slice,
            .rx_slice_ms_max=s->rx_slice_ms_max,.rx_tail_batches=s->rx_tail_batches,.rx_tail_bytes=s->rx_tail_bytes,
            .rx_left_max=s->rx_left_max,.rx_incident_depth=s->rx_incident_depth,
            .rx_incident_byte_at=s->rx_incident_byte_at,.rx_incident_at=s->rx_incident_at,
            .feedback_ms_max=s->feedback_ms_max,.publish_ms_max=s->publish_ms_max,
            .accepted_rx_at=r->last_rx,.accepted_beacon=r->beacon,.received_beacon=p->beacon,.accepted_live=r->have_rx};
        g_b2_hand_diag=d;__DMB();g_b2_hand_diag.ack=request;__DMB();
#endif
        g_b2_snapshot=v;__DMB();g_b2_snapshot.ack=request;__DMB();hw.last_request=request;
    }
}
#endif
