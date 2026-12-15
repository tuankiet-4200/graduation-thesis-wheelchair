/* Actual UART/core/Motion/Monitor/PI; only registers/HAL and execution costs
 * are modeled. Operation counts and modeled time are NOT STM32 WCET. */
#define HAND_V2_PLATFORM_MAIN retained_v2_main
#define HAL_GetTick fixture_get_tick
#include "test_hand_v2_platform.c"
#undef HAL_GetTick
static unsigned restrictions,pi_stops,parsed,step_calls,publish_calls;
static bool model,inject,expect_off,stop_seen;
static unsigned injection_at;
static const char *scenario;
static uint32_t fraction,non_rx_ms=3;
static icr_runtime_t *actual;
static void charge(uint32_t us)
{if(model){fraction+=us;now+=fraction/1000u;fraction%=1000u;}}
uint32_t HAL_GetTick(void){return fixture_get_tick();}
static void outputs_off(void)
{CHECK(!TIM4->CCR1 && !TIM4->CCR2 && !(GPIOD->output&GPIO_PIN_2));}
void __real_icr_motion_hw_restrict(icr_runtime_t *,uint32_t);
void __wrap_icr_motion_hw_restrict(icr_runtime_t *r,uint32_t at)
{actual=r;++restrictions;charge(65);__real_icr_motion_hw_restrict(r,at);}
void __real_pi_speed_stop(pi_speed_t *);
void __wrap_pi_speed_stop(pi_speed_t *p)
{++pi_stops;charge(10);__real_pi_speed_stop(p);}
void __real_icr_motion_hw_step(icr_runtime_t *,uint32_t);
void __wrap_icr_motion_hw_step(icr_runtime_t *r,uint32_t at)
{
    if(expect_off || stop_seen)outputs_off();
    ++step_calls;charge(non_rx_ms*1000u-1000u);__real_icr_motion_hw_step(r,at);
}
void __real_icr_motion_hw_publish(const icr_stm32_status_t *);
void __wrap_icr_motion_hw_publish(const icr_stm32_status_t *s)
{++publish_calls;charge(1000);__real_icr_motion_hw_publish(s);}
int __real_icr_parse(icr_parser_t *,uint8_t,uint32_t,icr_packet_t *);
int __wrap_icr_parse(icr_parser_t *parser_value,uint8_t byte,uint32_t at,icr_packet_t *p)
{
    if(expect_off || stop_seen)outputs_off();
    ++parsed;charge(10);
    int result=__real_icr_parse(parser_value,byte,at,p);
    if(inject && parsed==injection_at){
        inject=false;
        if(!strcmp(scenario,"inconsistent")){
            CHECK(!actual->authorized);TIM4->CCR1=160;TIM4->CCR2=100;
            GPIOD->output|=GPIO_PIN_2;
        }else if(!strcmp(scenario,"fault"))icr_fault(actual,ICR_TRANSPORT);
        else if(!strcmp(scenario,"revoke"))icr_stop_local(actual);
        else if(!strcmp(scenario,"uart")){uart.ErrorCode=HAL_UART_ERROR_FE;HAL_UART_ErrorCallback(&uart);}
        else if(!strcmp(scenario,"proof"))now=actual->beacon+ICR_DEADLINE_MS;
        else CHECK(0);
        expect_off=true; /* Must be off before next byte/feedback, not next loop. */
    }
    if(result>0 && p->type==ICR_STOP)stop_seen=true;
    return result;
}
static void queue_packet(icr_packet_t p,bool corrupt)
{
    uint8_t wire[ICR_FRAME_SIZE];CHECK(icr_frame(&p,wire)==sizeof wire);
    if(corrupt)wire[20]^=1;
    for(unsigned j=0;j<sizeof wire;++j){*rx=wire[j];HAL_UART_RxCpltCallback(&uart);}
}
static icr_packet_t released(uint32_t sequence)
{
    return (icr_packet_t){.type=ICR_COMMAND,.source=ICR_HAND,.bridge=33,.hand=44,
        .session=g_icr_stm32.runtime.session,.beacon=now,.seq=sequence,.flags=ICR_VALID};
}
static void boot_idle(uint32_t origin)
{now=origin;icr_stm32_init(&uart);icr_stm32_step();}
static void reset_counts(void)
{restrictions=pi_stops=parsed=step_calls=publish_calls=0;fraction=0;}
int main(int argc,char **argv)
{
    CHECK(argc==2);scenario=argv[1];
    if(!strcmp(scenario,"work") || !strcmp(scenario,"cycle") || !strcmp(scenario,"wrap")){
        uint32_t origin=!strcmp(scenario,"wrap")?UINT32_MAX-8u:0u;boot_idle(origin);
        icr_packet_t packets[2]={{.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=33},released(1)};
        for(unsigned k=0;k<2;++k){
            uint8_t wire[ICR_FRAME_SIZE];CHECK(icr_frame(&packets[k],wire)==sizeof wire);
            for(unsigned j=0;j<sizeof wire;++j){now=origin+(k*ICR_FRAME_SIZE+j)*10000u/115200u;*rx=wire[j];HAL_UART_RxCpltCallback(&uart);}
        }
        /* Zero-cost characterization keeps the observed17ms service scenario.
         * With modeled cost, start at9ms (wire complete) to isolate whole-cycle
         * overrun from the independently tested residence failure. */
        uint32_t service_at=!strcmp(scenario,"cycle")?9u:17u;
        now=origin+service_at;uint32_t soft=g_icr_stm32.runtime.comm_soft;
        reset_counts();model=!strcmp(scenario,"cycle");
        icr_stm32_step();uint32_t first_ms=now-(origin+service_at);
        unsigned first_restrict=restrictions,first_pi=pi_stops;
#if OPTION_C
        CHECK(g_icr_stm32.rx_bytes==64 && parsed==64 && restrictions<10 && pi_stops<40);
        CHECK(!g_icr_stm32.rx_tail_batches && !g_icr_stm32.rx_tail_bytes);
        ++now;icr_stm32_step();CHECK(g_icr_stm32.rx_bytes==98);
        CHECK(g_icr_stm32.runtime.accepted==1 && g_icr_stm32.runtime.released);
        CHECK(g_icr_stm32.runtime.comm_soft==soft && g_icr_stm32.max_slice==64);
        CHECK(g_icr_stm32.rx_oldest_age_max<=20 && step_calls==2 && publish_calls==2);
#else
        CHECK(g_icr_stm32.rx_bytes==98 && parsed==98 && restrictions>=196 && pi_stops>=392);
        ++now;icr_stm32_step();
        if(model)CHECK(g_icr_stm32.runtime.comm_soft==soft+1 && g_icr_stm32.runtime.comm_cause==ICR_C_SERVICE);
#endif
        outputs_off();
        printf("PASS OPTION_C=%u HOST first slice bytes=%u restriction=%u PI-stop=%u modeled_ms=%u service_at=%u (65us/restrict,10us/PI-stop,10us/parse,nonRX%ums); second step included; NOT MCU WCET\n",OPTION_C,OPTION_C?64u:98u,first_restrict,first_pi,first_ms,service_at,non_rx_ms);
        printf("  two-step total restriction=%u PI-stop=%u parsed=%u bytes=%u feedback=%u publish=%u\n",restrictions,pi_stops,parsed,g_icr_stm32.rx_bytes,step_calls,publish_calls);
    }else if(!strcmp(scenario,"sustained") || !strcmp(scenario,"burst")){
        boot_idle(0);model=true;
        unsigned batches=!strcmp(scenario,"burst")?5u:2u;
        for(unsigned cycle=0;cycle<100;++cycle){
            uint32_t before=g_icr_stm32.rx_bytes,soft=g_icr_stm32.runtime.comm_soft;
            for(unsigned j=0;j<batches;++j)queue_packet(released(cycle*batches+j+1),false);
            unsigned loops=0;
            while(g_icr_stm32.rx_bytes-before<batches*ICR_FRAME_SIZE){
                ++now;uint32_t bytes=g_icr_stm32.rx_bytes;icr_stm32_step();
                CHECK(g_icr_stm32.rx_bytes-bytes<=64 && ++loops<=4);
                CHECK(g_icr_stm32.runtime.comm_soft==soft);outputs_off();
            }
        }
        CHECK(g_icr_stm32.runtime.accepted==100*batches && !g_icr_stm32.overflows);
        CHECK(g_icr_stm32.max_slice==64 && step_calls>=200 && publish_calls==step_calls);
        printf("PASS bounded modeled full-cycle traffic packets=%u loops=%u residence_max=%u service_max=%u; NOT MCU WCET\n",100*batches,step_calls,g_icr_stm32.rx_oldest_age_max,g_icr_stm32.service_gap_max);
    }else if(!strcmp(scenario,"residence") || !strcmp(scenario,"service") || !strcmp(scenario,"background")){
        boot_idle(0);queue_packet((icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=33},false);queue_packet(released(1),false);
        now=17;icr_stm32_step();CHECK(g_icr_stm32.rx_bytes==64);
        if(!strcmp(scenario,"residence"))now+=17;
        else if(!strcmp(scenario,"service"))now+=21;
        else {model=true;non_rx_ms=22;icr_stm32_step();CHECK(now>=39);model=false;}
        icr_stm32_step();outputs_off();
        CHECK(g_icr_stm32.runtime.comm_cause==(!strcmp(scenario,"residence")?ICR_C_RESIDENCE:ICR_C_SERVICE));
        CHECK(g_icr_stm32.runtime.comm_soft && !g_icr_stm32.runtime.authorized);
        puts("PASS genuine residence/service/background overrun remains visible and fail-closed");
    }else if(!strcmp(scenario,"overflow")){
        boot_idle(0);
        for(unsigned j=0;j<256;++j){*rx=0x55;HAL_UART_RxCpltCallback(&uart);}
        icr_stm32_step();outputs_off();
        CHECK(g_icr_stm32.overflows==1 && g_icr_stm32.runtime.fault==ICR_TRANSPORT);
        CHECK(g_icr_stm32.max_slice<=64 && !g_icr_stm32.runtime.authorized);
        puts("PASS fixed255-usable ring overflow remains hard fail-closed, bounded work");
    }else if(!strcmp(scenario,"inconsistent")){
        boot_idle(0);reset_counts();inject=true;injection_at=10;
        queue_packet(released(1),false);icr_stm32_step();outputs_off();CHECK(!inject && restrictions<10);
        puts("PASS unexpected unauthorized physical CCR/STBY inhibited within byte boundary");
    }else if(!strcmp(scenario,"recovery")){
        boot_idle(0);
        for(unsigned cycle=0;cycle<3;++cycle){
            queue_packet(released(cycle+1),false);icr_stm32_step();
            uint64_t epoch=g_icr_stm32.runtime.session;
            now+=21;icr_stm32_step();outputs_off();CHECK(g_icr_stm32.runtime.session==epoch+1);
            CHECK(g_icr_stm32.runtime.comm_soft==cycle+1 && !g_icr_stm32.runtime.hand_control);
            icr_stm32_step();CHECK(g_icr_stm32.runtime.session==epoch+1);
        }
        CHECK(g_icr_stm32.runtime.comm_resyncs==2 && !g_icr_stm32.runtime.starts);
        puts("PASS repeated runtime recovery/session retirement, deduplication, no restart");
    }else{
        boot_v2();uint32_t starts=g_b2_status.starts;
        icr_runtime_t r=g_icr_stm32.runtime;
        icr_packet_t p={.type=ICR_COMMAND,.source=ICR_HAND,.bridge=33,.hand=44,
            .session=r.session,.seq=r.seq+1,.intent=r.intent,.flags=7,.command=1,.beacon=now};
        reset_counts();
        if(!strcmp(scenario,"stop_queue") || !strcmp(scenario,"stop_partial")){
            if(!strcmp(scenario,"stop_queue"))queue_packet((icr_packet_t){.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=33},false);
            else {for(unsigned j=0;j<13;++j){*rx=0x55;HAL_UART_RxCpltCallback(&uart);}}
            queue_packet((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND},false);queue_packet(p,false);
            icr_stm32_step();CHECK(g_icr_stm32.rx_bytes && parsed<=64);
            ++now;icr_stm32_step();stopped();CHECK(stop_seen);
            ++now;icr_stm32_step();stopped();CHECK(g_b2_status.starts==starts);
        }else if(!strcmp(scenario,"crc")){
            queue_packet(p,true);icr_stm32_step();stopped();CHECK(g_icr_stm32.parse_errors);
        }else{
            inject=true;injection_at=20;queue_packet(p,false);icr_stm32_step();
            CHECK(!inject);stopped();
            if(!strcmp(scenario,"proof"))CHECK(g_icr_stm32.runtime.comm_cause==ICR_C_PROOF);
            if(!strcmp(scenario,"fault"))CHECK(g_icr_stm32.runtime.fault==ICR_TRANSPORT);
        }
        expect_off=stop_seen=false;
        gesture=0;advance(300,0,0);gesture=1;advance(100,0,0);stopped();CHECK(g_b2_status.starts==starts);
        printf("PASS active byte/packet inhibition %s; no stale held restart\n",scenario);
    }
    return 0;
}
