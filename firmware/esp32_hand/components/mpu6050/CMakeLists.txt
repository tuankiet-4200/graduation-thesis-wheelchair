set(srcs "mpu6050.c")
if(CONFIG_HAND_MPU6050_ENABLED)
    list(APPEND srcs "mpu6050_idf.c")
endif()
if(CONFIG_RF_OBSERVATION_ENABLED)
    list(APPEND srcs "mpu_observation.c")
endif()
idf_component_register(SRCS ${srcs} INCLUDE_DIRS "include"
                       PRIV_REQUIRES esp_driver_i2c esp_timer hand_gesture gesture_observation hand_control_input nvs_flash icr)
