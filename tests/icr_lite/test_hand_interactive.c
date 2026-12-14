/* Unchanged actual Hand/Bridge/STM32 core, frame codec, fake input/link only. */
#define main retained_lite_main
#include "test_lite.c"
#undef main
int main(void)
{
    boot();
    for(uint8_t d=1;d<=4;++d){
        start(d);uint32_t n=r.starts;
        gesture=0;step(120);CHECK(!h.active && !r.authorized);
        gesture=(uint8_t)(d%4u+1u);step(120);
        CHECK(!h.active && !r.authorized && r.starts==n); /* Held through Neutral cannot rearm. */
        release();CHECK(r.state==ICR_READY);
    }
    start(1);uint32_t n=r.starts;
    high=true;step(1);CHECK(!h.active && !r.authorized);
    gesture=0;step(160);start(2);CHECK(r.starts==n+1);
    n=r.starts;icr_stop_local(&r);step(160);
    CHECK(!h.active && !r.authorized && r.starts==n); /* Mode/expiry epoch retirement. */
    gesture=1;step(120);CHECK(!r.authorized);
    release();start(3);CHECK(r.starts==n+1);
    printf("PASS actual Hand interactive: Neutral/release/retired session need fresh release+Neutral+press; %u checks, no resets between four directions\n",checks);
    return 0;
}
