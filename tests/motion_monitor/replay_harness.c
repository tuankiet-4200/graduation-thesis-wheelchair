/* Text protocol generated from the original trace decoder; no hardware access.
 * One process = one source trial/configuration. All detector math is actual C. */
#include "motion_monitor.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
int main(void)
{
    mm_t m; mm_config_t c=mm_defaults(); float tr,tl;
    if (scanf("%" SCNu32 " %" SCNu32 " %f %f %f",&c.startup_timeout_ms,&c.mismatch_grace_ms,&c.mismatch_rpm,&tr,&tl)!=5) return 2;
    if (!mm_init(&m,&c)) return 3;
    bool begun=false;
    mm_input_t in={.target_rpm={tr,tl},.run_generation=1u,.acquisition_epoch=1u};
    uint32_t active,valid; int64_t now,sample;
    unsigned rows=0;
    while (scanf("%" SCNd64 " %" SCNd64 " %" SCNu32 " %" SCNu32 " %" SCNd64 " %" SCNd64 " %f %f %" SCNu32 " %" SCNu32,
        &now,&sample,&in.sample_id[0],&in.sample_id[1],&in.position[0],&in.position[1],
        &in.measured_rpm[0],&in.measured_rpm[1],&active,&valid)==10) {
        /* Offset permits pre-START acquisition times without signed/unsigned UB.
         * Original records are not interpolated or moved relative to START. */
        if (now<0 || sample < -100 || now>INT32_MAX || sample>INT32_MAX) return 4;
        in.now_ms=(uint32_t)(now+1000); in.sample_ms[0]=in.sample_ms[1]=(uint32_t)(sample+1000);
        in.drive_permit=active!=0u; in.upstream_feedback_ok=valid!=0u;
        ++rows;
        if (!begun) {
            if (now!=0 || !in.drive_permit || !mm_begin(&m,&in)) return 5;
            begun=true;
        }
        mm_output_t out;
        mm_status_t status=mm_update(&m,&in,&out);
        if (status!=MM_OK) {
            fprintf(stderr,"C rejection status%d at%" PRId64 "\n",(int)status,now); return 6;
        }
        if (!in.drive_permit || out.state==MM_FAULT_LATCHED) break;
    }
    if (!begun) return 7;
    mm_output_t out; if (!mm_get(&m,&out)) return 8;
    int64_t at=out.state==MM_FAULT_LATCHED ? (int64_t)(out.trip_ms-out.start_ms) : -1;
    printf("%d %" PRIu32 " %" PRId64 " %" PRIu32 " %" PRId64 " %" PRId64 " %u\n",
        (int)out.reason,out.wheel_mask,at,out.confirmed_mask,
        (out.confirmed_mask&1u)!=0u ? (int64_t)m.wheel[0].confirmed_ms : -1,
        (out.confirmed_mask&2u)!=0u ? (int64_t)m.wheel[1].confirmed_ms : -1,rows);
    return 0;
}
