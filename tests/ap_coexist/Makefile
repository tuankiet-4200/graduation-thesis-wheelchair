CC = gcc
ROOT = ../..
AP = $(ROOT)/firmware/esp32_components/ap_sta
HAND = $(ROOT)/firmware/esp32_hand/main
RF = $(ROOT)/firmware/esp32_components/espnow_link
M1 = $(ROOT)/firmware/common/protocol
CPPFLAGS = -I$(AP)/include -I$(HAND) -I$(RF)/include -I$(M1) -Ibuild/stubs -include ../voice_udp/idf_shim.h
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SAN = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SRC = test_hand.c $(AP)/ap_sta.c $(HAND)/hand_ap_tx.c $(RF)/rf_tx.c $(M1)/protocol.c $(M1)/cobs.c
HEADERS = ../voice_udp/idf_shim.h ../hand/idf_shim.h $(AP)/include/ap_sta.h $(HAND)/hand_ap_tx.h
SCENARIOS = normal timeout duplicate bad_callback overflow send_error inline_wrap
CHANNELS = 4 6 7 11
.PHONY: test sanitize sources
build/stubs:
	mkdir -p build/stubs/freertos
	for name in sdkconfig esp_mac esp_wifi esp_now esp_log esp_timer esp_event esp_netif nvs_flash esp_idf_version freertos/FreeRTOS freertos/queue; do touch build/stubs/$$name.h; done
	touch $@
build/test: $(SRC) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SRC) -o $@
build/sanitize: $(SRC) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SAN) $(SRC) -o $@
sources:
	cmake -DDYNAMIC=0 -P check_sources.cmake
	cmake -DDYNAMIC=1 -P check_sources.cmake
test: sources build/test
	for channel in $(CHANNELS); do for scenario in $(SCENARIOS); do ./build/test $$scenario $$channel || exit 1; done; done
sanitize: build/sanitize
	for channel in $(CHANNELS); do for scenario in $(SCENARIOS); do ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize $$scenario $$channel || exit 1; done; done
