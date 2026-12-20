/* Bounded observation sideband. No call into control/authority/reset code. */
#include "voice_path_diag.h"
#if VPD_ENABLED
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#ifdef ESP_PLATFORM
#include "lwip/sockets.h"
#else
#include <sys/socket.h>
#include <netinet/in.h>
#endif
volatile vpd_bridge_t g_vpd_bridge={.magic=VPD_MAGIC,.words=sizeof(vpd_bridge_t)/4u};
static int fd=-1;
static bool attempted,used,active,pending;
static uint32_t began,observer_last;
static struct sockaddr_in peer;
static icr_packet_t latest;
static char payload[512]; /* Single loop owner, no new task/heap/logging. */
static vpd_bridge_t baseline,snapshot;
static bool snapshot_taken;

void vpd_bridge_loop(uint32_t now,uint32_t queued,uint32_t depth)
{
    if(g_vpd_bridge.loop_at && now-g_vpd_bridge.loop_at>g_vpd_bridge.loop_gap_max)
        g_vpd_bridge.loop_gap_max=now-g_vpd_bridge.loop_at;
    g_vpd_bridge.loop_at=now;g_vpd_bridge.tick=now;
    if(queued>g_vpd_bridge.uart_pending_max)g_vpd_bridge.uart_pending_max=queued;
    if(depth>g_vpd_bridge.event_depth_max)g_vpd_bridge.event_depth_max=depth;
}
void vpd_bridge_status(const icr_packet_t *p,uint32_t now)
{
    if(p->type==ICR_RESULT){++g_vpd_bridge.result_rx;return;}
    if(p->type!=ICR_STATUS)return;
    if(g_vpd_bridge.status_rx && now-g_vpd_bridge.status_at>g_vpd_bridge.status_gap_max)
        g_vpd_bridge.status_gap_max=now-g_vpd_bridge.status_at;
    ++g_vpd_bridge.status_rx;g_vpd_bridge.status_at=now;g_vpd_bridge.status_beacon=p->beacon;
    g_vpd_bridge.session_lo=(uint32_t)p->session;g_vpd_bridge.session_hi=(uint32_t)(p->session>>32);
    latest=*p;pending=true;
}
void vpd_cause(uint32_t reason,uint32_t now,uint32_t detail)
{
    g_vpd_bridge.cause=reason;g_vpd_bridge.cause_at=now;g_vpd_bridge.cause_detail=detail;
    if(!g_vpd_bridge.first_cause && reason>=VPD_SOURCE && reason!=VPD_RESULT){
        g_vpd_bridge.first_cause=reason;g_vpd_bridge.first_cause_at=now;g_vpd_bridge.first_detail=detail;
    }
}
void vpd_reset(uint32_t now,uint32_t phase,uint32_t bound)
{++g_vpd_bridge.reset_count;g_vpd_bridge.reset_at=now;g_vpd_bridge.reset_phase=phase;g_vpd_bridge.reset_bound=bound;}
void vpd_selected(uint32_t beacon,uint32_t now)
{++g_vpd_bridge.feedback_selected;g_vpd_bridge.last_sent_beacon=beacon;(void)now;}
void vpd_send(int ok,int error,uint32_t now)
{
    if(g_vpd_bridge.control_send && now-g_vpd_bridge.control_at>g_vpd_bridge.control_gap_max)
        g_vpd_bridge.control_gap_max=now-g_vpd_bridge.control_at;
    g_vpd_bridge.control_at=now;++g_vpd_bridge.control_send;
    if(ok)++g_vpd_bridge.control_ok;else {++g_vpd_bridge.control_error;g_vpd_bridge.last_errno=(uint32_t)error;}
}
void vpd_observer_poll(uint32_t now,uint32_t phase,uint32_t mode,uint32_t source_valid)
{
    g_vpd_bridge.phase=phase;g_vpd_bridge.mode=mode;g_vpd_bridge.source_valid=source_valid;
    if(!attempted){
        attempted=true;fd=socket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);
        if(fd<0)return;
#ifdef ESP_PLATFORM
        const uint32_t ip=INADDR_ANY;
#else
        const uint32_t ip=INADDR_LOOPBACK;
#endif
        struct sockaddr_in local={.sin_family=AF_INET,.sin_port=htons(8766),.sin_addr.s_addr=htonl(ip)};
        int flags=fcntl(fd,F_GETFL,0);
        if(flags<0 || fcntl(fd,F_SETFL,flags|O_NONBLOCK)<0 || bind(fd,(struct sockaddr *)&local,sizeof local)<0){
            ++g_vpd_bridge.observer_error;g_vpd_bridge.observer_errno=(uint32_t)errno;close(fd);fd=-1;
        }
    }
    if(fd<0)return;
    char input[16];struct sockaddr_in from={0};socklen_t size=sizeof from;
    ssize_t n=recvfrom(fd,input,sizeof input,0,(struct sockaddr *)&from,&size);
    if(n==4 && !memcmp(input,"OBS1",4) && !used && size==sizeof from && from.sin_family==AF_INET){
        used=active=true;began=now;peer=from;++g_vpd_bridge.observer_started;
        baseline=g_vpd_bridge;
    }
    /* Read-only paged snapshots, same registered peer, no bulk serial print.
     * B0..B6 reads baseline; D0 freezes observer only, D1.. reads final snapshot. */
    if(used && (uint32_t)(now-began)<35000u && n==2 && size==sizeof from &&
       from.sin_addr.s_addr==peer.sin_addr.s_addr && from.sin_port==peer.sin_port &&
       (input[0]=='B' || input[0]=='D') && input[1]>='0' && input[1]<='9'){
        unsigned page=(unsigned)(input[1]-'0'),words=(unsigned)(sizeof snapshot/4u);
        if(input[0]=='D' && page==0 && !snapshot_taken){
            active=false;snapshot_taken=true;
            snapshot=g_vpd_bridge;
        }
        if(page*8u<words && (input[0]=='B' || snapshot_taken)){
            const uint8_t *data=(const uint8_t *)(input[0]=='B'?&baseline:&snapshot);
            int count=snprintf(payload,sizeof payload,"{\"kind\":\"OBSERVATION_ONLY\",\"bank\":\"%c\",\"page\":%u,\"words\":[",input[0],page);
            for(unsigned i=page*8u;i<words && i<page*8u+8u;++i){
                uint32_t word;memcpy(&word,data+i*4u,sizeof word);
                count+=snprintf(payload+(size_t)count,sizeof payload-(size_t)count,"%s%lu",i==page*8u?"":",",(unsigned long)word);
            }
            count+=snprintf(payload+(size_t)count,sizeof payload-(size_t)count,"]}");
            if(count>0 && (size_t)count<sizeof payload)
                (void)sendto(fd,payload,(size_t)count,0,(struct sockaddr *)&peer,sizeof peer);
        }
        return;
    }
    if(!active)return;
    if((uint32_t)(now-began)>=30000u){active=false;++g_vpd_bridge.observer_expired;return;}
    /* Mirror only genuinely new UART STATUS. No cadence generator or replay. */
    if(!pending || (uint32_t)(now-observer_last)<10u)return;
    pending=false;observer_last=now;++g_vpd_bridge.observer_seq;
    int len=snprintf(payload,sizeof payload,
        "{\"kind\":\"OBSERVATION_ONLY\",\"q\":%lu,\"ms\":%lu,\"rx_ms\":%lu,\"epoch\":\"%016llx\","
        "\"beacon\":%lu,\"state\":%u,\"cmd\":%u,\"fault\":%lu,\"mode\":%lu,\"phase\":%lu,"
        "\"rx\":%lu,\"status\":%lu,\"obs_ok\":%lu,\"obs_err\":%lu,\"ctl_ok\":%lu,\"ctl_err\":%lu,"
        "\"errno\":%lu,\"loop_max\":%lu,\"gap_max\":%lu,\"reset\":%lu,\"why\":%lu}",
        (unsigned long)g_vpd_bridge.observer_seq,(unsigned long)now,(unsigned long)g_vpd_bridge.status_at,
        (unsigned long long)latest.session,(unsigned long)latest.beacon,latest.state,latest.command,
        (unsigned long)latest.intent,(unsigned long)mode,(unsigned long)phase,
        (unsigned long)g_vpd_bridge.uart_bytes,(unsigned long)g_vpd_bridge.status_rx,
        (unsigned long)g_vpd_bridge.observer_ok,(unsigned long)g_vpd_bridge.observer_error,
        (unsigned long)g_vpd_bridge.control_ok,(unsigned long)g_vpd_bridge.control_error,
        (unsigned long)g_vpd_bridge.last_errno,(unsigned long)g_vpd_bridge.loop_gap_max,
        (unsigned long)g_vpd_bridge.status_gap_max,(unsigned long)g_vpd_bridge.reset_count,(unsigned long)g_vpd_bridge.cause);
    if(len<=0 || (size_t)len>=sizeof payload){++g_vpd_bridge.observer_error;return;}
    ssize_t sent=sendto(fd,payload,(size_t)len,0,(struct sockaddr *)&peer,sizeof peer);
    int error=sent<0?errno:0;
    if(sent==len)++g_vpd_bridge.observer_ok;
    else {++g_vpd_bridge.observer_error;g_vpd_bridge.observer_errno=(uint32_t)error;}
}
#else
typedef int vpd_observer_not_enabled;
#endif
