/* Actual Hand entry + actual ICR runtime; SDK, calibrated mailbox and wire fake.
 * GPIO scripts exercise held input across TX interruption and fresh rearming. */
#include "../icr_bridge/idf_shim.h"
#define CONFIG_HAND_MPU6050_ENABLED 1
#define CONFIG_HAND_GESTURE_ENABLED 1
#define CONFIG_HAND_GESTURE_MAPPING_VERIFIED 1
#define GPIO_NUM_27 27
#define GPIO_MODE_INPUT 1
#define GPIO_PULLUP_ENABLE 1
#define GPIO_PULLDOWN_DISABLE 0
#define GPIO_INTR_DISABLE 0
typedef struct { uint64_t pin_bit_mask;int mode,pull_up_en,pull_down_en,intr_type; } gpio_config_t;
esp_err_t gpio_config(const gpio_config_t *);
int gpio_get_level(int);
#include "icr.h"
#include "hand_control_input.h"
#include <assert.h>
#include <setjmp.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include "../../firmware/esp32_hand/main/app_icr.c"
static jmp_buf done;
static const char *scenario;
static uint32_t tick=1,first_timeout;
static unsigned checks,stops,commands,interrupt_at=100;
static bool emitted,radio_ok=true,api_failed;
static icr_runtime_t sink;
static hand_gesture_t classifier;
static hc_icr_diag_t diag;
static bool diag_present;

volatile rl_status_t g_rf_link_status;
#define CHECK(x) do { ++checks;if(!(x)) { fprintf(stderr,"FAIL %s:%d %s tick=%lu\n",scenario,__LINE__,#x,(unsigned long)tick);assert(x); } } while(0)
QueueHandle_t xQueueCreateStatic(unsigned n,unsigned size,uint8_t *bytes,StaticQueue_t *control)
{ CHECK(n==1 && size==sizeof diag && bytes && control);return &diag; }
int xQueueOverwrite(QueueHandle_t q,const void *p)
{ CHECK(q==&diag);memcpy(&diag,p,sizeof diag);diag_present=true;return pdTRUE; }
int xQueuePeek(QueueHandle_t q,void *p,unsigned wait)
{ CHECK(q==&diag && !wait);if(!diag_present)return 0;memcpy(p,&diag,sizeof diag);return pdTRUE; }
static bool is(const char *s) { return strcmp(scenario,s)==0; }
static bool classified(void) { return strncmp(scenario,"classifier_",11)==0; }
static bool special(void) { return classified() || is("invalid_idle"); }
static bool high_input(void)
{ return classified()?(tick<200 || (tick>=1700 && tick<2200) || tick>=3000):
    (is("invalid_idle") || tick<40 || (tick>=200 && tick<240)); }
