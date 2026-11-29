CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -Ifake_hal -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control -DSTM32_DEMO_RUNTIME=1 -DSTM32_UART_DIAGNOSTIC_MODE=0 -DSTM32_UART_PROFILE=0 -DSTM32_PREFAULT_TRACE=0 -DSTM32_RX_BACKLOG_TRACE=0
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
# Intentionally NO work_budget or optional profiling source. Link must succeed.
SOURCES = test_demo.c $(addprefix $(CORE)/Src/,demo_runtime.c stm32_runtime.c runtime_foundation.c stm32_app.c stm32_uart2.c uart_transport.c grant_link.c rx_commit.c usart2_loopback.c usart2_fault_test.c) $(wildcard $(COMMON)/protocol/*.c $(COMMON)/control/*.c)
HEADERS = $(wildcard $(CORE)/Inc/*.h $(COMMON)/protocol/*.h $(COMMON)/control/*.h) fake_hal/stm32f4xx_hal.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_demo: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_demo_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
MODES = progression stop-first report-first malformed fe ore overflow backlog disconnect bridge-reset hand-reset deadline clock rng-timeout gate-race reinit tx-timeout cadence
MODES += recover-run recover-early recover-stale-ack recover-ack-stop recover-timeout recover-stop-first recover-report-first recover-cycles recover-tx recover-critical-clock recover-critical-deadline recover-rng
MODES += recover-estop recover-uncertified
MODES += recover-held-direction
MODES += recover-ack-recovery
test: build/test_demo
	python3 check_profile.py
	for mode in $(MODES); do ./build/test_demo $$mode || exit 1; done
	@if nm build/test_demo | rg -q ' (wb_begin|wb_end|gl_poll|stm32_app_runtime_uart_continue|up_uart_begin|rbt_sample|pft_begin)$$'; then echo 'FAIL advanced path linked'; exit 1; fi
	@echo 'PASS Demo link excludes WB/continuation/profiler entry points'
sanitize: build/test_demo_sanitize
	for mode in $(MODES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_demo_sanitize $$mode || exit 1; done
