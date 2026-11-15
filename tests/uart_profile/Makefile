CC = gcc
CORE = ../../firmware/stm32_controller/Core
CPPFLAGS = -DSTM32_UART_PROFILE=1 -Ifake_hal -I$(CORE)/Inc
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SOURCES = test_uart_profile.c $(CORE)/Src/uart_profile.c
HEADERS = fake_hal/stm32f4xx_hal.h $(CORE)/Inc/uart_profile.h
CASES = accounting fe recovery offline lifecycle wrap invalid empty
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_profile: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_profile_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test_profile
	@set -e; for c in $(CASES); do ./build/test_profile $$c; done
sanitize: build/test_profile_sanitize
	@set -e; for c in $(CASES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_profile_sanitize $$c; done
