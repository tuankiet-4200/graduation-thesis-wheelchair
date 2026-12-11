CC = gcc
COMP = ../../firmware/esp32_hand/components
COMMON = ../../firmware/common
CORE = ../../firmware/stm32_controller/Core
ACK = ../../firmware/stm32_controller/M9Input
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
HAND_FLAGS = -DPHYSICAL_BUTTON_TEST -I$(COMP)/hand_control_input/include -I$(COMP)/hand_gesture/include -I$(COMP)/hand_policy/include -I$(COMMON)/input -I$(COMMON)/protocol -I../../firmware/esp32_bridge/components/bridge_core/include
HAND_SRC = ../hand_control_input/test_input.c $(COMP)/hand_control_input/hand_control_input.c $(COMP)/hand_control_input/hand_button.c $(COMP)/hand_gesture/hand_gesture.c $(COMP)/hand_policy/hand_policy.c $(COMMON)/protocol/protocol.c $(COMMON)/protocol/cobs.c $(COMMON)/protocol/uart_parser.c ../../firmware/esp32_bridge/components/bridge_core/bridge_core.c
ACK_FLAGS = -DSTM32_M9_RX_CHECKPOINTS=1 -DUT_RX_SLICE_BYTES=32 -DPHYSICAL_ACK_TEST -DSTM32_M9_LOCAL_ACK=1 -DSTM32_DEMO_RUNTIME=1 -DSTM32_UART_PROFILE=0 -DSTM32_UART_DIAGNOSTIC_MODE=0 -DSTM32_PREFAULT_TRACE=0 -DSTM32_RX_BACKLOG_TRACE=0 -I../demo_runtime/fake_hal -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control -I$(COMMON)/input -I$(ACK)/Inc -include gpio_shim.h
ACK_SRC = ../demo_runtime/test_demo.c $(ACK)/Src/m9_local_ack.c $(addprefix $(CORE)/Src/,demo_runtime.c stm32_runtime.c runtime_foundation.c stm32_app.c stm32_uart2.c uart_transport.c grant_link.c rx_commit.c usart2_loopback.c usart2_fault_test.c) $(wildcard $(COMMON)/protocol/*.c $(COMMON)/control/*.c)
HEADERS = $(COMMON)/input/momentary_button.h hand_fixture.inc ack_fixture.inc gpio_shim.h $(wildcard $(COMP)/hand_control_input/include/*.h $(ACK)/Inc/*.h $(CORE)/Inc/*.h)
MODES = physical-ack physical-held-boot physical-early physical-bounce physical-active-fault physical-context physical-tx-cancel
.PHONY: test sanitize
build:
	mkdir -p $@
build/hand: $(HAND_SRC) $(HEADERS) Makefile | build
	$(CC) $(HAND_FLAGS) $(CFLAGS) $(HAND_SRC) -lm -o $@
build/hand_san: $(HAND_SRC) $(HEADERS) Makefile | build
	$(CC) $(HAND_FLAGS) $(CFLAGS) $(SANFLAGS) $(HAND_SRC) -lm -o $@
build/ack: $(ACK_SRC) $(HEADERS) Makefile | build
	$(CC) $(ACK_FLAGS) $(CFLAGS) $(ACK_SRC) -o $@
build/ack_san: $(ACK_SRC) $(HEADERS) Makefile | build
	$(CC) $(ACK_FLAGS) $(CFLAGS) $(SANFLAGS) $(ACK_SRC) -o $@
test: build/hand build/ack
	./build/hand
	for mode in $(MODES); do ./build/ack $$mode || exit 1; done
sanitize: build/hand_san build/ack_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/hand_san
	for mode in $(MODES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/ack_san $$mode || exit 1; done