static uint8_t direction(void)
{ return is("classifier_forward")?1u:is("classifier_backward")?2u:is("classifier_left")?3u:4u; }
int64_t esp_timer_get_time(void) { return (int64_t)tick*1000; }
void bootloader_random_enable(void) {}
void bootloader_random_disable(void) {}
void esp_fill_random(void *p,size_t n) { uint64_t id=30;CHECK(n==sizeof id);memcpy(p,&id,n); }
esp_err_t gpio_config(const gpio_config_t *c) { CHECK(c->pin_bit_mask==(UINT64_C(1)<<27));return ESP_OK; }
int gpio_get_level(int pin) { CHECK(pin==27);return high_input(); }
void mpu6050_bringup_start(void) {}
bool mpu6050_control_read(hc_snapshot_t *s)
{
    if(is("invalid_idle")) {
        *s=(hc_snapshot_t){.state=HG_AMBIGUOUS,.acquired_ms=tick,.have_sample=true,.transitioning=true};return true;
    }
    if(classified()) {
        if(tick%20u==1u) {
            float tilt=0;
            if(tick>=280 && tick<1100) tilt=fminf(20.0f,(float)(tick-280)*0.1f);
            if(tick>=1100 && tick<1700) tilt=20;
            if(tick>=2300 && tick<3000) tilt=fminf(20.0f,(float)(tick-2300)*0.1f);
            float pitch=0,roll=0;
            uint8_t d=direction();
            if(d==1) roll=-tilt;else if(d==2) roll=tilt;else if(d==3) pitch=-tilt;else pitch=tilt;
            if(tick>=1100 && tick<1700) { pitch=20;roll=20; }
            const float rad=0.017453292519943295f;
            hg_sample_t input={.valid=true,.accel_g={-sinf(pitch*rad),sinf(roll*rad)*cosf(pitch*rad),cosf(roll*rad)*cosf(pitch*rad)}};
            (void)hg_update(&classifier,&input,tick,tick);
        }
        *s=hc_capture(&classifier,true,classifier.last_sample_ms);return true;
    }
    hg_state_t gesture=tick<80 || (tick>=200 && tick<280)?HG_NEUTRAL:(tick<200?HG_FORWARD:HG_BACKWARD);
    *s=(hc_snapshot_t){.state=gesture,.acquired_ms=tick,.ready=true,.have_sample=true};return true;
}
bool rl_init(uint8_t peer[6]) { memset(peer,2,6);return true; }
void rl_poll(uint32_t now) { (void)now; }
bool rl_healthy(void) { return radio_ok; }
bool rl_idle(void) { return radio_ok && !g_rf_link_status.tx_suspended; }
bool rl_event(rl_event_t *e,uint32_t now)
{
    if(emitted || !radio_ok || (tick!=1 && tick%40u)) return false;
    emitted=true;icr_packet_t p=icr_status(&sink,now);
    *e=(rl_event_t){.length=ICR_RAW_SIZE,.at_ms=now};CHECK(icr_encode(&p,e->raw));return true;
}
bool rl_send_raw(const uint8_t *raw,size_t n,uint32_t now)
{
    icr_packet_t p;CHECK(rl_idle() && icr_decode(raw,n,&p));
    if(is("api_failure") && !api_failed && tick>=100) {
        api_failed=true;interrupt_at=tick;++g_rf_link_status.suspensions;
        ++g_rf_link_status.send_errors;g_rf_link_status.tx_suspended=true;return false;
    }
    if(p.type==ICR_STOP) ++stops;
    if(p.type==ICR_COMMAND) ++commands;
    (void)icr_receive(&sink,&p,now);
    return true;
}
void vTaskDelay(unsigned n)
{
    CHECK(n==1);icr_tick(&sink,tick);
    hc_icr_diag_t d;CHECK(hc_icr_diag_read(&d) && d.at_ms==tick && d.intent==hand.intent);
    CHECK(d.raw_high==high_input());
    CHECK(sink.output_inhibited);
    if(sink.fault && !first_timeout) first_timeout=tick;
    if(classified()) {
        if(tick==250) CHECK(hand.active && hand.intent==1 && !sink.authorized);
        if(tick==450) CHECK(hand.active && !hand.moved && !sink.authorized);
        if(tick==1000) CHECK(sink.authorized && sink.command==direction() && sink.starts==1);
        if(tick==1600) CHECK(!sink.authorized && !hand.active && sink.stops>=1 && sink.starts==1);
        if(tick==2900) CHECK(sink.authorized && sink.command==direction() && sink.starts==2);
        if(tick==3150) CHECK(!sink.authorized && sink.stops>=2);
    }
    if(!special() && tick==99) CHECK(sink.authorized && sink.starts==1);
    if(!special() && tick>interrupt_at+1 && tick<280 && !is("missing") && !is("integrity")) {
        if(tick>=142) CHECK(!sink.authorized && sink.starts==1);
        if(tick<240) CHECK(!hand.active);
    }
    ++tick;emitted=false;
    if(!special() && tick==100 && !is("api_failure")) {
        g_rf_link_status.suspensions=1;g_rf_link_status.timeouts=1;
        g_rf_link_status.tx_suspended=!is("same_loop");
        if(is("integrity")) { radio_ok=false;g_rf_link_status.fault=true; }
    }
    if(!special() && tick==140 && !is("missing") && !is("integrity")) {
        g_rf_link_status.tx_suspended=false;g_rf_link_status.recovered=1;
    }
    if(tick>=(special()?3200u:360u)) longjmp(done,1);
}
void mock_log(const char *tag,const char *fmt,...) { (void)tag;(void)fmt;CHECK(false); }
int main(int argc,char **argv)
{
    assert(argc==2);scenario=argv[1];
    if(classified()) {
        hg_config_t c=hg_default_config();c.enter_deg=12;c.neutral_deg=6;c.dwell_ms=120;
        c.forward_axis=1;c.forward_sign=-1;c.left_sign=-1;c.mapping_verified=true;
        CHECK(hg_init(&classifier,c));classifier.calibrated=true;
    }
    icr_init(&sink,10);
    icr_packet_t p={.type=ICR_HELLO,.source=ICR_BRIDGE,.bridge=20};CHECK(icr_receive(&sink,&p,0));
    p=(icr_packet_t){.type=ICR_HELLO,.source=ICR_HAND,.session=sink.session,.bridge=20,.hand=30};CHECK(icr_receive(&sink,&p,0));
    if(setjmp(done)==0) app_main();
    if(classified()) {
        CHECK(sink.starts==2 && sink.stops>=2 && !sink.authorized && !sink.fault);
    } else if(is("invalid_idle")) {
        CHECK(!sink.fault && !sink.authorized && sink.accepted>100 && sink.starts==0 && !hand.active);
    } else if(is("missing") || is("integrity")) {
        CHECK(!sink.authorized && sink.fault==ICR_LINK_TIMEOUT && sink.starts==1 && !hand.active);
        CHECK(first_timeout>100 && first_timeout<=280 && stops==0);
    } else {
        CHECK(stops>=1 && !sink.fault && sink.authorized && sink.command==2 && sink.starts==2);
        CHECK(hand.active && commands>5);
    }
    printf("ICR actual Hand entry %s PASS, %u checks; STOP=%u starts=%lu timeout_at=%lu (fake wire/input)\n",
        scenario,checks,stops,(unsigned long)sink.starts,(unsigned long)first_timeout);
    return 0;
}
