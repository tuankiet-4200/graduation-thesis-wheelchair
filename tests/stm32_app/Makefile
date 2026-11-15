CC = gcc
CPPFLAGS = -I../../firmware/stm32_controller/Core/Inc \
           -I../../firmware/common/protocol -I../../firmware/common/control
LINK_SOURCES = ../../firmware/stm32_controller/Core/Src/grant_link.c ../../firmware/stm32_controller/Core/Src/uart_transport.c ../../firmware/stm32_controller/Core/Src/rx_commit.c
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_stm32_app.c ../../firmware/stm32_controller/Core/Src/stm32_app.c \
          $(wildcard ../../firmware/common/protocol/*.c ../../firmware/common/control/*.c)
SOURCES += $(LINK_SOURCES)
HEADERS = ../../firmware/stm32_controller/Core/Inc/stm32_app.h \
          $(wildcard ../../firmware/common/protocol/*.h ../../firmware/common/control/*.h)
HEADERS += ../../firmware/stm32_controller/Core/Inc/rx_commit.h ../../firmware/stm32_controller/Core/Inc/grant_link.h ../../firmware/stm32_controller/Core/Inc/uart_transport.h
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all

.PHONY: all test sanitize
all: build/test_stm32_app
build:
	mkdir -p $@
build/test_stm32_app: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_stm32_app_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test_stm32_app
	./build/test_stm32_app
sanitize: build/test_stm32_app_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_stm32_app_sanitize

HEADERS += ../../firmware/stm32_controller/Core/Inc/work_hooks.h

HEADERS += ../../firmware/stm32_controller/Core/Inc/rx_backlog_trace.h
