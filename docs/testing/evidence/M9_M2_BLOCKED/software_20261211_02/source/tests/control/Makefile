CC = gcc
CPPFLAGS = -I../../firmware/common/control -I../../firmware/common/protocol
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
CONTROL = ../../firmware/common/control
PROTOCOL = ../../firmware/common/protocol
SOURCES = test_control.c $(CONTROL)/grant_engine.c $(CONTROL)/command_manager.c \
          $(CONTROL)/safety_fsm.c $(CONTROL)/mock_motor.c \
          $(PROTOCOL)/protocol.c $(PROTOCOL)/cobs.c $(PROTOCOL)/uart_parser.c
HEADERS = $(wildcard $(CONTROL)/*.h $(PROTOCOL)/*.h)
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all

.PHONY: all test sanitize
all: build/test_control
build:
	mkdir -p $@
build/test_control: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_control_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test_control
	./build/test_control
sanitize: build/test_control_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_control_sanitize
