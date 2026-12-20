#include "voice_udp_listener.h"
#if VPD_ENABLED
#include "voice_path_diag.h"
#endif
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <unistd.h>
#ifdef ESP_PLATFORM
#include "lwip/sockets.h"
#else
#include <sys/socket.h>
#include <netinet/in.h>
#endif
void vudp_listener_init(vudp_listener_t *s) { memset(s,0,sizeof *s); s->fd=-1; }
void vudp_listener_close(vudp_listener_t *s)
{
    if(s->fd>=0) close(s->fd);
    s->fd=-1; s->bound_port=0; vudp_reset(&s->protocol);
    if(s->reset)s->reset(s->context);
}
static void failed(vudp_listener_t *s,uint32_t now)
{
    vudp_listener_close(s); s->retry=true; s->retry_ms=now; ++s->restarts;
}
void vudp_listener_poll(vudp_listener_t *s,bool online,uint32_t generation,uint32_t now,uint16_t port)
{
    if(!s->initialized || s->generation!=generation) {
        vudp_listener_close(s); s->generation=generation; s->retry=false; s->initialized=true;
    }
    if(!online) { if(s->fd>=0) vudp_listener_close(s); return; }
    if(s->fd<0) {
        if(s->retry && (uint32_t)(now-s->retry_ms)<1000u) return;
        s->fd=socket(AF_INET,SOCK_DGRAM,IPPROTO_UDP);
        if(s->fd<0) { failed(s,now); return; }
#ifdef ESP_PLATFORM
        const uint32_t bind_ip=INADDR_ANY; /* Explicit ESP32 bring-up profile. */
#else
        const uint32_t bind_ip=INADDR_LOOPBACK; /* Host tests never expose LAN. */
#endif
        struct sockaddr_in local={.sin_family=AF_INET,.sin_port=htons(port),.sin_addr.s_addr=htonl(bind_ip)};
        int flags=fcntl(s->fd,F_GETFL,0);
        if(flags<0 || fcntl(s->fd,F_SETFL,flags|O_NONBLOCK)<0 ||
           bind(s->fd,(const struct sockaddr *)&local,sizeof local)<0) { failed(s,now); return; }
        socklen_t length=sizeof local;
        if(getsockname(s->fd,(struct sockaddr *)&local,&length)<0) { failed(s,now); return; }
        s->bound_port=ntohs(local.sin_port); s->retry=false;
    }
    for(unsigned i=0;i<4;++i) {
        unsigned char buffer[VUDP_MAX_PACKET+1]; char response[VUDP_MAX_PACKET+1];
        struct sockaddr_in peer={0}; socklen_t address_length=sizeof peer;
        ssize_t n=recvfrom(s->fd,buffer,sizeof buffer,0,(struct sockaddr *)&peer,&address_length);
        if(n<0) {
            if(errno==EAGAIN || errno==EWOULDBLOCK || errno==EINTR) break;
            failed(s,now); break;
        }
        if(address_length!=sizeof peer || peer.sin_family!=AF_INET) continue;
        vudp_peer_t identity={.ip=peer.sin_addr.s_addr,.port=peer.sin_port};
        size_t length=s->receive?s->receive(s->context,buffer,(size_t)n,identity,now,response,sizeof response):
            vudp_receive(&s->protocol,buffer,(size_t)n,identity,now,response,sizeof response);
        if(length) {
            ssize_t sent=sendto(s->fd,response,length,0,(const struct sockaddr *)&peer,sizeof peer);
#if VPD_ENABLED
            int send_error=sent<0?errno:0;vpd_send(sent==(ssize_t)length,send_error,now);
#endif
            if(sent!=(ssize_t)length) ++s->send_errors;
            else ++s->replies;
        }
    }
    if(s->reply){
        vudp_peer_t identity={0};char response[VUDP_MAX_PACKET+1];
        size_t length=s->reply(s->context,&identity,response,sizeof response);
        if(length){
            struct sockaddr_in peer={.sin_family=AF_INET,.sin_port=identity.port,.sin_addr.s_addr=identity.ip};
            ssize_t sent=sendto(s->fd,response,length,0,(const struct sockaddr *)&peer,sizeof peer);
#if VPD_ENABLED
            int send_error=sent<0?errno:0;vpd_send(sent==(ssize_t)length,send_error,now);
#endif
            if(sent!=(ssize_t)length)++s->send_errors;else ++s->replies;
        }
    }
}
