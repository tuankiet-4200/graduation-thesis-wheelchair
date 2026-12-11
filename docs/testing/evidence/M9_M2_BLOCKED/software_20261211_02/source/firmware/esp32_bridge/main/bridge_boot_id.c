#include "bridge_uart_idf.h"
#include "esp_random.h"
#include "bootloader_random.h"
#include "esp_idf_version.h"
#include "sdkconfig.h"

/* Reference implementation intentionally fails compilation on an unaudited
 * target/SDK. Do not silently select ESP32 for an unknown physical board. */
#if !CONFIG_IDF_TARGET_ESP32
#error "M4.1: audit RNG/UART APIs for the confirmed target before enabling this adapter"
#endif
#if ESP_IDF_VERSION != ESP_IDF_VERSION_VAL(5, 4, 1)
#error "M4.1 reference SDK is v5.4.1; inspect actual installed SDK before adapting this guard"
#endif

bool bridge_boot_id(uint64_t *id)
{
    if (id==NULL) return false;
    *id=0;
    /* Called once, before application tasks and with no ADC/I2S/Wi-Fi/BT users.
     * Official v5.4.1 ESP32 RNG prerequisite: SAR ADC entropy temporarily
     * enabled. Do not rely on bootloader entropy after app startup. */
    bootloader_random_enable();
    for (unsigned i=0;i<4 && *id==0;++i) esp_fill_random(id,sizeof *id);
    bootloader_random_disable();
    return *id!=0; /* No fixed ID, MAC/time-derived fallback or weak PRNG. */
}
