#ifndef VOICE_UDP_LISTENER_H
#define VOICE_UDP_LISTENER_H
#include "voice_udp_protocol.h"
typedef struct {
    vudp_t protocol;
    int fd;
    uint32_t generation, retry_ms, replies, send_errors, restarts;
    uint16_t bound_port;
    bool initialized, retry;
} vudp_listener_t;
void vudp_listener_init(vudp_listener_t *s);
void vudp_listener_close(vudp_listener_t *s);
/* Nonblocking, at most four datagrams per call; single owner. Port 0 is for
 * host tests only. ESP-IDF profile selects port 1..65535 in Kconfig. */
void vudp_listener_poll(vudp_listener_t *s,bool online,uint32_t generation,
                        uint32_t now,uint16_t port);
#endif
