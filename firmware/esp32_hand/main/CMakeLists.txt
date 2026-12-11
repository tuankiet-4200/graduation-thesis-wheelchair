set(hand_sources "app_main.c")
if(CONFIG_ICR_ENABLED)
    set(hand_sources "app_icr.c")
elseif(CONFIG_HAND_AP_STA_OBSERVATION)
    set(hand_sources "app_ap_observation.c" "hand_ap_tx.c")
endif()
idf_component_register(SRCS ${hand_sources} INCLUDE_DIRS "."
                       REQUIRES icr espnow_bench espnow_link hand_policy esp_hw_support bootloader_support mpu6050
                                gesture_observation hand_gesture hand_control_input ap_sta esp_driver_gpio)
