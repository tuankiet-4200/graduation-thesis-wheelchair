/* Execute the actual ESP-only static exporter with a fake FreeRTOS scheduler.
 * No device/serial access. Queue copy and logger timing/order are modeled. */
#include "../icr_bridge/idf_shim.h"
#include <assert.h>
#include <setjmp.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
typedef uint8_t StackType_t; /* Actual ESP-IDF5.4.1 Xtensa ABI, not vanilla RTOS. */
typedef struct {int unused;} StaticTask_t;
typedef void *TaskHandle_t;
#define tskIDLE_PRIORITY 0u
#define portMAX_DELAY UINT32_MAX
TaskHandle_t xTaskCreateStatic(void (*)(void *),const char *,uint32_t,void *,unsigned,StackType_t *,StaticTask_t *);
static void info(const char *,const char *,...) __attribute__((format(printf,2,3)));
#undef ESP_LOGI
#define ESP_LOGI(...) info(__VA_ARGS__)
#define ESP_PLATFORM 1
#include "../../firmware/esp32_bridge/main/bridge_trace.c"
static jmp_buf done;
static bt_record_t queued;
static unsigned logs,delays,receives,submits;
static void (*worker)(void *);
static bool startup;
QueueHandle_t xQueueCreateStatic(unsigned n,unsigned size,uint8_t *bytes,StaticQueue_t *c)
{assert(n==1 && size==sizeof queued && bytes && c);return &queued;}
TaskHandle_t xTaskCreateStatic(void (*fn)(void *),const char *name,uint32_t depth,void *arg,unsigned priority,StackType_t *stack,StaticTask_t *c)
{assert(!strcmp(name,"bridge_trace") && depth==4096 && sizeof logger_stack==depth &&
        sizeof(StackType_t)==1 && !arg && priority==0 && stack && c);worker=fn;return c;}
int xQueueOverwrite(QueueHandle_t q,const void *r)
{assert(q==&queued && !logs);memcpy(&queued,r,sizeof queued);++submits;return pdTRUE;}
int xQueueReceive(QueueHandle_t q,void *r,unsigned wait)
{
    assert(q==&queued && wait==portMAX_DELAY);
    assert(r==&logger_record); /* Large receive destination is static, not stack. */
    if(startup){assert(!submits && !logs);longjmp(done,1);}
    if(++receives==2)longjmp(done,1);
    assert(submits==1);memcpy(r,&queued,sizeof queued);return pdTRUE;
}
void vTaskDelay(unsigned ms){assert(ms==1);++delays;}
static void info(const char *tag,const char *fmt,...)
{assert(!strcmp(tag,"bridge_trace"));++logs;va_list args;va_start(args,fmt);vprintf(fmt,args);va_end(args);putchar('\n');}
int main(void)
{
    assert(bt_export_init() && worker && !logs);
    startup=true;if(!setjmp(done))worker(NULL);startup=false;
    assert(receives==0 && !submits && !logs); /* Cold task immediately blocks. */
    bt_record_t r={.version=BT_VERSION,.reason=BT_RF_SUSPEND,.tx_at=99,.tx_ok=1};
    bt_export_submit(&r);r.reason=999;assert(!logs && queued.reason==BT_RF_SUSPEND);
    if(!setjmp(done))worker(NULL);
    assert(logs==(BT_WORDS+7u)/8u+2u && delays==(BT_WORDS+7u)/8u && receives==2);
    puts("PASS actual static exporter queue-copy/idle-priority4096-byte stack,post-submit immutable record,finite chunks,blocking receive; fake RTOS only");
    return 0;
}
