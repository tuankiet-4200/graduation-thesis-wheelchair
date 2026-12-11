CC = gcc
COMP = ../../firmware/esp32_hand/components
M1 = ../../firmware/common/protocol
BR = ../../firmware/esp32_bridge/components/bridge_core
CPPFLAGS = -I$(COMP)/hand_control_input/include -I$(COMP)/hand_gesture/include -I$(COMP)/hand_policy/include -I$(M1) -I$(BR)/include
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SRC = test_input.c $(COMP)/hand_control_input/hand_control_input.c $(COMP)/hand_gesture/hand_gesture.c $(COMP)/hand_policy/hand_policy.c $(M1)/protocol.c $(M1)/cobs.c $(M1)/uart_parser.c $(BR)/bridge_core.c
HEADERS = $(wildcard $(COMP)/hand_control_input/include/*.h $(COMP)/hand_gesture/include/*.h $(COMP)/hand_policy/include/*.h $(M1)/*.h)
.PHONY: test sanitize
build:
	mkdir -p $@
build/test: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SRC) -lm -o $@
build/sanitize: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all $(SRC) -lm -o $@
test: build/test
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
