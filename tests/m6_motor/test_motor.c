#include <stdio.h>
#include <stdlib.h>
#include "m6_bench.h"

GPIO_TypeDef fake_gpiod;
TIM_TypeDef fake_tim4;
RCC_TypeDef fake_rcc;
uint32_t SystemCoreClock = 16000000;
static uint32_t pclk = 16000000, hal_call, fail_call, rises, checks;
static uint16_t first_pin;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x); exit(1); } } while (0)
#define WORD(seq,cmd) (((uint32_t)(seq)<<8) | (uint32_t)(cmd))

void HAL_GPIO_WritePin(GPIO_TypeDef *port, uint16_t pins, GPIO_PinState value)
{
    CHECK(port == GPIOD);
    if (first_pin == 0) first_pin = pins;
    /* Any direction change must happen behind LOW STBY. A rising STBY must
     * observe the loaded PWM compare and exactly one direction pin. */
    if ((pins & (GPIO_PIN_0|GPIO_PIN_1)) != 0)
        CHECK((port->output & GPIO_PIN_2) == 0);
    if (value == GPIO_PIN_SET && (pins & GPIO_PIN_2) != 0) {
        ++rises;
        CHECK(TIM4->CCR1 > 0 && TIM4->CCR1 <= 160);
        CHECK((port->output & 3u) == 1u || (port->output & 3u) == 2u);
        CHECK(TIM4->EGR == TIM_EGR_UG);
    }
    if (value == GPIO_PIN_SET) port->output |= pins;
    else port->output &= ~(uint32_t)pins;
}
void HAL_GPIO_Init(GPIO_TypeDef *port, const GPIO_InitTypeDef *gpio)
{
    CHECK(port == GPIOD);
    CHECK((port->output & GPIO_PIN_2) == 0);
    CHECK(gpio->Pull == GPIO_PULLDOWN);
    if (gpio->Mode == GPIO_MODE_AF_PP) {
        CHECK(gpio->Pin == GPIO_PIN_12 && gpio->Alternate == GPIO_AF2_TIM4);
        CHECK(TIM4->CCR1 == 0);
    } else CHECK(gpio->Mode == GPIO_MODE_OUTPUT_PP);
}
uint32_t HAL_RCC_GetPCLK1Freq(void) { return pclk; }
static HAL_StatusTypeDef result(void) { return ++hal_call == fail_call ? HAL_ERROR : HAL_OK; }
HAL_StatusTypeDef HAL_TIM_PWM_Init(TIM_HandleTypeDef *p)
{
    CHECK(p->Instance == TIM4 && p->Init.Prescaler == 0 && p->Init.Period == 799);
    CHECK(p->Init.CounterMode == TIM_COUNTERMODE_UP);
    return result();
}
HAL_StatusTypeDef HAL_TIM_PWM_ConfigChannel(TIM_HandleTypeDef *p, const TIM_OC_InitTypeDef *oc, uint32_t ch)
{
    CHECK(p->Instance == TIM4 && ch == TIM_CHANNEL_1);
    CHECK(oc->Pulse == 0 && oc->OCMode == TIM_OCMODE_PWM1 && oc->OCPolarity == TIM_OCPOLARITY_HIGH);
    return result();
}
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef *p, uint32_t ch)
{
    CHECK(p->Instance == TIM4 && ch == TIM_CHANNEL_1);
    CHECK((GPIOD->output & GPIO_PIN_2) == 0 && TIM4->CCR1 == 0);
    return result();
}
static void reset_hal(void)
{
    fake_gpiod.output = 0; fake_tim4 = (TIM_TypeDef){0}; fake_rcc.CFGR = 0;
    SystemCoreClock = pclk = 16000000;
    hal_call = fail_call = rises = 0; first_pin = 0;
}
static void safe(const tb_motor_t *m)
{
    CHECK((GPIOD->output & (GPIO_PIN_2|GPIO_PIN_0|GPIO_PIN_1|GPIO_PIN_3|GPIO_PIN_4|GPIO_PIN_13)) == 0);
    CHECK(TIM4->CCR1 == 0);
    if (m != NULL) CHECK(!m->enabled && !m->running);
}
static void init(m6_bench_t *b, uint32_t now)
{
    reset_hal(); CHECK(m6_bench_init(b,true,now)); safe(&b->motor);
    CHECK(b->state == M6_DISABLED && first_pin == GPIO_PIN_2 && rises == 0);
}
static void start(m6_bench_t *b, uint32_t seq, uint32_t now)
{
    m6_bench_step(b,now,0,WORD(seq,M6_ENABLE));
    CHECK(b->state == M6_ENABLED && TIM4->CCR1 == 0 && (GPIOD->output & GPIO_PIN_2) == 0);
    m6_bench_step(b,now+1u,0,WORD(seq+1u,M6_FORWARD));
    CHECK(b->state == M6_PULSE && TIM4->CCR1 == 160);
}
int main(void)
{
    tb_motor_t m;
    m6_bench_t b;
    /* Real motor adapter compiled with HAL shim; verify safe ordering, range
     * failures, and both proposed direction polarities, not mechanical forward. */
    reset_hal(); CHECK(tb_motor_init(&m,true)); safe(&m);
    CHECK(tb_motor_enable(&m)); CHECK(tb_motor_run(&m,TB_FORWARD,100));
    CHECK((GPIOD->output & 7u) == 5u && TIM4->CCR1 == 80);
    tb_motor_stop(&m); safe(&m);
    CHECK(tb_motor_enable(&m)); CHECK(tb_motor_run(&m,TB_REVERSE,200));
    CHECK((GPIOD->output & 7u) == 6u && TIM4->CCR1 == 160);
    CHECK(!tb_motor_run(&m,TB_FORWARD,100)); safe(&m); /* no live reversal */
    const uint16_t invalid_duty[] = {0,201,1000,UINT16_MAX};
    for (size_t i=0;i<sizeof invalid_duty/sizeof invalid_duty[0];++i) {
        CHECK(tb_motor_enable(&m)); CHECK(!tb_motor_run(&m,TB_FORWARD,invalid_duty[i])); safe(&m);
    }
    CHECK(tb_motor_enable(&m)); CHECK(!tb_motor_run(&m,(tb_direction_t)99,100)); safe(&m);
    CHECK(!tb_motor_run(NULL,TB_FORWARD,100)); safe(NULL);
    CHECK(!tb_motor_init(NULL,true)); safe(NULL);
    CHECK(!tb_motor_enable(NULL)); safe(NULL);
    CHECK(tb_motor_enable(&m)); CHECK(!tb_motor_enable(&m)); safe(&m);
    CHECK(tb_motor_enable(&m)); CHECK(tb_motor_run(&m,TB_FORWARD,100));
    CHECK(tb_motor_init(&m,true)); safe(&m); /* re-init disarms live output */
    for (uint32_t f=1; f<=3; ++f) {
        reset_hal(); fail_call=f;
        CHECK(!tb_motor_init(&m,true)); CHECK(!m.ready); safe(&m);
        CHECK(!tb_motor_enable(&m)); safe(&m);
    }
    for (uint32_t clock=0;clock<3;++clock) {
        reset_hal();
        if (clock==0) SystemCoreClock=96000000;
        if (clock==1) pclk=8000000;
        if (clock==2) RCC->CFGR=4u<<10;
        CHECK(!tb_motor_init(&m,true)); safe(&m); CHECK(hal_call==0);
    }
    puts("PASS adapter init, safe GPIO/PWM ordering, HAL/clock failures, invalid inputs, reversal");
    init(&b,0);
    m6_bench_step(&b,0,0,WORD(1,M6_FORWARD)); safe(&b.motor);
    CHECK(b.reason==M6_NOT_ENABLED);
    m6_bench_step(&b,1,1,WORD(2,M6_ENABLE)); safe(&b.motor);
    m6_bench_step(&b,2,0,WORD(2,M6_ENABLE)); safe(&b.motor);
    CHECK(b.state==M6_DISABLED); /* STOP consumes held ENABLE as well. */
    puts("PASS boot motion rejected, held ENABLE at STOP cannot arm on release");
    init(&b,0); start(&b,1,10);
    m6_bench_step(&b,110,0,WORD(2,M6_FORWARD)); CHECK(b.state==M6_PULSE);
    m6_bench_step(&b,111,0,WORD(3,M6_REVERSE)); safe(&b.motor);
    CHECK(b.state==M6_DISABLED && b.reason==M6_EXPIRED);
    m6_bench_step(&b,112,0,WORD(3,M6_REVERSE)); safe(&b.motor); /* expiry consumed */
    m6_bench_step(&b,113,0,WORD(4,M6_FORWARD)); safe(&b.motor);
    CHECK(b.reason==M6_NOT_ENABLED);
    puts("PASS 99/100 ms pulse expiry wins simultaneous motion, requires new ENABLE");
    init(&b,0);
    m6_bench_step(&b,0,0,WORD(1,M6_ENABLE));
    m6_bench_step(&b,M6_ENABLE_MS-1u,0,WORD(1,M6_ENABLE)); CHECK(b.state==M6_ENABLED);
    m6_bench_step(&b,M6_ENABLE_MS,0,WORD(2,M6_FORWARD)); safe(&b.motor);
    CHECK(b.reason==M6_EXPIRED);
    init(&b,UINT32_MAX-50u); start(&b,1,UINT32_MAX-50u);
    m6_bench_step(&b,49,0,WORD(2,M6_FORWARD)); CHECK(b.state==M6_PULSE);
    m6_bench_step(&b,50,0,WORD(2,M6_FORWARD)); safe(&b.motor);
    puts("PASS enable lease and pulse expiry across uint32 wrap");
    init(&b,0); start(&b,10,0);
    m6_bench_step(&b,2,1,WORD(12,M6_REVERSE)); safe(&b.motor);
    m6_bench_step(&b,3,0,WORD(12,M6_REVERSE)); safe(&b.motor);
    m6_bench_step(&b,4,0,WORD(13,M6_ENABLE)); CHECK(b.state==M6_ENABLED);
    m6_bench_step(&b,5,0,WORD(14,M6_REVERSE)); CHECK((GPIOD->output & 7u)==6u);
    m6_bench_step(&b,6,0,WORD(1,M6_STOP)); safe(&b.motor); /* old-seq STOP still wins */
    start(&b,15,7);
    m6_bench_step(&b,9,0,WORD(1,M6_DISABLE)); safe(&b.motor);
    puts("PASS level STOP dominates, release cannot replay, old-seq STOP/DISABLE still stop");
    init(&b,0); start(&b,10,0);
    m6_bench_step(&b,5,0,WORD(9,M6_REVERSE)); CHECK(b.state==M6_PULSE); /* replay ignored */
    m6_bench_step(&b,6,0,WORD(12,M6_REVERSE)); safe(&b.motor); /* live reversal disarms */
    m6_bench_step(&b,7,0,WORD(13,99)); CHECK(b.reason==M6_INVALID); safe(&b.motor);
    start(&b,14,8);
    m6_bench_step(&b,11,0,WORD(0xFFFFFFu,M6_STOP)); safe(&b.motor);
    m6_bench_step(&b,12,0,WORD(1,M6_ENABLE)); safe(&b.motor); /* no sequence wrap */
    puts("PASS duplicate/reordered commands cannot refresh pulse, bad/reverse requests disarm");
    reset_hal(); CHECK(m6_bench_init(&b,false,0)); start(&b,1,0);
    CHECK(b.motor.running && rises==0 && (GPIOD->output & GPIO_PIN_2)==0);
    CHECK(m6_bench_init(&b,false,20)); safe(&b.motor); CHECK(b.last_sequence==0);
    reset_hal(); fail_call=1; CHECK(!m6_bench_init(&b,true,0));
    fail_call=0;
    m6_bench_step(&b,1,0,WORD(1,M6_ENABLE)); CHECK(b.state==M6_FAULT); safe(&b.motor);
    m6_bench_step(&b,2,0,WORD(2,M6_STOP)); CHECK(b.state==M6_FAULT); safe(&b.motor);
    CHECK(m6_bench_init(&b,true,3)); safe(&b.motor);
    start(&b,1,4); b.state=(m6_state_t)99;
    m6_bench_step(&b,6,0,WORD(2,M6_FORWARD));
    CHECK(b.state==M6_FAULT && b.reason==M6_INVALID); safe(&b.motor);
    m6_bench_step(NULL,0,0,0); safe(NULL);
    puts("PASS signal-only never raises STBY, init/reset/fault cannot auto-run");
    printf("RESULT: M6 motor host PASS, %u checks (HAL/time mocked, NOT hardware)\n",checks);
    return 0;
}
