CC = gcc
CORE = ../../firmware/stm32_controller/Core
CPPFLAGS = -I$(CORE)/Inc -I../../firmware/common/control -I../../firmware/common/protocol
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SOURCES = test_slicing.c $(CORE)/Src/work_budget.c
HEADERS = $(wildcard $(CORE)/Inc/*.h ../../firmware/common/control/*.h ../../firmware/common/protocol/*.h)
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_slicing: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_slicing_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test_slicing
	./build/test_slicing
sanitize: build/test_slicing_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_slicing_sanitize
