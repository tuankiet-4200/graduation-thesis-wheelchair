CC = gcc
BRIDGE = ../../firmware/esp32_bridge/components/bridge_core
COMMON = ../../firmware/common
STM = ../../firmware/stm32_controller/Core
CPPFLAGS = -I$(BRIDGE)/include -I$(COMMON)/protocol -I$(COMMON)/control -I$(STM)/Inc
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
CORE = $(BRIDGE)/bridge_core.c $(wildcard $(COMMON)/protocol/*.c)
LINK = $(STM)/Src/grant_link.c $(STM)/Src/rx_commit.c $(STM)/Src/uart_transport.c $(wildcard $(COMMON)/control/*.c)
HEADERS = $(wildcard $(BRIDGE)/include/*.h $(COMMON)/protocol/*.h $(COMMON)/control/*.h $(STM)/Inc/*.h)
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
test: build/test_bridge build/test_link
	./build/test_bridge
	./build/test_link
sanitize: build/test_bridge_sanitize build/test_link_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_bridge_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_link_sanitize

HEADERS += ../../firmware/stm32_controller/Core/Inc/work_hooks.h
