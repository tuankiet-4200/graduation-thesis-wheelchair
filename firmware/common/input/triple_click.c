#include "triple_click.h"
#include <stddef.h>
void tc_defaults(tc_config_t *c){if(c)*c=(tc_config_t){60,250,80,350,1500};}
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
{t->clicks=0;t->pending_release=false;mb_reset(&t->button);}
bool tc_step(tc_t *t,bool high,bool neutral,uint32_t now)
{
    if(!t||!t->configured)return false;
    if(t->clock_set&&(uint32_t)(now-t->last_now)>=UINT32_C(0x80000000)){
        cancel(t);t->clock_set=false;return false;
    }
    t->clock_set=true;t->last_now=now;
    if(!neutral){cancel(t);return false;}
    if(t->cooldown){
        if(!high)t->last_high=now;
        if(!high||(uint32_t)(now-t->last_high)<=t->config.gap_max_ms)return false;
        t->cooldown=false;cancel(t);
    }
    if(t->clicks&&((uint32_t)(now-t->first_low)>t->config.total_ms||
       (high&&t->button.state!=MB_HELD&&!t->pending_release&&(uint32_t)(now-t->last_high)>t->config.gap_max_ms)))cancel(t);
    mb_event_t e=mb_poll(&t->button,high,now);
    if(e.pressed){
        t->press_low=t->button.since_ms;
        if(t->clicks){uint32_t gap=t->press_low-t->last_high;
            if(gap<t->config.gap_min_ms||gap>t->config.gap_max_ms)t->clicks=0;}
        if(!t->clicks)t->first_low=t->press_low;
    }
    if(e.released){
        uint32_t press=now-t->press_low;t->last_high=now;
        if(press<t->config.press_min_ms||press>t->config.press_max_ms){cancel(t);return false;}
        t->pending_release=true;
    }
    if(t->pending_release){
        if(!high){cancel(t);return false;}
        if((uint32_t)(now-t->last_high)>=MB_DEBOUNCE_MS){
            t->pending_release=false;++t->clicks;
            if(t->clicks==3){
                bool good=(uint32_t)(now-t->first_low)<=t->config.total_ms;
                t->clicks=0;t->cooldown=true;t->last_high=now;return good;
            }
        }
    }
    return false;
}
