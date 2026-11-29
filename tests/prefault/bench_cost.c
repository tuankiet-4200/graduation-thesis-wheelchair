#define _POSIX_C_SOURCE 200809L
#include "prefault_trace.h"
#include <stdio.h>
#include <time.h>
static uint32_t tick;
static volatile uint32_t sink;
static uint64_t ns(void)
{ struct timespec t; (void)clock_gettime(CLOCK_MONOTONIC,&t); return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec; }
#if STM32_PREFAULT_TRACE
static uint32_t ms(void *p) { (void)p; return tick; }
/* Host-only backend: reader units are ns, not DWT/ARM cycles. */
static uint32_t counter(void *p) { (void)p; return (uint32_t)ns(); }
#endif
int main(void)
{
    PFT_INIT(((pft_port_t){counter,ms,NULL}));
    const uint32_t n=100000;
    uint64_t start=ns();
    for(uint32_t i=0;i<n;++i) {
        tick=i/100u; sink=i;
        PFT_CALL(pft_event(tick,i,PFT_UART));
    }
    uint64_t elapsed=ns()-start;
    printf("HOST benchmark trace=%u hooks=%u total_ns=%llu sink=%u",
        (unsigned)STM32_PREFAULT_TRACE,n,(unsigned long long)elapsed,(unsigned)sink);
#if STM32_PREFAULT_TRACE
    printf(" body_max_host_ns=%u",g_prefault_trace.cost_max_cycles);
#endif
    puts(" (NOT ARM/DWT WCET)"); return 0;
}
