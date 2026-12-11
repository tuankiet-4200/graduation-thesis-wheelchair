CC ?= gcc
COMMON = ../../firmware/common
APP = ../../firmware/esp32_hand
RF = ../../firmware/esp32_components/espnow_link
SRC = test_hand_app.c $(COMMON)/icr/icr.c $(COMMON)/protocol/protocol.c $(COMMON)/protocol/cobs.c $(APP)/components/hand_gesture/hand_gesture.c $(APP)/components/hand_control_input/hand_control_input.c $(APP)/components/hand_policy/hand_policy.c
INC = -Ibuild/stubs -I$(COMMON)/icr -I$(COMMON)/input -I$(COMMON)/protocol -I$(RF)/include -I$(APP)/components/hand_control_input/include -I$(APP)/components/hand_gesture/include -I$(APP)/components/hand_policy/include -I$(APP)/components/mpu6050/include -DCONFIG_ICR_ENABLED=1
FLAGS = -std=c11 -O1 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
CASES = late same_loop missing api_failure integrity classifier_forward classifier_backward classifier_left classifier_right invalid_idle
.PHONY: test sanitize
build/stubs: Makefile
	mkdir -p build/stubs/driver build/stubs/freertos
	for name in sdkconfig esp_random bootloader_random esp_log esp_timer freertos/FreeRTOS freertos/task freertos/queue driver/gpio; do touch build/stubs/$$name.h; done
	touch $@
build/test: $(SRC) $(COMMON)/icr/icr.h $(APP)/components/hand_control_input/include/hand_control_input.h ../icr_bridge/idf_shim.h $(APP)/main/app_icr.c $(RF)/include/espnow_link.h | build/stubs
	$(CC) $(FLAGS) $(INC) $(SRC) -lm -o $@
build/sanitize: $(SRC) $(COMMON)/icr/icr.h $(APP)/components/hand_control_input/include/hand_control_input.h ../icr_bridge/idf_shim.h $(APP)/main/app_icr.c $(RF)/include/espnow_link.h | build/stubs
	$(CC) $(FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie $(INC) $(SRC) -lm -o $@
test: build/test
	for scenario in $(CASES); do ./build/test $$scenario || exit 1; done
sanitize: build/sanitize
	for scenario in $(CASES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize $$scenario || exit 1; done
