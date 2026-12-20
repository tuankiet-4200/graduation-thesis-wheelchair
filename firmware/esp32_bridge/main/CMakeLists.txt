# ESP-IDF expands requirements before CONFIG is loaded. Keep the json
# dependency in every branch; unused code is not linked into R3 images.
if(CONFIG_BRIDGE_UDP_BRINGUP AND CONFIG_BRIDGE_OBSERVATION_ISOLATION)
    message(FATAL_ERROR "UDP bring-up and R3 observation isolation are exclusive")
endif()
if(CONFIG_ICR_LITE)
    idf_component_register(SRCS "app_b_lite.c" "voice_path_diag_bridge.c" "hand_mode_bridge.c" "bridge_trace.c" "voice_b_lite.c" "voice_udp_protocol.c" "voice_udp_listener.c"
        INCLUDE_DIRS "." REQUIRES icr espnow_link esp_driver_uart esp_timer
        esp_hw_support bootloader_support PRIV_REQUIRES hal json)
elseif(CONFIG_ICR_ENABLED)
    idf_component_register(SRCS "app_icr.c"
        INCLUDE_DIRS "." REQUIRES icr espnow_link esp_driver_uart esp_timer
        esp_hw_support bootloader_support PRIV_REQUIRES hal)
elseif(CONFIG_BRIDGE_UDP_BRINGUP)
    set(udp_sta "bridge_wifi_sta.c")
    if(CONFIG_BRIDGE_AP_STA_RECOVERY)
        set(udp_sta "")
    endif()
    idf_component_register(SRCS "app_udp_bringup.c" ${udp_sta} "bridge_udp_observer.c"
                               "voice_udp_protocol.c" "voice_udp_listener.c"
        INCLUDE_DIRS "." REQUIRES icr esp_wifi esp_event esp_netif nvs_flash esp_timer
                                  gesture_observation json ap_sta)
elseif(CONFIG_BRIDGE_OBSERVATION_ISOLATION)
    idf_component_register(SRCS "app_observation_only.c"
                           INCLUDE_DIRS "." REQUIRES icr espnow_link gesture_observation esp_timer PRIV_REQUIRES json ap_sta)
else()
    idf_component_register(SRCS "app_main.c" "bridge_uart_idf.c" "bridge_boot_id.c"
                       INCLUDE_DIRS "." REQUIRES icr bridge_core esp_driver_uart
                       esp_driver_gpio esp_timer esp_hw_support bootloader_support espnow_bench espnow_link
                       PRIV_REQUIRES hal gesture_observation json ap_sta)
endif()
