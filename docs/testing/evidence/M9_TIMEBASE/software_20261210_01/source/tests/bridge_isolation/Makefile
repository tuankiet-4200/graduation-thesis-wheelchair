CC = gcc
ROOT = ../..
APP = $(ROOT)/firmware/esp32_bridge/main
RF = $(ROOT)/firmware/esp32_components/espnow_link
GO = $(ROOT)/firmware/esp32_components/gesture_observation
M1 = $(ROOT)/firmware/common/protocol
BR = $(ROOT)/firmware/esp32_bridge/components/bridge_core
CPPFLAGS = -I$(RF)/include -I$(GO)/include -I$(M1) -I$(APP) -I$(BR)/include \
 -I$(ROOT)/firmware/esp32_components/espnow_bench/include -Ibuild/stubs -include idf_shim.h
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SAN = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
COMMON = test_app.c $(RF)/espnow_link.c $(RF)/rf_tx.c $(GO)/gesture_observation.c $(M1)/protocol.c $(M1)/cobs.c
ON = $(COMMON) $(APP)/app_observation_only.c
OFF = $(COMMON) $(APP)/app_main.c $(BR)/bridge_core.c $(M1)/uart_parser.c
HEADERS = idf_shim.h ../hand/idf_shim.h $(wildcard $(RF)/include/*.h $(GO)/include/*.h $(M1)/*.h $(BR)/include/*.h) $(APP)/bridge_uart_idf.h
.PHONY: test sanitize sources
build/stubs:
	mkdir -p build/stubs/freertos build/stubs/driver
	for name in sdkconfig esp_idf_version esp_log esp_mac esp_wifi esp_now esp_event esp_netif esp_timer nvs_flash esp_system esp_err freertos/FreeRTOS freertos/queue freertos/task driver/uart; do touch build/stubs/$$name.h; done
	touch $@
build/on: $(ON) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) $(CFLAGS) $(ON) -o $@
build/off: $(OFF) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) $(CFLAGS) -DTEST_PRODUCTION=1 $(OFF) -o $@
build/on_sanitize: $(ON) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SAN) $(ON) -o $@
build/off_sanitize: $(OFF) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SAN) -DTEST_PRODUCTION=1 $(OFF) -o $@
sources:
	cmake -DMODE=1 -P check_sources.cmake
	cmake -DMODE=0 -P check_sources.cmake
test: sources build/on build/off
	./build/on stream
	./build/on overflow
	./build/off normal
	./build/off uart_error
sanitize: build/on_sanitize build/off_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/on_sanitize stream
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/on_sanitize overflow
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/off_sanitize normal
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/off_sanitize uart_error
