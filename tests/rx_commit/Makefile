CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_rx_commit.c $(CORE)/Src/rx_commit.c $(CORE)/Src/uart_transport.c \
          $(wildcard $(COMMON)/protocol/*.c $(COMMON)/control/*.c)
HEADERS = $(CORE)/Inc/rx_commit.h $(CORE)/Inc/uart_transport.h \
          $(wildcard $(COMMON)/protocol/*.h $(COMMON)/control/*.h)
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_rx_commit: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_rx_commit_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test_rx_commit
	./build/test_rx_commit
sanitize: build/test_rx_commit_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_rx_commit_sanitize

HEADERS += ../../firmware/stm32_controller/Core/Inc/work_hooks.h

HEADERS += ../../firmware/stm32_controller/Core/Inc/rx_backlog_trace.h
