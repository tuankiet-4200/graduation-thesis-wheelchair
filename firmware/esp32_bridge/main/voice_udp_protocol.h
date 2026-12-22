#ifndef VOICE_UDP_PROTOCOL_H
#define VOICE_UDP_PROTOCOL_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define VUDP_MAX_PACKET 512u
#define VUDP_SESSION_MS 5000u
#define VUDP_HISTORY 32u
typedef struct { uint32_t ip; uint16_t port; } vudp_peer_t;
typedef enum { VUDP_OPEN, VUDP_START, VUDP_KEEP, VUDP_STOP, VUDP_CLOSE, VUDP_QUERY, VUDP_MODE } vudp_type_t;
typedef struct {
    char session[33], token[33];
    uint32_t request, active;
    uint32_t version, elapsed;
    vudp_type_t type;
    unsigned command; /* Validated five-command grammar: movement IDs1..4. */
    bool voice;
} vudp_request_t;
typedef struct {
    vudp_peer_t peer;
    char session[33], retired[VUDP_HISTORY][33];
    unsigned retired_next, seen_next;
    vudp_request_t seen[VUDP_HISTORY];
    uint32_t watermark, seen_ms;
    bool bound;
    uint32_t received, malformed, rejected, opens, local_stops;
} vudp_t;
/* Single owner, monotonic uint32 milliseconds. Reset invalidates binding;
 * bounded retired history survives listener/link resets, not power loss. */
void vudp_reset(vudp_t *s);
unsigned vudp_decode(const void *raw,size_t n,vudp_request_t *r);
/* Returns response bytes, or zero if no trustworthy identity exists.
 * No UART, STM32, motion, mode selector or authorization API is exposed. */
size_t vudp_receive(vudp_t *s, const void *raw, size_t length, vudp_peer_t peer,
                    uint32_t now, char *response, size_t capacity);
#endif
