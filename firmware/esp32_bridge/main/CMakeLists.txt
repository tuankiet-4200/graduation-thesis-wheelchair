idf_component_register(SRCS "app_main.c" "bridge_uart_idf.c" "bridge_boot_id.c"
                       INCLUDE_DIRS "." REQUIRES bridge_core esp_driver_uart
                       esp_driver_gpio esp_timer esp_hw_support bootloader_support
                       PRIV_REQUIRES hal)
