CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -DSTM32_RX_BACKLOG_TRACE=1 -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SOURCES = test_trace.c $(CORE)/Src/rx_backlog_trace.c $(CORE)/Src/work_budget.c \
          $(CORE)/Src/grant_link.c $(CORE)/Src/uart_transport.c $(CORE)/Src/rx_commit.c \
          $(wildcard $(COMMON)/protocol/*.c $(COMMON)/control/*.c)
HEADERS = ../grant_link/test_grant_link.c $(wildcard $(CORE)/Inc/*.h $(COMMON)/protocol/*.h $(COMMON)/control/*.h)
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_trace: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_trace_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test_trace
	python3 test_startup_order.py
	./build/test_trace
	./build/test_trace --bench
sanitize: build/test_trace_sanitize
	python3 test_startup_order.py
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_trace_sanitize
