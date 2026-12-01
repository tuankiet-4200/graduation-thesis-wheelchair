#define _POSIX_C_SOURCE 200809L
#include "voice_udp_listener.h"
#include <stdio.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
static uint32_t ms(void) { struct timespec t; (void)clock_gettime(CLOCK_MONOTONIC,&t); return (uint32_t)((uint64_t)t.tv_sec*1000u+(uint64_t)t.tv_nsec/1000000u); }
int main(void)
{
    vudp_listener_t s; vudp_listener_init(&s);
    uint32_t generation=1; bool online=true; uint16_t port=0;
    vudp_listener_poll(&s,true,generation,ms(),0);
    if(s.fd<0) { perror("listener"); return 1; }
    port=s.bound_port;
    printf("{\"port\":%u}\n",(unsigned)port); fflush(stdout);
    (void)fcntl(STDIN_FILENO,F_SETFL,O_NONBLOCK);
    for(;;) {
        char command=0;
        ssize_t n=read(STDIN_FILENO,&command,1);
        if(n==0 || command=='q') break;
        if(command=='r') { vudp_listener_close(&s); ++generation; }
        if(command=='d') { online=false; ++generation; }
        if(command=='u') { online=true; ++generation; }
        vudp_listener_poll(&s,online,generation,ms(),port);
        if(command=='r' || command=='d' || command=='u') { printf("READY %c\n",command); fflush(stdout); }
        struct timespec delay={0,1000000}; (void)nanosleep(&delay,NULL);
    }
    vudp_listener_close(&s); return 0;
}
