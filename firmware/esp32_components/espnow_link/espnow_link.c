#include "espnow_link.h"
#include "sdkconfig.h"
#include "esp_idf_version.h"
#include "esp_log.h"
#include "esp_mac.h"
#include "esp_wifi.h"
#include "esp_now.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "nvs_flash.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include <string.h>
#if !CONFIG_IDF_TARGET_ESP32 || ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(5,4,1)
#error "Audit target/SDK before changing ESP-NOW APIs"
#endif
#if defined(CONFIG_RF_POLICY_ENABLED) && defined(CONFIG_RF_BENCH_ENABLED)
#error "Production policy and bench echo are mutually exclusive"
#endif
volatile rl_status_t g_rf_link_status;
static rl_status_t status;
static rl_tx_t tx;
static uint8_t peer[6], local[6];
static StaticQueue_t queue_control;
static uint8_t queue_storage[RL_EVENTS*sizeof(rl_event_t)];
static QueueHandle_t queue;
#ifdef CONFIG_RF_OBSERVATION_ENABLED
static StaticQueue_t observation_control;
static uint8_t observation_storage[sizeof(rl_event_t)];
static QueueHandle_t observations;
static uint32_t observation_rx;
#endif
static portMUX_TYPE mux=portMUX_INITIALIZER_UNLOCKED;
static bool overflow, bad_callback, waiting;
static uint32_t cb_ticket, bad_peer, bad_length;
static rl_owner_t cb_owner;
static rl_callback_diag_t callback_diag; /* mux protected, Wi-Fi callback writer */
static uint32_t cb_submit_ms;
static uint32_t last_poll_ms;
static bool polled;
#ifdef CONFIG_ICR_ENABLED
static bool latest;
static uint32_t latest_ok,latest_fail;
bool rl_use_latest(void)
{if(queue!=NULL)return false;latest=true;return true;}
#endif
static uint32_t ms(void) { return (uint32_t)((uint64_t)esp_timer_get_time()/1000u); }
static void push(const rl_event_t *e)
{
    if (xQueueSend(queue,e,0)!=pdTRUE) {
        portENTER_CRITICAL(&mux); overflow=true; portEXIT_CRITICAL(&mux);
    }
}
static void receive_cb(const esp_now_recv_info_t *info, const uint8_t *raw, int n)
{
    if (info==NULL || info->src_addr==NULL || info->des_addr==NULL) return;
    if (memcmp(info->src_addr,peer,6)!=0 || memcmp(info->des_addr,local,6)!=0 ||
        info->rx_ctrl==NULL || info->rx_ctrl->channel!=CONFIG_RF_POLICY_CHANNEL) {
        portENTER_CRITICAL(&mux); ++bad_peer; portEXIT_CRITICAL(&mux); return;
    }
    if (raw==NULL || n<(int)PROTO_RAW_MIN || n>(int)RL_RAW_MAX) {
        portENTER_CRITICAL(&mux); ++bad_length;
#ifdef CONFIG_ICR_ENABLED
        overflow=true; /* Allowlisted peer schema loss may have hidden STOP. */
#endif
        portEXIT_CRITICAL(&mux); return;
    }
    rl_event_t e={.length=(size_t)n,.at_ms=ms()};
    memcpy(e.peer,info->src_addr,6); memcpy(e.raw,raw,(size_t)n);
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    if(raw[1]==PROTO_GESTURE_OBSERVATION) {
        /* Hint selects only a droppable mailbox, never validation/permission. */
        (void)xQueueOverwrite(observations,&e);
        portENTER_CRITICAL(&mux);++observation_rx;portEXIT_CRITICAL(&mux);return;
    }
#endif
    push(&e);
}
static void sent_cb(const uint8_t *mac, esp_now_send_status_t result)
{
#ifdef CONFIG_ICR_ENABLED
    if(latest){
        /* No packet/ticket association exists in this policy. Late/duplicate
         * notifications cannot release a slot, renew proof or change input. */
        portENTER_CRITICAL(&mux);
        ++callback_diag.count;callback_diag.at_ms=ms();callback_diag.result=(int32_t)result;
        if(mac==NULL || memcmp(mac,peer,6)!=0){bad_callback=true;++callback_diag.bad;}
        else if(result==ESP_NOW_SEND_SUCCESS)++latest_ok;else ++latest_fail;
        portEXIT_CRITICAL(&mux);return;
    }
#endif
    rl_event_t e={.tx=true,.success=result==ESP_NOW_SEND_SUCCESS,.at_ms=ms()};
    portENTER_CRITICAL(&mux);
    if (!waiting || mac==NULL || memcmp(mac,peer,6)!=0) {
        bad_callback=true; ++callback_diag.bad;
    }
    e.ticket=cb_ticket;e.owner=cb_owner; waiting=false;
    ++callback_diag.count;callback_diag.at_ms=e.at_ms;
    callback_diag.ticket=e.ticket;callback_diag.owner=e.owner;
    callback_diag.latency_ms=e.at_ms-cb_submit_ms;
    callback_diag.result=(int32_t)result;
    portEXIT_CRITICAL(&mux);
    /* Same queue and zero-wait failure policy as push(); count TX drops apart
     * from RX overflow. No queue API while holding the mux. */
    bool queued=xQueueSend(queue,&e,0)==pdTRUE;
    portENTER_CRITICAL(&mux);
    if(queued) ++callback_diag.queued;
    else { ++callback_diag.dropped;overflow=true; }
    portEXIT_CRITICAL(&mux);
}
static bool parse_peer(const char *s)
{
    const char *digits="0123456789abcdef";
    if (strlen(s)!=17) return false;
    uint8_t any=0;
    for (unsigned i=0;i<6;++i) {
        unsigned value=0;
        for (unsigned j=0;j<2;++j) {
            char c=s[3*i+j]; if(c>='A' && c<='F') c=(char)(c-'A'+'a');
            const char *d=strchr(digits,c);
            if (c=='\0' || d==NULL) return false;
            value=value*16u+(unsigned)(d-digits);
        }
        if (i<5 && s[3*i+2]!=':') return false;
        peer[i]=(uint8_t)value; any|=peer[i];
    }
    return any && !(peer[0]&1u) && memcmp(peer,local,6)!=0;
}
bool rl_init(uint8_t out[6])
{
    if (out==NULL || queue!=NULL) return false;
    esp_err_t e=esp_read_mac(local,ESP_MAC_WIFI_STA);
    if (e!=ESP_OK) return false;
    ESP_LOGI("rf_m42b","STA=" MACSTR " channel=%d; UNENCRYPTED NO-MOTOR integration",MAC2STR(local),CONFIG_RF_POLICY_CHANNEL);
    if (!parse_peer(CONFIG_RF_POLICY_PEER_MAC)) {
        ESP_LOGW("rf_m42b","peer unset/invalid/self: HOLD; configure actual peer STA MAC"); return false;
    }
    queue=xQueueCreateStatic(RL_EVENTS,sizeof(rl_event_t),queue_storage,&queue_control);
    if (queue==NULL) return false;
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    observations=xQueueCreateStatic(1,sizeof(rl_event_t),observation_storage,&observation_control);
    if(observations==NULL) return false;
#endif
    e=nvs_flash_init(); /* No automatic erase on failure. */
    if (e==ESP_OK) e=esp_netif_init();
    if (e==ESP_OK) e=esp_event_loop_create_default();
    wifi_init_config_t c=WIFI_INIT_CONFIG_DEFAULT();
    if (e==ESP_OK) e=esp_wifi_init(&c);
    if (e==ESP_OK) e=esp_wifi_set_storage(WIFI_STORAGE_RAM);
#ifdef CONFIG_B_LITE_VOICE
    /* rl_init remains the sole Wi-Fi owner. STA MAC/channel serve ESP-NOW;
     * a same-channel SoftAP provides PC UDP without external STA roaming. */
    if(e==ESP_OK && esp_netif_create_default_wifi_ap()==NULL)e=ESP_ERR_NO_MEM;
    if(e==ESP_OK)e=esp_wifi_set_mode(WIFI_MODE_APSTA);
    wifi_config_t ap={.ap={.ssid="wheelchair-b-lite",.ssid_len=17,
        .channel=CONFIG_RF_POLICY_CHANNEL,.max_connection=1,.authmode=WIFI_AUTH_OPEN}};
    if(e==ESP_OK)e=esp_wifi_set_config(WIFI_IF_AP,&ap);
#else
    if (e==ESP_OK) e=esp_wifi_set_mode(WIFI_MODE_STA);
#endif
    if (e==ESP_OK) e=esp_wifi_start();
    if (e==ESP_OK) e=esp_wifi_set_channel(CONFIG_RF_POLICY_CHANNEL,WIFI_SECOND_CHAN_NONE);
    if (e==ESP_OK) e=esp_wifi_set_ps(WIFI_PS_NONE);
    uint8_t channel=0; wifi_second_chan_t second=WIFI_SECOND_CHAN_NONE;
    if (e==ESP_OK) e=esp_wifi_get_channel(&channel,&second);
    if (e==ESP_OK && channel!=CONFIG_RF_POLICY_CHANNEL) e=ESP_ERR_INVALID_STATE;
    if (e==ESP_OK) e=esp_wifi_get_mac(WIFI_IF_STA,local);
    if (e==ESP_OK) e=esp_now_init();
    esp_now_peer_info_t p={.ifidx=WIFI_IF_STA,.channel=CONFIG_RF_POLICY_CHANNEL,.encrypt=false};
    memcpy(p.peer_addr,peer,6);
    if (e==ESP_OK) e=esp_now_add_peer(&p);
    if (e==ESP_OK) e=esp_now_register_recv_cb(receive_cb);
    if (e==ESP_OK) e=esp_now_register_send_cb(sent_cb);
    status.ready=e==ESP_OK; status.fault=e!=ESP_OK; g_rf_link_status=status;
    if (e!=ESP_OK) { ESP_LOGE("rf_m42b","init HOLD: %s",esp_err_to_name(e)); return false; }
    memcpy(out,peer,6);
    ESP_LOGI("rf_m42b","ready local=" MACSTR " peer=" MACSTR " channel=%u",MAC2STR(local),MAC2STR(peer),(unsigned)channel);
    return true;
}
void rl_poll(uint32_t now)
{
    uint32_t observed=ms();
    uint32_t gap=polled?(uint32_t)(observed-last_poll_ms):0;
    last_poll_ms=observed;polled=true;
    if(gap>status.diagnostic.max_poll_gap_ms) status.diagnostic.max_poll_gap_ms=gap;
    portENTER_CRITICAL(&mux);
    bool lost=overflow || bad_callback;
    status.overflow=overflow?1u:0u; status.bad_peer=bad_peer; status.bad_length=bad_length;
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    status.observation_rx=observation_rx;
#endif
    status.diagnostic.callback=callback_diag;
    bool callback_waiting=waiting;
#ifdef CONFIG_ICR_ENABLED
    if(latest){status.mac_ok=latest_ok;status.mac_fail=latest_fail;}
#endif
    portEXIT_CRITICAL(&mux);
#ifdef CONFIG_ICR_ENABLED
    if(latest){
        if(lost)status.fault=true;
        g_rf_link_status=status;return;
    }
#endif
    uint32_t timeouts=tx.timeouts;
#ifdef CONFIG_ICR_ENABLED
    /* ICR has no per-report Grant deadline. A matching callback received
     * before the50ms RF deadline proves physical completion, even if its
     * FIFO event is consumed at/after that deadline. Keep ownership until
     * rl_event validates the queued ticket; lost/duplicate callbacks still
     * fault below. Never refresh command/session/beacon freshness here. */
    uint32_t completion_clock=now;
    if(tx.active && !callback_waiting &&
        status.diagnostic.callback.ticket==tx.ticket &&
        status.diagnostic.callback.owner==tx.owner &&
        (uint32_t)(status.diagnostic.callback.at_ms-tx.at_ms)<RL_TX_MS)
        completion_clock=status.diagnostic.callback.at_ms;
    rl_tx_poll(&tx,completion_clock);
#else
    rl_tx_poll(&tx,now);
#endif
    if(tx.timeouts!=timeouts && !status.diagnostic.first_timeout.valid) {
        rl_timeout_diag_t *f=&status.diagnostic.first_timeout;
        f->at_ms=now;f->ticket=tx.ticket;f->owner=tx.owner;f->start_ms=tx.at_ms;
        f->observed_ms=observed;
        f->submit_ms=status.diagnostic.submit_ms;f->return_ms=status.diagnostic.return_ms;
        f->poll_gap_ms=gap;f->callback=status.diagnostic.callback;
        f->callback_waiting=callback_waiting;
        /* Queue depth is sampled separately, not atomically with callback. */
        f->queue_depth=queue?(uint32_t)uxQueueMessagesWaiting(queue):0;
        f->consumed=status.diagnostic.consumed;
        f->max_event_lag_ms=status.diagnostic.max_event_lag_ms;
        f->message_type=status.diagnostic.message_type;f->sequence=status.diagnostic.sequence;
        f->valid=true;
    }
    if (lost || tx.fault) status.fault=true;
    status.mac_ok=tx.completed; status.mac_fail=tx.mac_fail;
    status.timeouts=tx.timeouts; status.stale=tx.stale;
#ifdef CONFIG_ICR_ENABLED
    status.suspensions=tx.timeouts+status.send_errors;
    status.tx_suspended=tx.suspended;status.recovered=tx.recovered;
#endif
    g_rf_link_status=status;
}
bool rl_healthy(void) { return status.ready && !status.fault; }
bool rl_idle(void) { return rl_healthy() && !tx.active; }
bool rl_event(rl_event_t *e, uint32_t now)
{
    rl_poll(now);
    if (e==NULL || !rl_healthy() || xQueueReceive(queue,e,0)!=pdTRUE) return false;
    if (e->tx) {
        ++status.diagnostic.consumed;
        uint32_t lag=ms()-e->at_ms;
        if(lag>status.diagnostic.max_event_lag_ms) status.diagnostic.max_event_lag_ms=lag;
        if(e->owner!=tx.owner) { status.fault=true;tx.fault=true; }
        else if (!rl_tx_complete(&tx,e->ticket,e->success)) status.fault=true;
    } else ++status.rx;
    rl_poll(now); return rl_healthy();
}
static bool send_packet(const proto_packet_t *p,rl_owner_t owner,uint32_t now)
{
#ifdef CONFIG_ICR_ENABLED
    if(latest)return false;
#endif
    uint8_t raw[PROTO_RAW_MAX]; size_t n;
    rl_poll(now);
    if (!rl_idle() || proto_raw_encode(p,raw,sizeof raw,&n)!=PROTO_OK || !rl_tx_start(&tx,raw,n,now)) return false;
    tx.owner=owner;
    uint32_t submit=ms(); /* API entry, not a physical on-air timestamp. */
    status.diagnostic.submit_ms=submit;status.diagnostic.submit_delay_ms=submit-now;
    status.diagnostic.message_type=p->type;status.diagnostic.sequence=p->seq;
    portENTER_CRITICAL(&mux); cb_ticket=tx.ticket;cb_owner=owner;cb_submit_ms=submit; waiting=true; portEXIT_CRITICAL(&mux);
    ++status.sends;
    esp_err_t result=esp_now_send(peer,tx.raw,tx.length);
    status.diagnostic.return_ms=ms();
    status.diagnostic.call_ms=status.diagnostic.return_ms-submit;
    status.diagnostic.send_result=(int32_t)result;
    if (result!=ESP_OK) {
        ++status.send_errors; status.fault=true; tx.fault=true;
    }
    g_rf_link_status=status; return !status.fault;
}
#ifdef CONFIG_ICR_ENABLED
bool rl_send_latest(const uint8_t *raw,size_t n,uint32_t now)
{
    rl_poll(now);
    if(!latest || !raw || n!=RL_RAW_MAX || !rl_healthy())return false;
    /* SDK5.4.1 esp_now.h: caller buffer need not survive API return. There is
     * no application TX queue/retained directional buffer or callback owner.
     * SDK NO_MEM drops this publication; next fixed slot samples current input.
     * It never retries this packet or renews application source freshness. */
    ++status.sends;esp_err_t result=esp_now_send(peer,raw,n);
    if(result!=ESP_OK){
        ++status.send_errors;
        if(result!=ESP_ERR_ESPNOW_NO_MEM){status.fault=true;}
    }
    rl_poll(ms());return result==ESP_OK && !status.fault;
}
bool rl_send_raw(const uint8_t *raw,size_t n,uint32_t now)
{
    if(latest)return false;
    rl_poll(now);
    if(!raw || n!=RL_RAW_MAX || !rl_idle() || !rl_tx_start(&tx,raw,n,now)) return false;
    uint32_t submit=ms();
    status.diagnostic.submit_ms=submit;status.diagnostic.submit_delay_ms=submit-now;
    status.diagnostic.message_type=raw[1];status.diagnostic.sequence=0;
    portENTER_CRITICAL(&mux);
    cb_ticket=tx.ticket;cb_owner=RL_CONTROL;cb_submit_ms=submit;waiting=true;
    portEXIT_CRITICAL(&mux);
    ++status.sends;
    esp_err_t result=esp_now_send(peer,tx.raw,tx.length);
    status.diagnostic.return_ms=ms();status.diagnostic.send_result=(int32_t)result;
    status.diagnostic.call_ms=status.diagnostic.return_ms-submit;
    if(result!=ESP_OK) {
        /* SDK5.4.1 documents error codes, but no callback-quiescence barrier.
         * Conservatively retain this ticket even on API rejection. Never
         * clear waiting or fabricate a completion to retry another packet. */
        ++status.send_errors;tx.suspended=true;
    }
    rl_poll(ms());return result==ESP_OK && !status.fault;
}
#endif
bool rl_send(const proto_packet_t *p,uint32_t now)
{
    return p && p->type!=PROTO_GESTURE_OBSERVATION && send_packet(p,RL_CONTROL,now);
}
bool rl_send_observation(const proto_packet_t *p,uint32_t now)
{
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    return p && p->type==PROTO_GESTURE_OBSERVATION && send_packet(p,RL_OBSERVATION,now);
#else
    (void)p;(void)now;return false;
#endif
}
bool rl_observation_event(rl_event_t *e,uint32_t now)
{
#ifdef CONFIG_RF_OBSERVATION_ENABLED
    rl_poll(now);
    if(!e || !rl_healthy() || uxQueueMessagesWaiting(queue)!=0) return false;
    return xQueueReceive(observations,e,0)==pdTRUE;
#else
    (void)e;(void)now;return false;
#endif
}
void rl_log_diagnostics(const char *label,const rl_status_t *snapshot,bool *once)
{
    if(!snapshot || !once) return;
    const rl_diag_t *d=&snapshot->diagnostic;
    const rl_timeout_diag_t *f=&d->first_timeout;
    (void)label;(void)d;(void)f; /* SDK mocks can compile logging away. */
    ESP_LOGI("rf_txdiag","%s cb/queued/drop/bad/consumed=%lu/%lu/%lu/%lu/%lu last_ticket=%lu owner=%u cb_ms=%lu cb_latency=%lu cb_result=%ld lag_max=%lu poll_gap_max=%lu submit_delay/call=%lu/%lu api_rc=%ld obs_rx=%lu",
        label,(unsigned long)d->callback.count,(unsigned long)d->callback.queued,
        (unsigned long)d->callback.dropped,(unsigned long)d->callback.bad,
        (unsigned long)d->consumed,(unsigned long)d->callback.ticket,(unsigned)d->callback.owner,
        (unsigned long)d->callback.at_ms,(unsigned long)d->callback.latency_ms,
        (long)d->callback.result,
        (unsigned long)d->max_event_lag_ms,(unsigned long)d->max_poll_gap_ms,
        (unsigned long)d->submit_delay_ms,(unsigned long)d->call_ms,(long)d->send_result,
        (unsigned long)snapshot->observation_rx);
    if(f->valid && !*once) {
        *once=true;
        ESP_LOGW("rf_txdiag","%s FIRST_TIMEOUT at/observed=%lu/%lu ticket=%lu owner=%u type/seq=%lu/%lu start/submit/return=%lu/%lu/%lu gap=%lu q=%lu waiting=%u cb_ticket=%lu cb_ms=%lu latency=%lu cb_result=%ld cb/queued/drop/bad/consumed=%lu/%lu/%lu/%lu/%lu lag_max=%lu limit=%u",
            label,(unsigned long)f->at_ms,(unsigned long)f->observed_ms,(unsigned long)f->ticket,(unsigned)f->owner,
            (unsigned long)f->message_type,(unsigned long)f->sequence,
            (unsigned long)f->start_ms,(unsigned long)f->submit_ms,(unsigned long)f->return_ms,
            (unsigned long)f->poll_gap_ms,(unsigned long)f->queue_depth,f->callback_waiting,
            (unsigned long)f->callback.ticket,(unsigned long)f->callback.at_ms,
            (unsigned long)f->callback.latency_ms,(long)f->callback.result,(unsigned long)f->callback.count,
            (unsigned long)f->callback.queued,(unsigned long)f->callback.dropped,
            (unsigned long)f->callback.bad,(unsigned long)f->consumed,
            (unsigned long)f->max_event_lag_ms,(unsigned)RL_TX_MS);
    }
}
