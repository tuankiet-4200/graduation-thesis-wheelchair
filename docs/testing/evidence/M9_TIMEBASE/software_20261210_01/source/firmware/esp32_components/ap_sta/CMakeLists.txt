idf_component_register(SRCS "ap_sta.c" INCLUDE_DIRS "include"
    REQUIRES esp_wifi esp_event esp_netif nvs_flash)
