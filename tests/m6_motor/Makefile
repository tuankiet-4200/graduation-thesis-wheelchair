CC = gcc
BENCH = ../../firmware/stm32_controller/M6Bench
CPPFLAGS = -Ifake_hal -I$(BENCH)/Inc
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SOURCES = test_motor.c $(BENCH)/Src/tb6612_motor.c $(BENCH)/Src/m6_bench.c
HEADERS = fake_hal/stm32f4xx_hal.h $(wildcard $(BENCH)/Inc/*.h)
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_motor: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_motor_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test_motor
	python3 check_profile.py
	./build/test_motor
sanitize: build/test_motor_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_motor_sanitize
