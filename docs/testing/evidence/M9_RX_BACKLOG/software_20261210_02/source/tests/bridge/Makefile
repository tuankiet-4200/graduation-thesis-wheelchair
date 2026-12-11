CC = gcc
BRIDGE = ../../firmware/esp32_bridge/components/bridge_core
COMMON = ../../firmware/common
HAND = ../../firmware/esp32_hand/components/hand_policy
STM = ../../firmware/stm32_controller/Core
CPPFLAGS = -I$(BRIDGE)/include -I$(COMMON)/protocol -I$(COMMON)/control -I$(STM)/Inc -I$(HAND)/include
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
CORE = $(BRIDGE)/bridge_core.c $(wildcard $(COMMON)/protocol/*.c)
POLICY = $(HAND)/hand_policy.c $(wildcard $(COMMON)/control/*.c)
LINK = $(STM)/Src/grant_link.c $(STM)/Src/rx_commit.c $(STM)/Src/uart_transport.c $(wildcard $(COMMON)/control/*.c) $(HAND)/hand_policy.c
HEADERS = $(wildcard $(BRIDGE)/include/*.h $(COMMON)/protocol/*.h $(COMMON)/control/*.h $(STM)/Inc/*.h)
HEADERS += $(HAND)/include/hand_policy.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_bridge: test_bridge.c $(CORE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) test_bridge.c $(CORE) -o $@
build/test_link: test_link.c $(CORE) $(LINK) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) test_link.c $(CORE) $(LINK) -o $@
build/test_bridge_sanitize: test_bridge.c $(CORE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) test_bridge.c $(CORE) -o $@
build/test_link_sanitize: test_link.c $(CORE) $(LINK) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) test_link.c $(CORE) $(LINK) -o $@
build/test_forward: test_forward.c $(CORE) $(POLICY) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) test_forward.c $(CORE) $(POLICY) -o $@
build/test_forward_sanitize: test_forward.c $(CORE) $(POLICY) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) test_forward.c $(CORE) $(POLICY) -o $@
test: build/test_bridge build/test_link build/test_forward
	./build/test_bridge
	./build/test_link
	./build/test_forward
sanitize: build/test_bridge_sanitize build/test_link_sanitize build/test_forward_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_bridge_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_link_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_forward_sanitize

HEADERS += ../../firmware/stm32_controller/Core/Inc/work_hooks.h
