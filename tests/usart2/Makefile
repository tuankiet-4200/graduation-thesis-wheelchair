CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_uart_transport.c $(CORE)/Src/uart_transport.c $(CORE)/Src/usart2_loopback.c \
          $(wildcard $(COMMON)/protocol/*.c)
HEADERS = $(CORE)/Inc/uart_transport.h $(CORE)/Inc/usart2_loopback.h \
          $(wildcard $(COMMON)/protocol/*.h) ../protocol/reference_vectors.h
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
BINDING_SOURCES = test_stm32_uart2.c $(CORE)/Src/stm32_uart2.c $(CORE)/Src/stm32_app.c \
                  $(filter-out test_uart_transport.c,$(SOURCES)) $(wildcard $(COMMON)/control/*.c)
BINDING_HEADERS = fake_hal/stm32f4xx_hal.h $(CORE)/Inc/stm32_uart2.h $(CORE)/Inc/stm32_app.h \
                  $(wildcard $(COMMON)/control/*.h)
.PHONY: all test sanitize
all: build/test_uart_transport build/test_stm32_uart2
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
test: build/test_uart_transport build/test_stm32_uart2
	./build/test_uart_transport
	./build/test_stm32_uart2
sanitize: build/test_uart_transport_sanitize build/test_stm32_uart2_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_transport_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_stm32_uart2_sanitize
