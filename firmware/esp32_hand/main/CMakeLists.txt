idf_component_register(SRCS "app_main.c" INCLUDE_DIRS "."
                       REQUIRES espnow_bench espnow_link hand_policy esp_hw_support bootloader_support mpu6050
                                gesture_observation hand_gesture)
