CC = gcc
HAND = ../../firmware/esp32_hand/components/hand_policy
RF = ../../firmware/esp32_components/espnow_link
M1 = ../../firmware/common/protocol
CPPFLAGS = -I$(HAND)/include -I$(RF)/include -I$(M1)
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SRC = test_policy.c $(HAND)/hand_policy.c $(RF)/rf_tx.c $(M1)/protocol.c $(M1)/cobs.c
HEADERS = $(HAND)/include/hand_policy.h $(RF)/include/espnow_link.h $(M1)/protocol.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/test: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SRC) -o $@
build/sanitize: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all $(SRC) -o $@
build/sdk_stubs: Makefile | build
	mkdir -p build/sdk_stubs/freertos
	for header in sdkconfig esp_idf_version esp_log esp_mac esp_wifi esp_now esp_event esp_netif esp_timer nvs_flash freertos/FreeRTOS freertos/queue; do touch build/sdk_stubs/$$header.h; done
	touch $@
ADAPTER_SRC = test_idf.c $(HAND)/hand_policy.c $(RF)/espnow_link.c $(RF)/rf_tx.c $(M1)/protocol.c $(M1)/cobs.c
build/adapter: $(ADAPTER_SRC) idf_shim.h $(HEADERS) Makefile build/sdk_stubs
	$(CC) $(CPPFLAGS) -Ibuild/sdk_stubs -include idf_shim.h $(CFLAGS) $(ADAPTER_SRC) -o $@
build/adapter_sanitize: $(ADAPTER_SRC) idf_shim.h $(HEADERS) Makefile build/sdk_stubs
	$(CC) $(CPPFLAGS) -Ibuild/sdk_stubs -include idf_shim.h $(CFLAGS) -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all $(ADAPTER_SRC) -o $@
build/adapter_observation: $(ADAPTER_SRC) idf_shim.h $(HEADERS) Makefile build/sdk_stubs
	$(CC) $(CPPFLAGS) -Ibuild/sdk_stubs -include idf_shim.h -DCONFIG_RF_OBSERVATION_ENABLED=1 $(CFLAGS) $(ADAPTER_SRC) -o $@
build/adapter_observation_sanitize: $(ADAPTER_SRC) idf_shim.h $(HEADERS) Makefile build/sdk_stubs
	$(CC) $(CPPFLAGS) -Ibuild/sdk_stubs -include idf_shim.h -DCONFIG_RF_OBSERVATION_ENABLED=1 $(CFLAGS) -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all $(ADAPTER_SRC) -o $@
test: build/test build/adapter build/adapter_observation
	./build/test
	for scenario in queue timeout duplicate send_error obs_off queued_delay callback_late callback_drop slow_submit inline_wrap caller_clock; do ./build/adapter $$scenario || exit 1; done
	for scenario in queue timeout duplicate send_error multiplex obs_mailbox obs_timeout stale_owner stop_during_obs five_then_sixth queued_delay callback_late callback_drop slow_submit inline_wrap caller_clock; do ./build/adapter_observation $$scenario || exit 1; done
sanitize: build/sanitize build/adapter_sanitize build/adapter_observation_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
	for scenario in queue timeout duplicate send_error obs_off queued_delay callback_late callback_drop slow_submit inline_wrap caller_clock; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/adapter_sanitize $$scenario || exit 1; done
	for scenario in queue timeout duplicate send_error multiplex obs_mailbox obs_timeout stale_owner stop_during_obs five_then_sixth queued_delay callback_late callback_drop slow_submit inline_wrap caller_clock; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/adapter_observation_sanitize $$scenario || exit 1; done
