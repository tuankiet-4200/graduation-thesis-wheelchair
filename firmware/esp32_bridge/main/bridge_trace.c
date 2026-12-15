#include "bridge_trace.h"
#include <stdio.h>
#include <string.h>
bool bt_arm(bt_t *t,uint32_t now)
{
    if(t->used)return false; /* First armed event survives all later arm requests. */
    *t=(bt_t){.record={.version=BT_VERSION,.armed_at=now},.used=true,.armed=true};return true;
}
bool bt_freeze(bt_t *t,const bt_record_t *r)
{
    if(!t->armed || t->frozen)return false;
    uint32_t at=t->record.armed_at;t->record=*r;
    t->record.version=BT_VERSION;t->record.armed_at=at;t->armed=false;t->frozen=true;return true;
}
bool bt_tx(bt_t *t,uint32_t at,uint32_t type,uint32_t source,int bytes,size_t expected)
{
    if(!t->frozen || t->submitted)return false;
    t->record.tx_attempted=1;t->record.tx_at=at;t->record.tx_type=type;t->record.tx_source=source;
    t->record.tx_bytes=(uint32_t)bytes;t->record.tx_expected=(uint32_t)expected;
    t->record.tx_ok=bytes>=0 && (size_t)bytes==expected;
    t->submitted=true;return true;
}
uint32_t bt_checksum(const bt_record_t *r)
{
    uint32_t h=2166136261u;
    for(unsigned i=0;i<BT_WORDS;++i){
        uint32_t word;memcpy(&word,(const uint8_t *)r+i*sizeof word,sizeof word);
        for(unsigned b=0;b<4;++b){h^=(word>>(b*8u))&255u;h*=16777619u;}
    }
    return h;
}
size_t bt_line(const bt_record_t *r,unsigned first,char *out,size_t capacity)
{
    if(first>=BT_WORDS || !out || !capacity)return 0;
    int n=snprintf(out,capacity,"BT_DATA %u",first);if(n<0 || (size_t)n>=capacity)return 0;
    size_t used=(size_t)n;
    for(unsigned i=first;i<BT_WORDS && i<first+BT_LINE_WORDS;++i){
        uint32_t word;memcpy(&word,(const uint8_t *)r+i*sizeof word,sizeof word);
        n=snprintf(out+used,capacity-used," %08lx",(unsigned long)word);
        if(n<0 || (size_t)n>=capacity-used)return 0;
        used+=(size_t)n;
    }
    return used;
}
#ifdef ESP_PLATFORM
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_log.h"
static StaticQueue_t control;
static uint8_t storage[sizeof(bt_record_t)];
static QueueHandle_t queue;
static StaticTask_t logger_control;
enum { LOGGER_STACK_BYTES=4096 };
/* IDF Xtensa StackType_t is uint8_t. Express both allocation and task depth
 * in BYTES and assert equality; host shims must use the actual one-byte type. */
static StackType_t logger_stack[LOGGER_STACK_BYTES/sizeof(StackType_t)];
_Static_assert(sizeof logger_stack==LOGGER_STACK_BYTES,"logger_stack_bytes");
/* One logger owns these buffers. Producer writes only the independent queue
 * copy; helpers keep only one scalar word on stack and remain reentrant. */
static bt_record_t logger_record;
static char logger_line[100];
static void logger(void *arg)
{
    (void)arg;
    for(;;)if(xQueueReceive(queue,&logger_record,portMAX_DELAY)==pdTRUE){
        ESP_LOGI("bridge_trace","BT_BEGIN version=%08lx words=%u hash=%08lx",
            (unsigned long)logger_record.version,(unsigned)BT_WORDS,(unsigned long)bt_checksum(&logger_record));
        for(unsigned i=0;i<BT_WORDS;i+=BT_LINE_WORDS){
            if(bt_line(&logger_record,i,logger_line,sizeof logger_line))ESP_LOGI("bridge_trace","%s",logger_line);
            vTaskDelay(1); /* Export after event+STOP submission, never RX-owner logging. */
        }
        ESP_LOGI("bridge_trace","BT_END hash=%08lx",(unsigned long)bt_checksum(&logger_record));
    }
}
bool bt_export_init(void)
{
    queue=xQueueCreateStatic(1,sizeof(bt_record_t),storage,&control);
    /* ESP-IDF5.4.1 task depth is BYTES, unlike vanilla FreeRTOS words. */
    return queue && xTaskCreateStatic(logger,"bridge_trace",sizeof logger_stack,NULL,tskIDLE_PRIORITY,logger_stack,&logger_control)!=NULL;
}
void bt_export_submit(const bt_record_t *r)
{if(queue)(void)xQueueOverwrite(queue,r);}
#else
bt_record_t bt_host_export;
unsigned bt_host_exports;
bool bt_export_init(void){return true;}
void bt_export_submit(const bt_record_t *r){bt_host_export=*r;++bt_host_exports;}
#endif
