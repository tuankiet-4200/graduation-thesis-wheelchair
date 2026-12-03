CC = gcc
ENC = ../../firmware/stm32_controller/M6EncoderBench
MOTOR = ../../firmware/stm32_controller/M6Bench
CPPFLAGS = -I$(ENC)/Inc -I$(MOTOR)/Inc -Ifake_hal -DM6_BENCH_ALLOW_VM=0
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
COUNT = test_count.c $(ENC)/Src/encoder_count.c
ADAPTER = test_adapter.c $(ENC)/Src/encoder_count.c $(ENC)/Src/stm32_encoder.c $(ENC)/Src/encoder_bench.c $(MOTOR)/Src/tb6612_motor.c
HEADERS = $(wildcard $(ENC)/Inc/*.h) $(MOTOR)/Inc/tb6612_motor.h fake_hal/stm32f4xx_hal.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_count: $(COUNT) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(COUNT) -o $@
build/test_adapter: $(ADAPTER) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(ADAPTER) -o $@
build/test_count_sanitize: $(COUNT) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(COUNT) -o $@
build/test_adapter_sanitize: $(ADAPTER) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(ADAPTER) -o $@
test: build/test_count build/test_adapter
	python3 check_profile.py
	./build/test_count
	./build/test_adapter
sanitize: build/test_count_sanitize build/test_adapter_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_count_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_adapter_sanitize
