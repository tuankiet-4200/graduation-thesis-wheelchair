#include "triple_click.h"
#include <stddef.h>
void tc_defaults(tc_config_t *c){if(c)*c=(tc_config_t){60,400,60,600,2000};}
bool tc_init(tc_t *t,const tc_config_t *c)
{
    if(!t||!c)return false;
    *t=(tc_t){0};mb_reset(&t->button);
    if(c->press_min_ms<MB_DEBOUNCE_MS||c->press_max_ms<c->press_min_ms||
       c->gap_min_ms<MB_DEBOUNCE_MS||c->gap_max_ms<c->gap_min_ms||
       c->total_ms<c->press_max_ms||c->total_ms>=UINT32_C(0x80000000))return false;
    t->config=*c;t->configured=true;return true;
}
static void cancel(tc_t *t)
{t->clicks=0;t->pending_release=false;mb_reset(&t->button);
 if(t->manual_reserved)t->cooldown=true;}
static void diag(tc_t *t,tc_edge_t edge,tc_reason_t reason,uint32_t now,
                 uint32_t press,uint32_t gap,uint32_t total,uint8_t clicks)
{
    t->diagnostic=(tc_diag_t){now,press,gap,total,clicks,edge,reason};
    t->diagnostic_ready=true;
}
bool tc_diag_take(tc_t *t,tc_diag_t *out)
{
    if(!t||!out||!t->diagnostic_ready)return false;
    *out=t->diagnostic;t->diagnostic_ready=false;return true;
}
const char *tc_edge_name(tc_edge_t e)
{
    switch(e){case TC_PRESS:return "PRESS";case TC_RELEASE:return "RELEASE";
        case TC_REJECT:return "REJECT";}return "INVALID";
}
const char *tc_reason_name(tc_reason_t r)
{
    switch(r){
    case TC_OK:return "OK";case TC_COMPLETE:return "COMPLETE";
    case TC_ELIGIBILITY_LOST:return "ELIGIBILITY_LOST";
    case TC_CLOCK_REVERSED:return "CLOCK_REVERSED";
    case TC_TOTAL_EXPIRED:return "TOTAL_EXPIRED";case TC_GAP_EXPIRED:return "GAP_EXPIRED";
    case TC_GAP_SHORT:return "GAP_SHORT";case TC_GAP_LONG:return "GAP_LONG";
    case TC_PRESS_SHORT:return "PRESS_SHORT";case TC_PRESS_LONG:return "PRESS_LONG";
    case TC_RELEASE_BOUNCE:return "RELEASE_BOUNCE";
    }return "INVALID";
}
static bool step(tc_t *t,bool high,bool neutral,bool manual,bool safe,uint32_t now)
{
    if(!t||!t->configured)return false;
    t->manual_prepare=t->manual_commit=t->manual_cancel=false;
    t->diagnostic_ready=false;
    if(t->clock_set&&(uint32_t)(now-t->last_now)>=UINT32_C(0x80000000)){
        diag(t,TC_REJECT,TC_CLOCK_REVERSED,now,0,0,0,t->clicks);
        cancel(t);t->clock_set=false;return false;
    }
    t->clock_set=true;t->last_now=now;
    if(!(manual?safe:neutral)){
        t->manual_cancel=t->manual_reserved;t->manual_reserved=false;
        if(t->clicks||t->pending_release||t->button.state==MB_HELD||
           (t->button.state==MB_RELEASED&&t->button.timing)){
            uint32_t press=now-(t->button.state==MB_RELEASED?t->button.since_ms:t->press_low);
            diag(t,TC_REJECT,TC_ELIGIBILITY_LOST,now,press,0,t->clicks?now-t->first_low:press,t->clicks);
        }
        cancel(t);return false;
    }
    if(t->cooldown){
        if(manual && !t->manual_committed)t->manual_cancel=true;
        if(!high)t->last_high=now;
        if(!high||(uint32_t)(now-t->last_high)<=t->config.gap_max_ms)return false;
        t->manual_reserved=false;t->manual_committed=false;t->cooldown=false;cancel(t);
    }
    bool third_hold=manual && t->clicks==2 && t->button.state==MB_HELD;
    if(t->clicks&&!third_hold&&(uint32_t)(now-t->first_low)>t->config.total_ms){
        diag(t,TC_REJECT,TC_TOTAL_EXPIRED,now,0,now-t->last_high,now-t->first_low,t->clicks);
        cancel(t);
    }else if(t->clicks&&high&&t->button.state!=MB_HELD&&!t->pending_release&&
             (uint32_t)(now-t->last_high)>t->config.gap_max_ms){
        diag(t,TC_REJECT,TC_GAP_EXPIRED,now,0,now-t->last_high,now-t->first_low,t->clicks);
        cancel(t);
    }
    mb_event_t e=mb_poll(&t->button,high,now);
    if(e.pressed){
        t->press_low=t->button.since_ms;
        uint32_t gap=t->clicks?t->press_low-t->last_high:0;tc_reason_t reason=TC_OK;
        if(t->clicks){
            if(gap<t->config.gap_min_ms){reason=TC_GAP_SHORT;t->clicks=0;}
            else if(gap>t->config.gap_max_ms){reason=TC_GAP_LONG;t->clicks=0;}}
        if(!t->clicks)t->first_low=t->press_low;
        if(!t->clicks)t->mode_prefix=neutral;
        if(manual && t->clicks==2){t->manual_reserved=true;t->manual_prepare=true;t->manual_committed=false;}
        diag(t,TC_PRESS,reason,now,now-t->press_low,gap,now-t->first_low,t->clicks);
    }
    if(manual && !neutral)t->mode_prefix=false;
    if(manual && t->manual_reserved && !high &&
       (uint32_t)(now-t->press_low)>=3000u+MB_DEBOUNCE_MS){
        t->manual_commit=t->manual_committed=true;t->clicks=0;t->cooldown=true;t->last_high=now;
        return false;
    }
    if(e.released){
        if(manual && t->manual_reserved)t->manual_cancel=true;
        uint32_t press=now-t->press_low;t->last_high=now;
        if(press<t->config.press_min_ms||press>t->config.press_max_ms){
            diag(t,TC_REJECT,press<t->config.press_min_ms?TC_PRESS_SHORT:TC_PRESS_LONG,
                 now,press,0,now-t->first_low,t->clicks);cancel(t);return false;}
        t->pending_release=true;
    }
    if(t->pending_release){
        if(!high){diag(t,TC_REJECT,TC_RELEASE_BOUNCE,now,0,0,now-t->first_low,t->clicks);cancel(t);return false;}
        if((uint32_t)(now-t->last_high)>=MB_DEBOUNCE_MS){
            t->pending_release=false;++t->clicks;
            diag(t,TC_RELEASE,t->clicks==3?TC_COMPLETE:TC_OK,now,
                 t->last_high-t->press_low,0,now-t->first_low,t->clicks);
            if(t->clicks==3){
                bool good=(uint32_t)(now-t->first_low)<=t->config.total_ms && (!manual || t->mode_prefix);
                t->clicks=0;t->cooldown=true;t->last_high=now;return good;
            }
        }
    }
    return false;
}
bool tc_step(tc_t *t,bool high,bool neutral,uint32_t now)
{return step(t,high,neutral,false,false,now);}
bool tc_manual_step(tc_t *t,bool high,bool neutral,bool safe,uint32_t now)
{return step(t,high,neutral,true,safe,now);}
