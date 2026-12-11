CC = gcc
ROOT = ../..
GO = $(ROOT)/firmware/esp32_components/gesture_observation
MPU = $(ROOT)/firmware/esp32_hand/components/mpu6050
HG = $(ROOT)/firmware/esp32_hand/components/hand_gesture
M1 = $(ROOT)/firmware/common/protocol
BR = $(ROOT)/firmware/esp32_bridge/components/bridge_core
CPPFLAGS = -I$(GO)/include -I$(MPU)/include -I$(HG)/include -I$(M1) -I$(BR)/include
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SRC = test_observation_rf.c $(GO)/gesture_observation.c $(MPU)/mpu_observation.c \
      $(HG)/hand_gesture.c $(M1)/protocol.c $(M1)/cobs.c $(M1)/uart_parser.c $(BR)/bridge_core.c
HEADERS = $(wildcard $(GO)/include/*.h $(MPU)/include/*.h $(HG)/include/*.h $(M1)/*.h $(BR)/include/*.h)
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
