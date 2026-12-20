/* Exact observer source, every socket call fake. No control library linked. */
#define socket fake_socket
#define bind fake_bind
#define fcntl fake_fcntl
#define recvfrom fake_recvfrom
#define sendto fake_sendto
#define close fake_close
#include "../../firmware/esp32_bridge/main/voice_path_diag_bridge.c"
#include <assert.h>
#include <stdarg.h>
static char incoming[32],outgoing[512];
static unsigned sends,checks;
static bool fail_send,fail_bind;
static struct sockaddr_in client;
#define C(x) do{++checks;assert(x);}while(0)
int fake_socket(int domain,int type,int protocol){C(domain==AF_INET && type==SOCK_DGRAM && protocol==IPPROTO_UDP);return 17;}
int fake_bind(int sock,const struct sockaddr *address,socklen_t size)
{C(sock==17 && size==sizeof(struct sockaddr_in) && ntohs(((const struct sockaddr_in *)address)->sin_port)==8766);if(fail_bind){errno=EACCES;return -1;}return 0;}
int fake_fcntl(int sock,int op,...){C(sock==17);return op==F_GETFL?0:0;}
int fake_close(int sock){C(sock==17);return 0;}
ssize_t fake_recvfrom(int sock,void *buf,size_t n,int flags,struct sockaddr *address,socklen_t *size)
{C(sock==17 && !flags);if(!incoming[0]){errno=EAGAIN;return -1;}size_t len=strlen(incoming);C(len<=n);memcpy(buf,incoming,len);incoming[0]=0;memcpy(address,&client,sizeof client);*size=sizeof client;return (ssize_t)len;}
ssize_t fake_sendto(int sock,const void *buf,size_t n,int flags,const struct sockaddr *address,socklen_t size)
{C(sock==17 && !flags && size==sizeof client && n<sizeof outgoing);C(!memcmp(address,&peer,sizeof peer));memcpy(outgoing,buf,n);outgoing[n]=0;++sends;if(fail_send){errno=EAGAIN;return -1;}return (ssize_t)n;}
static void init(void)
{
    memset((void *)&g_vpd_bridge,0,sizeof g_vpd_bridge);g_vpd_bridge.magic=VPD_MAGIC;g_vpd_bridge.words=sizeof(vpd_bridge_t)/4u;
    fd=-1;attempted=used=active=pending=snapshot_taken=false;incoming[0]=outgoing[0]=0;sends=0;fail_send=fail_bind=false;
    client=(struct sockaddr_in){.sin_family=AF_INET,.sin_port=htons(12345),.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
}
static void input(const char *text,uint32_t now){strcpy(incoming,text);vpd_observer_poll(now,0,4,0);}
static void status(uint32_t at)
{icr_packet_t p={.type=ICR_STATUS,.source=ICR_STM32,.session=123,.beacon=at,.state=ICR_IDLE};vpd_bridge_status(&p,at);}
int main(void)
{
    init();status(1);vpd_observer_poll(10,0,4,0);C(!sends);
    input("ARM",11);input("START",12);input("OBS1x",13);C(!sends && !used);
    input("OBS1",20);C(sends==1 && active && used);C(strstr(outgoing,"OBSERVATION_ONLY") && !strstr(outgoing,"CONTINUING"));C(strstr(outgoing,"\"beacon\":1"));
    vpd_observer_poll(30,0,4,0);C(sends==1);status(40);vpd_observer_poll(40,0,4,0);C(sends==2);
    input("B0",41);C(active && strstr(outgoing,"\"bank\":\"B\""));
    input("D0",42);C(!active && snapshot_taken && strstr(outgoing,"\"bank\":\"D\""));
    unsigned before=sends;input("D9",43);C(sends==before);
    input("OBS1",44);status(60);vpd_observer_poll(60,0,4,0);C(!active && g_vpd_bridge.observer_started==1);
    input("D0",35020);C(sends==before);
    init();status(1);fail_send=true;input("OBS1",20);C(g_vpd_bridge.observer_error==1 && g_vpd_bridge.observer_errno==EAGAIN);
    fail_send=false;vpd_observer_poll(30,0,4,0);C(sends==1);status(40);vpd_observer_poll(40,0,4,0);C(sends==2 && g_vpd_bridge.observer_ok==1);
    init();uint32_t at=UINT32_MAX-100u;status(at);input("OBS1",at);status(at+40u);vpd_observer_poll(at+40u,0,4,0);
    vpd_observer_poll(at+30000u,0,4,0);C(!active && g_vpd_bridge.observer_expired==1);
    init();fail_bind=true;vpd_observer_poll(1,0,4,0);C(fd==-1 && g_vpd_bridge.observer_error==1);fail_bind=false;vpd_observer_poll(2,0,4,0);C(fd==-1);
    init();vpd_cause(VPD_EXTERNAL_STOP,100,7);vpd_reset(100,4,1);vpd_cause(VPD_STOP,110,0);
    C(g_vpd_bridge.first_cause==VPD_EXTERNAL_STOP && g_vpd_bridge.first_cause_at==100 && g_vpd_bridge.reset_phase==4);
    vpd_bridge_loop(5,3,4);vpd_bridge_loop(30,10,12);C(g_vpd_bridge.loop_gap_max==25 && g_vpd_bridge.uart_pending_max==10);
    vpd_send(0,ENOMEM,30);vpd_send(1,0,40);C(g_vpd_bridge.control_error==1 && g_vpd_bridge.last_errno==ENOMEM && g_vpd_bridge.control_ok==1);
    printf("PASS observer: %u checks; no real sockets/control linkage\n",checks);return 0;
}
