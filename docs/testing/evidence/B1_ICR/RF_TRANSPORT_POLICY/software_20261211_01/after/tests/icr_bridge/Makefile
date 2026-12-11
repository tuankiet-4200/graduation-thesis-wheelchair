CC ?= gcc
COMMON = ../../firmware/common
RF = ../../firmware/esp32_components/espnow_link
SRC = test_bridge_app.c $(COMMON)/icr/icr.c $(COMMON)/protocol/protocol.c $(COMMON)/protocol/cobs.c
INC = -Ibuild/stubs -I$(COMMON)/icr -I$(COMMON)/input -I$(COMMON)/protocol -I$(RF)/include -include idf_shim.h
FLAGS = -std=c11 -O1 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -DCONFIG_ICR_ENABLED=1
CASES = stable session stale_duplicate event_queue uart_event rx_query rx_residence rx_read uart_corrupt uart_partial rf_schema rf_link tx_short tx_broken first_cause suspend_late suspend_missing suspend_same_loop suspend_no_session suspend_integrity suspend_repeated
.PHONY: test sanitize
build/stubs:
	mkdir -p build/stubs/driver build/stubs/hal build/stubs/freertos
	for name in sdkconfig esp_random bootloader_random esp_log esp_timer freertos/FreeRTOS freertos/task driver/uart hal/uart_ll; do touch build/stubs/$$name.h; done
	touch $@
build/test: $(SRC) $(RF)/include/espnow_link.h idf_shim.h ../hand/idf_shim.h ../../firmware/esp32_bridge/main/app_icr.c | build/stubs
	$(CC) $(FLAGS) $(INC) $(SRC) -o $@
build/sanitize: $(SRC) $(RF)/include/espnow_link.h idf_shim.h ../hand/idf_shim.h ../../firmware/esp32_bridge/main/app_icr.c | build/stubs
	$(CC) $(FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie $(INC) $(SRC) -o $@
test: build/test
	for scenario in $(CASES); do ./build/test $$scenario || exit 1; done
sanitize: build/sanitize
	for scenario in $(CASES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize $$scenario || exit 1; done
