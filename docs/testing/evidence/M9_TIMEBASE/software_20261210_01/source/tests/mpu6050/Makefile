CC = gcc
COMP = ../../firmware/esp32_hand/components/mpu6050
CPPFLAGS = -I$(COMP)/include
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_mpu6050.c $(COMP)/mpu6050.c
HEADERS = $(COMP)/include/mpu6050.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/test: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -lm -o $@
build/sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all $(SOURCES) -lm -o $@
test: build/test
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
