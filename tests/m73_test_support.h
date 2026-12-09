#ifndef M73_TEST_SUPPORT_H
#define M73_TEST_SUPPORT_H
#include "wheel_feedback.h"
#include "differential_drive.h"
#include <inttypes.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
static uint64_t checks;
static unsigned cases;
#define CHECK(x) do { ++checks; if (!(x)) { fprintf(stderr,"FAIL %s:%d: %s\n",__FILE__,__LINE__,#x); exit(1); } } while (0)
#define CASE(name) do { ++cases; printf("CASE %s\n",name); } while (0)
#define NEAR(a,b) CHECK(fabs((double)(a)-(double)(b)) <= 1e-12 + 1e-9*fabs((double)(b)))
static inline dd_geometry_t fixture_geometry(void)
{ return (dd_geometry_t){.043,.043,.172,1400,1400}; } /* SYNTHETIC track, not measured. */
static inline wheel_feedback_t feedback(uint32_t t,uint32_t id,int64_t r,int64_t l,int32_t dr,int32_t dl)
{
    wheel_feedback_t f = {{r,dr,t,id,1,0,0},{l,dl,t,id,1,0,0},1};
    return f;
}
static inline void report(const char *suite)
{ printf("PASS %s: %u cases / %" PRIu64 " checks\n",suite,cases,checks); }
#endif
