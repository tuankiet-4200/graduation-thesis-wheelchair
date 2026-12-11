CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
ACK = ../../firmware/stm32_controller/M9Input
CPPFLAGS = -I$(COMMON)/control -I$(COMMON)/protocol
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SRC = test_core.c $(wildcard $(COMMON)/control/*.c $(COMMON)/protocol/*.c)
HEADERS = $(wildcard $(COMMON)/control/*.h $(COMMON)/protocol/*.h) ../control/test_control.c
MODES = fresh snapshot-freeze stale176 same-batch active-fault stop-cancel session-cancel prepare-expired commit-expired
.PHONY: test sanitize
build:
	mkdir -p $@
build/core_on: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) -DSF_ACK_DIAGNOSTICS=1 $(CFLAGS) $(SRC) -o $@
build/core_off: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SRC) -o $@
build/core_on_san: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) -DSF_ACK_DIAGNOSTICS=1 $(CFLAGS) $(SANFLAGS) $(SRC) -o $@
build/core_off_san: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SRC) -o $@
test: build/core_on build/core_off
	for binary in build/core_on build/core_off; do for mode in $(MODES); do ./$$binary $$mode || exit 1; done; done
sanitize: build/core_on_san build/core_off_san
	for binary in build/core_on_san build/core_off_san; do for mode in $(MODES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./$$binary $$mode || exit 1; done; done
RUNTIME_FLAGS = -DSTM32_M9_RX_CHECKPOINTS=1 -DUT_RX_SLICE_BYTES=32 -DPHYSICAL_ACK_TEST -DSTM32_M9_LOCAL_ACK=1 -DSTM32_DEMO_RUNTIME=1 -DSTM32_UART_PROFILE=0 -DSTM32_UART_DIAGNOSTIC_MODE=0 -DSTM32_PREFAULT_TRACE=0 -DSTM32_RX_BACKLOG_TRACE=0 -I../demo_runtime/fake_hal -I$(CORE)/Inc -I$(COMMON)/control -I$(COMMON)/protocol -I$(COMMON)/input -I$(ACK)/Inc -include ../physical_input/gpio_shim.h
RUNTIME_SRC = test_runtime.c $(ACK)/Src/m9_local_ack.c $(addprefix $(CORE)/Src/,demo_runtime.c stm32_runtime.c runtime_foundation.c stm32_app.c stm32_uart2.c uart_transport.c grant_link.c rx_commit.c usart2_loopback.c usart2_fault_test.c) $(wildcard $(COMMON)/control/*.c $(COMMON)/protocol/*.c)
RUNTIME_HEADERS = $(wildcard $(CORE)/Inc/*.h $(ACK)/Inc/*.h) ../demo_runtime/test_demo.c ../physical_input/ack_fixture.inc ../physical_input/gpio_shim.h ../demo_runtime/fake_hal/stm32f4xx_hal.h $(HEADERS)
RUNTIME_MODES = api-pending api-prepared physical-fresh physical-stale176 candidate-stop candidate-retry candidate-expire $(addprefix stream-,0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19)
build/runtime_on: $(RUNTIME_SRC) $(RUNTIME_HEADERS) Makefile | build
	$(CC) $(RUNTIME_FLAGS) -DSF_ACK_DIAGNOSTICS=1 $(CFLAGS) $(RUNTIME_SRC) -o $@
build/runtime_off: $(RUNTIME_SRC) $(RUNTIME_HEADERS) Makefile | build
	$(CC) $(RUNTIME_FLAGS) $(CFLAGS) $(RUNTIME_SRC) -o $@
build/runtime_on_san: $(RUNTIME_SRC) $(RUNTIME_HEADERS) Makefile | build
	$(CC) $(RUNTIME_FLAGS) -DSF_ACK_DIAGNOSTICS=1 $(CFLAGS) $(SANFLAGS) $(RUNTIME_SRC) -o $@
build/runtime_off_san: $(RUNTIME_SRC) $(RUNTIME_HEADERS) Makefile | build
	$(CC) $(RUNTIME_FLAGS) $(CFLAGS) $(SANFLAGS) $(RUNTIME_SRC) -o $@
test-runtime: build/runtime_on build/runtime_off
	for binary in build/runtime_on build/runtime_off; do for mode in $(RUNTIME_MODES); do ./$$binary $$mode || exit 1; done; done
sanitize-runtime: build/runtime_on_san build/runtime_off_san
	for binary in build/runtime_on_san build/runtime_off_san; do for mode in $(RUNTIME_MODES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./$$binary $$mode || exit 1; done; done
# Candidate instrumentation ON with existing real Demo/physical Safety scenarios.
REG_SRC = ../demo_runtime/test_demo.c $(filter-out test_runtime.c,$(RUNTIME_SRC))
REG_MODES = recover-run recover-early recover-stale-ack recover-ack-stop recover-timeout recover-cycles recover-tx recover-critical-clock recover-critical-deadline recover-estop recover-uncertified recover-held-direction recover-ack-recovery recover-uart-burst timing-idle timing-cost timing-violation timing-cancel rx-matrix-1ms rx-matrix-2ms rx-matrix-jitter rx-matrix-3p1ms rx-matrix-sustained physical-ack physical-held-boot physical-early physical-bounce physical-active-fault physical-context physical-tx-cancel
build/regression_on: $(REG_SRC) $(RUNTIME_HEADERS) Makefile | build
	$(CC) $(RUNTIME_FLAGS) -DSF_ACK_DIAGNOSTICS=1 $(CFLAGS) $(REG_SRC) -o $@
build/regression_on_san: $(REG_SRC) $(RUNTIME_HEADERS) Makefile | build
	$(CC) $(RUNTIME_FLAGS) -DSF_ACK_DIAGNOSTICS=1 $(CFLAGS) $(SANFLAGS) $(REG_SRC) -o $@
test-regression: build/regression_on build/regression_on_san
	for binary in build/regression_on build/regression_on_san; do for mode in $(REG_MODES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./$$binary $$mode || exit 1; done; done
