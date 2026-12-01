CC = gcc
CPPFLAGS = -I../../firmware/common/protocol
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_protocol.c ../../firmware/common/protocol/protocol.c \
          ../../firmware/common/protocol/cobs.c ../../firmware/common/protocol/uart_parser.c
HEADERS = reference_vectors.h $(wildcard ../../firmware/common/protocol/*.h)
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all

.PHONY: all test sanitize clean
all: build/test_protocol build/test_observation

build:
	mkdir -p $@

build/test_protocol: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@

build/test_protocol_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@

OBS_SOURCES = test_observation.c $(filter-out test_protocol.c,$(SOURCES))
build/test_observation: $(OBS_SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(OBS_SOURCES) -o $@

build/test_observation_sanitize: $(OBS_SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(OBS_SOURCES) -o $@

test: build/test_protocol build/test_observation
	./build/test_protocol
	./build/test_observation

sanitize: build/test_protocol_sanitize build/test_observation_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_protocol_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_observation_sanitize

clean:
	rm -rf build
