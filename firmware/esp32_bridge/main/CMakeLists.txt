# ESP-IDF expands requirements before CONFIG is loaded. Keep the json
# dependency in every branch; unused code is not linked into R3 images.
if(CONFIG_BRIDGE_UDP_BRINGUP AND CONFIG_BRIDGE_OBSERVATION_ISOLATION)
    message(FATAL_ERROR "UDP bring-up and R3 observation isolation are exclusive")
endif()
if(CONFIG_BRIDGE_UDP_BRINGUP)
    idf_component_register(SRCS "app_udp_bringup.c" "bridge_wifi_sta.c" "bridge_udp_observer.c"
                               "voice_udp_protocol.c" "voice_udp_listener.c"
        INCLUDE_DIRS "." REQUIRES esp_wifi esp_event esp_netif nvs_flash esp_timer
                                  gesture_observation json)
elseif(CONFIG_BRIDGE_OBSERVATION_ISOLATION)
    idf_component_register(SRCS "app_observation_only.c"
                           INCLUDE_DIRS "." REQUIRES espnow_link gesture_observation esp_timer PRIV_REQUIRES json)
else()
    idf_component_register(SRCS "app_main.c" "bridge_uart_idf.c" "bridge_boot_id.c"
                       INCLUDE_DIRS "." REQUIRES bridge_core esp_driver_uart
                       esp_driver_gpio esp_timer esp_hw_support bootloader_support espnow_bench espnow_link
                       PRIV_REQUIRES hal gesture_observation json)
endif()
