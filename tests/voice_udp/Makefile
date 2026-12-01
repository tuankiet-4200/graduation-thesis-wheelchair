CC = gcc
ROOT = ../..
APP = $(ROOT)/firmware/esp32_bridge/main
M1 = $(ROOT)/firmware/common/protocol
GO = $(ROOT)/firmware/esp32_components/gesture_observation
IDF_PATH ?= $(HOME)/esp/esp-idf
VOICE_ROOT ?= $(abspath $(ROOT)/../graduation-thesis-voice)
JSON = $(IDF_PATH)/components/json/cJSON
CPPFLAGS = -I$(APP) -I$(JSON) -I$(M1) -I$(GO)/include
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SAN = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
CODEC = $(APP)/voice_udp_protocol.c $(JSON)/cJSON.c
SOCKET = $(CODEC) $(APP)/voice_udp_listener.c
IDF = $(APP)/bridge_wifi_sta.c $(APP)/bridge_udp_observer.c $(GO)/gesture_observation.c $(M1)/protocol.c $(M1)/cobs.c
AP = $(ROOT)/firmware/esp32_components/ap_sta
AP_IDF = $(AP)/ap_sta.c $(filter-out $(APP)/bridge_wifi_sta.c,$(IDF))
CHANNELS = 4 6 7 11
AP_TESTS = $(addprefix build/test_ap_,$(CHANNELS))
AP_SANITIZERS = $(addprefix build/test_ap_san_,$(CHANNELS))
HEADERS = $(AP)/include/ap_sta.h $(wildcard $(APP)/*.h)
.PHONY: test sanitize sources
build:
	mkdir -p $@
build/stubs: Makefile | build
	mkdir -p build/stubs/freertos
	for name in sdkconfig esp_idf_version esp_wifi esp_event esp_netif esp_log nvs_flash esp_now esp_timer esp_mac freertos/FreeRTOS freertos/queue; do touch build/stubs/$$name.h; done
	touch $@
build/test: test_protocol.c $(CODEC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) test_protocol.c $(CODEC) -lm -o $@
build/host_server: host_server.c $(SOCKET) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) host_server.c $(SOCKET) -lm -o $@
build/test_idf: test_idf.c idf_shim.h $(IDF) $(CODEC) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) -Ibuild/stubs -include idf_shim.h $(CFLAGS) test_idf.c $(IDF) $(CODEC) -lm -o $@
build/test_idf_ch7: test_idf.c idf_shim.h $(IDF) $(CODEC) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) -Ibuild/stubs -include idf_shim.h -DTEST_AP_CHANNEL=7 $(CFLAGS) test_idf.c $(IDF) $(CODEC) -lm -o $@
build/test_sanitize: test_protocol.c $(CODEC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SAN) test_protocol.c $(CODEC) -lm -o $@
build/test_idf_sanitize: test_idf.c idf_shim.h $(IDF) $(CODEC) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) -Ibuild/stubs -include idf_shim.h $(CFLAGS) $(SAN) test_idf.c $(IDF) $(CODEC) -lm -o $@
build/test_idf_ch7_sanitize: test_idf.c idf_shim.h $(IDF) $(CODEC) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) -Ibuild/stubs -include idf_shim.h -DTEST_AP_CHANNEL=7 $(CFLAGS) $(SAN) test_idf.c $(IDF) $(CODEC) -lm -o $@
build/test_ap_%: test_idf.c idf_shim.h $(AP_IDF) $(CODEC) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) -I$(AP)/include -Ibuild/stubs -include idf_shim.h -DTEST_AP_STA_PROFILE=1 -DTEST_AP_CHANNEL=$* $(CFLAGS) test_idf.c $(AP_IDF) $(CODEC) -lm -o $@
build/test_ap_san_%: test_idf.c idf_shim.h $(AP_IDF) $(CODEC) $(HEADERS) Makefile | build/stubs
	$(CC) $(CPPFLAGS) -I$(AP)/include -Ibuild/stubs -include idf_shim.h -DTEST_AP_STA_PROFILE=1 -DTEST_AP_CHANNEL=$* $(CFLAGS) $(SAN) test_idf.c $(AP_IDF) $(CODEC) -lm -o $@
sources:
	cmake -P check_sources.cmake
test: sources build/test build/test_idf build/test_idf_ch7 build/host_server $(AP_TESTS)
	./build/test
	./build/test_idf
	./build/test_idf_ch7
	for channel in $(CHANNELS); do ./build/test_ap_$$channel || exit 1; done
	PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$(VOICE_ROOT)/tools/voice python3 -B test_codec.py ./build/host_server
sanitize: build/test_sanitize build/test_idf_sanitize build/test_idf_ch7_sanitize $(AP_SANITIZERS)
	ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_sanitize
	ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_idf_sanitize
	ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_idf_ch7_sanitize
	for channel in $(CHANNELS); do ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_ap_san_$$channel || exit 1; done
