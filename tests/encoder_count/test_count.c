#include "encoder_count.h"
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>
static uint32_t checks;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x); exit(1); } } while (0)
int main(void)
{
    encoder_count_t c = {0};
    CHECK(encoder_count_reset(NULL,32,0)==EC_ARGUMENT);
    CHECK(encoder_count_sample(NULL,0)==EC_ARGUMENT);
    CHECK(encoder_count_sample(&c,0)==EC_NOT_INITIALIZED);
    CHECK(encoder_count_reset(&c,0,0)==EC_ARGUMENT);
    CHECK(encoder_count_reset(&c,64,0)==EC_ARGUMENT);
    CHECK(encoder_count_reset(&c,16,65536)==EC_RAW_RANGE);
    CHECK(!c.initialized);
    puts("PASS invalid arguments, widths, initialization");
    for (uint8_t width=16;width<=32;width=(uint8_t)(width+16u)) {
        uint64_t mod=UINT64_C(1)<<width;
        uint32_t top=(uint32_t)(mod-1u), half=(uint32_t)(mod/2u);
        CHECK(encoder_count_reset(&c,width,100)==EC_OK);
        CHECK(c.position==0 && c.delta==0);
        CHECK(encoder_count_sample(&c,100)==EC_OK && c.delta==0 && c.position==0);
        CHECK(encoder_count_sample(&c,110)==EC_OK && c.delta==10 && c.position==10);
        CHECK(encoder_count_sample(&c,105)==EC_OK && c.delta==-5 && c.position==5);
        CHECK(encoder_count_reset(&c,width,top-1u)==EC_OK);
        CHECK(encoder_count_sample(&c,1)==EC_OK && c.delta==3 && c.position==3);
        CHECK(encoder_count_sample(&c,top-1u)==EC_OK && c.delta==-3 && c.position==0);
        CHECK(encoder_count_reset(&c,width,0)==EC_OK);
        CHECK(encoder_count_sample(&c,half-1u)==EC_OK && c.delta==(int32_t)(half-1u));
        CHECK(encoder_count_reset(&c,width,0)==EC_OK);
        CHECK(encoder_count_sample(&c,half+1u)==EC_OK && c.delta==-(int32_t)(half-1u));
        CHECK(encoder_count_reset(&c,width,0)==EC_OK);
        CHECK(encoder_count_sample(&c,half)==EC_HALF_RANGE);
        CHECK(c.delta==0 && c.position==0 && c.previous==0);
        CHECK(encoder_count_sample(&c,1)==EC_HALF_RANGE); /* sticky */
        CHECK(encoder_count_reset(&c,width,half)==EC_OK);
        CHECK(encoder_count_sample(&c,0)==EC_HALF_RANGE);
        CHECK(encoder_count_reset(&c,width,100)==EC_OK);
        c.position=INT64_MAX-2;
        CHECK(encoder_count_sample(&c,102)==EC_OK && c.position==INT64_MAX);
        CHECK(encoder_count_sample(&c,103)==EC_POSITION_OVERFLOW);
        CHECK(c.position==INT64_MAX && c.delta==0 && c.previous==102);
        CHECK(encoder_count_sample(&c,101)==EC_POSITION_OVERFLOW);
        CHECK(encoder_count_reset(&c,width,100)==EC_OK);
        c.position=INT64_MIN+2;
        CHECK(encoder_count_sample(&c,98)==EC_OK && c.position==INT64_MIN);
        CHECK(encoder_count_sample(&c,97)==EC_POSITION_OVERFLOW);
        CHECK(c.position==INT64_MIN && c.delta==0 && c.previous==98);
        CHECK(encoder_count_reset(&c,width,top-5u)==EC_OK);
        int64_t expected=0;
        uint32_t raw=top-5u;
        for (uint32_t i=0;i<10000;++i) {
            int32_t delta=i%2u==0 ? 7 : -3;
            uint64_t next=(uint64_t)raw+mod;
            next=delta>0 ? next+7u : next-3u;
            raw=(uint32_t)(next%mod); expected+=delta;
            CHECK(encoder_count_sample(&c,raw)==EC_OK);
            CHECK(c.delta==delta && c.position==expected);
            CHECK(encoder_count_sample(&c,raw)==EC_OK && c.delta==0 && c.position==expected);
        }
        CHECK(encoder_count_reset(&c,width,raw)==EC_OK && c.position==0 && c.delta==0);
    }
    CHECK(encoder_count_reset(&c,16,1)==EC_OK);
    CHECK(encoder_count_sample(&c,65536)==EC_RAW_RANGE && c.position==0);
    CHECK(encoder_count_sample(&c,2)==EC_RAW_RANGE);
    CHECK(encoder_count_reset(&c,32,UINT32_MAX)==EC_OK && c.position==0);
    puts("PASS no movement, signs, 16/32 wrap, half-range, int64 limits, reset and repeated samples");
    printf("RESULT: encoder count PASS, %u checks (host only)\n",checks);
    return 0;
}
