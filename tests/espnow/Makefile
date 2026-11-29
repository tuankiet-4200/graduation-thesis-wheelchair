CC = gcc
COMP = ../../firmware/esp32_components/espnow_bench
M1 = ../../firmware/common/protocol
CPPFLAGS = -I$(COMP)/include -I$(M1)
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SRC = test_rf_bench.c $(COMP)/rf_bench.c $(M1)/protocol.c $(M1)/cobs.c
HEADERS = $(COMP)/include/rf_bench.h $(M1)/protocol.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/test: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SRC) -o $@
build/sanitize: $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all $(SRC) -o $@
test: build/test
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
