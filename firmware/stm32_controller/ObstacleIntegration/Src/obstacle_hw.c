#if STM32_OBSTACLE
#include "obstacle_hw.h"
#include "main.h"
/* Explicit candidate configuration. No default degraded mode, physical threshold
 * or electrical approval inferred from this source. Existing profiles disabled. */
#if !defined(OBSTACLE_POLICY) || !defined(OBSTACLE_FRONT_BLOCK_MM) || !defined(OBSTACLE_REAR_BLOCK_MM) || !defined(OBSTACLE_CLEAR_MARGIN_MM) || !defined(OBSTACLE_STALE_MS) || !defined(OBSTACLE_IO_2V8)
#error Select_obstacle_policy_thresholds_freshness_and_verified_IO_mode_explicitly
#endif
#if !STM32_ICR_MOTION || !ICR_LITE
#error Obstacle_candidate_requires_actual_ICR_B2_owner
#endif
static obstacle_owner_t owner;
static oa_t acquisition;
static I2C_HandleTypeDef i2c;
static volatile oa_bus_result_t completion;
static bool configured;
static volatile bool rx_stop_deferred;
volatile obstacle_hw_status_t g_obstacle_status;
static bool bus_setup(void)
{
    i2c=(I2C_HandleTypeDef){.Instance=I2C1,.Init={.ClockSpeed=100000,.DutyCycle=I2C_DUTYCYCLE_2,
        .AddressingMode=I2C_ADDRESSINGMODE_7BIT,.DualAddressMode=I2C_DUALADDRESS_DISABLE,
        .GeneralCallMode=I2C_GENERALCALL_DISABLE,.NoStretchMode=I2C_NOSTRETCH_DISABLE}};
    return HAL_I2C_Init(&i2c)==HAL_OK;
}
static void cancel(void *p)
{
    (void)p;
    HAL_NVIC_DisableIRQ(I2C1_EV_IRQn);HAL_NVIC_DisableIRQ(I2C1_ER_IRQn);
    /* Retire pending hardware requests/IRQ before reusing a transfer buffer.
     * Peripheral-only reinit is bounded; no GPIO bus-clear, XSHUT or MCU reset. */
    (void)HAL_I2C_DeInit(&i2c);__HAL_RCC_I2C1_FORCE_RESET();__HAL_RCC_I2C1_RELEASE_RESET();
    HAL_NVIC_ClearPendingIRQ(I2C1_EV_IRQn);HAL_NVIC_ClearPendingIRQ(I2C1_ER_IRQn);
    configured=bus_setup();completion=OA_ERROR;rx_stop_deferred=false;
    HAL_NVIC_EnableIRQ(I2C1_EV_IRQn);HAL_NVIC_EnableIRQ(I2C1_ER_IRQn);
}
static bool start(void *p,uint8_t address,uint8_t reg,bool read,uint8_t *data,uint8_t n)
{
    (void)p;if(!configured||!n||n>12u)return false;
    completion=OA_PENDING;
    /* Pinned HAL memory-IT entries return BUSY immediately, no25ms spin. */
    HAL_StatusTypeDef s=read?HAL_I2C_Mem_Read_IT(&i2c,(uint16_t)(address<<1),reg,I2C_MEMADD_SIZE_8BIT,data,n):
        HAL_I2C_Mem_Write_IT(&i2c,(uint16_t)(address<<1),reg,I2C_MEMADD_SIZE_8BIT,data,n);
    return s==HAL_OK;
}
static oa_bus_result_t poll(void *p)
{
    (void)p;
    if(rx_stop_deferred && !(i2c.Instance->CR1&I2C_CR1_STOP)){
        rx_stop_deferred=false;
        __HAL_I2C_ENABLE_IT(&i2c,I2C_IT_EVT|I2C_IT_BUF);
        HAL_I2C_EV_IRQHandler(&i2c);
    }
    return completion;
}
static void xshut(void *p,unsigned side,bool release)
{(void)p;HAL_GPIO_WritePin(GPIOC,side==0?GPIO_PIN_4:GPIO_PIN_5,release?GPIO_PIN_SET:GPIO_PIN_RESET);}
void HAL_I2C_MemRxCpltCallback(I2C_HandleTypeDef *h){if(h==&i2c)completion=OA_DONE;}
void HAL_I2C_MemTxCpltCallback(I2C_HandleTypeDef *h){if(h==&i2c)completion=OA_DONE;}
void HAL_I2C_ErrorCallback(I2C_HandleTypeDef *h){if(h==&i2c)completion=OA_ERROR;}
void I2C1_EV_IRQHandler(void)
{
    /* HAL's final RXNE branch otherwise spins up to5ms waiting for STOP.
     * Defer only this final-byte branch; main poll re-services once STOP clears.
     * A stuck STOP is bounded by the existing10ms transaction deadline. */
    if(i2c.State==HAL_I2C_STATE_BUSY_RX && i2c.XferCount<=1u &&
       (i2c.Instance->SR1&I2C_SR1_RXNE) && (i2c.Instance->CR1&I2C_CR1_STOP)){
        __HAL_I2C_DISABLE_IT(&i2c,I2C_IT_EVT|I2C_IT_BUF);rx_stop_deferred=true;return;
    }
    HAL_I2C_EV_IRQHandler(&i2c);
}
void I2C1_ER_IRQHandler(void){HAL_I2C_ER_IRQHandler(&i2c);}
static void publish(uint32_t now)
{
    uint32_t warning=0;
    obstacle_hw_status_t v={.version=0x0B530001u,.tick=now,.policy=OBSTACLE_POLICY,
        .inhibit_mask=obstacle_owner_mask(&owner,now),.stops=owner.stops_consumed,.rejections=owner.rejections};
    for(unsigned i=0;i<2;++i){
        const om_sensor_output_t *s=&owner.output.sensor[i];const oa_sensor_t *a=&acquisition.sensor[i];
        v.state[i]=(uint32_t)s->state;v.reasons[i]=s->reasons;v.distance_mm[i]=a->distance_mm;
        v.age_ms[i]=s->measurement.have_good?now-s->measurement.last_good.acquired_ms:UINT32_MAX;
        v.sample_id[i]=a->sample_id;v.errors[i]=a->errors;v.last_error[i]=a->last_error;
        v.raw_status[i]=a->raw_status;v.model[i]=a->model;v.revision[i]=a->revision;v.initialized[i]=a->initialized;
        v.valid[i]=(s->state==OM_CLEAR||s->state==OM_BLOCKED)&&s->measurement.valid;
        if(!v.valid[i])warning|=1u<<i;
    }
    v.warning_mask=warning;v.warning_transitions=g_obstacle_status.warning_transitions+(warning!=g_obstacle_status.warning_mask?1u:0u);
    uint32_t seq=g_obstacle_status.publication;
    g_obstacle_status.publication=seq+1u;__DMB();v.publication=seq+1u;g_obstacle_status=v;
    __DMB();g_obstacle_status.publication=seq+2u;
}
void obstacle_hw_init(uint32_t now)
{
    __HAL_RCC_GPIOB_CLK_ENABLE();__HAL_RCC_GPIOC_CLK_ENABLE();__HAL_RCC_I2C1_CLK_ENABLE();
    HAL_GPIO_WritePin(GPIOC,GPIO_PIN_4|GPIO_PIN_5,GPIO_PIN_RESET);
    GPIO_InitTypeDef g={.Pin=GPIO_PIN_4|GPIO_PIN_5,.Mode=GPIO_MODE_OUTPUT_OD,.Pull=GPIO_NOPULL,.Speed=GPIO_SPEED_FREQ_LOW};
    HAL_GPIO_Init(GPIOC,&g);
    g.Pin=GPIO_PIN_8|GPIO_PIN_9;g.Mode=GPIO_MODE_AF_OD;g.Alternate=GPIO_AF4_I2C1;g.Speed=GPIO_SPEED_FREQ_HIGH;
    HAL_GPIO_Init(GPIOB,&g);
    /* Lower urgency than existing UART: bounded completion handlers only. */
    HAL_NVIC_SetPriority(I2C1_EV_IRQn,7,0);HAL_NVIC_SetPriority(I2C1_ER_IRQn,7,0);
    configured=bus_setup();HAL_NVIC_EnableIRQ(I2C1_EV_IRQn);HAL_NVIC_EnableIRQ(I2C1_ER_IRQn);
    om_config_t c={.max_service_gap_ms=20,.availability_policy=(om_policy_t)OBSTACLE_POLICY};
    c.sensor[0]=(om_sensor_config_t){0,OBSTACLE_FRONT_BLOCK_MM,OBSTACLE_FRONT_BLOCK_MM+OBSTACLE_CLEAR_MARGIN_MM,OBSTACLE_STALE_MS,2};
    c.sensor[1]=(om_sensor_config_t){1,OBSTACLE_REAR_BLOCK_MM,OBSTACLE_REAR_BLOCK_MM+OBSTACLE_CLEAR_MARGIN_MM,OBSTACLE_STALE_MS,2};
    (void)obstacle_owner_init(&owner,&c,now,1); /* One boot-owned init, no auto monitor reinit. */
    oa_config_t ac;oa_defaults(&ac);ac.io_2v8=OBSTACLE_IO_2V8!=0;
    oa_bus_t bus={NULL,start,poll,cancel,xshut};(void)oa_init(&acquisition,&bus,&ac,now);publish(now);
}
bool obstacle_hw_reinitialize(b2_motion_t *b,icr_runtime_t *r,bool physical_off,uint32_t now)
{
    if(!physical_off||r->fault||r->authorized||r->command||b->active||b->faults||
       b->pi[0].result.enabled||b->pi[1].result.enabled||b->motion.output.state!=MOTION_DISABLED||
       b->motion.output.stationary_ms<b->motion.config.stationary_ms)return false;
    /* Explicit maintenance request only. Invalidate old clearances before any
     * XSHUT/address change; preserve monitor lifecycle and source ID ordering. */
    for(unsigned i=0;i<2;++i){
        om_event_t e={.type=OM_EVENT_READ_ERROR,.sensor_id=(uint8_t)i,.error=OA_E_BUS};
        obstacle_owner_update(&owner,b,r,&e,now);
    }
    bool ok=oa_reinitialize(&acquisition,true,now);publish(now);return ok;
}
void obstacle_hw_service(b2_motion_t *b,icr_runtime_t *r,uint32_t now)
{
    om_event_t e;(void)oa_step(&acquisition,now,&e);
    obstacle_owner_update(&owner,b,r,&e,now);publish(now);
}
void obstacle_hw_restrict(b2_motion_t *b,icr_runtime_t *r,uint32_t now)
{obstacle_owner_update(&owner,b,r,NULL,now);}
bool obstacle_hw_guard(icr_runtime_t *r,uint32_t now)
{
    if(obstacle_owner_permits(&owner,r->command,now))return true;
    if(r->authorized){icr_voice_end(r,ICR_R_REVOKED);icr_stop_local(r);}return false;
}
void obstacle_hw_ack(const b2_motion_t *b,const icr_runtime_t *r,bool physical_off,uint32_t now)
{(void)obstacle_owner_ack(&owner,b,r,physical_off,now);}
bool obstacle_hw_receive(icr_runtime_t *r,const icr_packet_t *p,uint32_t now)
{return obstacle_owner_receive(&owner,r,p,now);}
icr_packet_t obstacle_hw_voice(icr_runtime_t *r,const icr_packet_t *p,bool stationary,uint32_t now)
{return obstacle_owner_voice(&owner,r,p,stationary,now);}
#else
typedef int obstacle_hw_disabled_t;
#endif
