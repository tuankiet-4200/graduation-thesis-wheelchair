CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_uart_transport.c $(CORE)/Src/uart_transport.c $(CORE)/Src/usart2_loopback.c \
          $(CORE)/Src/usart2_fault_test.c \
          $(wildcard $(COMMON)/protocol/*.c)
HEADERS = $(CORE)/Inc/uart_transport.h $(CORE)/Inc/usart2_loopback.h \
          $(CORE)/Inc/usart2_fault_test.h \
          $(wildcard $(COMMON)/protocol/*.h) ../protocol/reference_vectors.h
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
BINDING_SOURCES = test_stm32_uart2.c $(CORE)/Src/stm32_uart2.c $(CORE)/Src/stm32_app.c \
                  $(filter-out test_uart_transport.c,$(SOURCES)) $(wildcard $(COMMON)/control/*.c)
BINDING_SOURCES += $(CORE)/Src/grant_link.c $(CORE)/Src/rx_commit.c fake_runtime_clock.c
BINDING_HEADERS = fake_hal/stm32f4xx_hal.h $(CORE)/Inc/stm32_uart2.h $(CORE)/Inc/stm32_app.h \
                  $(wildcard $(COMMON)/control/*.h)
BINDING_HEADERS += $(CORE)/Inc/rx_commit.h $(CORE)/Inc/stm32_runtime.h $(CORE)/Inc/grant_link.h
FAULT_SOURCES = test_uart_faults.c $(filter-out test_stm32_uart2.c,$(BINDING_SOURCES))
.PHONY: all test sanitize
all: build/test_uart_transport build/test_stm32_uart2 build/test_uart_faults
build:
	mkdir -p $@
build/test_uart_transport: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_uart_transport_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
build/test_stm32_uart2: $(BINDING_SOURCES) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(BINDING_SOURCES) -o $@
build/test_stm32_uart2_sanitize: $(BINDING_SOURCES) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(BINDING_SOURCES) -o $@
build/test_uart_faults: $(FAULT_SOURCES) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(FAULT_SOURCES) -o $@
build/test_uart_faults_sanitize: $(FAULT_SOURCES) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(FAULT_SOURCES) -o $@
test: build/test_uart_transport build/test_stm32_uart2 build/test_uart_faults
	./build/test_uart_transport
	./build/test_stm32_uart2
	./build/test_stm32_uart2 --grant-runtime
	./build/test_uart_faults
	./build/test_uart_faults --abort-fail
	./build/test_uart_faults --init-fail
	./build/test_uart_faults --abort-defer
	./build/test_uart_faults --drop-echo
	./build/test_uart_faults --stale-probe
	./build/test_uart_faults --runtime-guard
sanitize: build/test_uart_transport_sanitize build/test_stm32_uart2_sanitize build/test_uart_faults_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_transport_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_stm32_uart2_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_stm32_uart2_sanitize --grant-runtime
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --abort-fail
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --init-fail
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --abort-defer
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --drop-echo
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --stale-probe
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --runtime-guard
