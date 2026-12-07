CC = gcc
FW = ../../firmware/stm32_controller
CPPFLAGS = -I$(FW)/EncoderSpeed/Inc -I$(FW)/M7SpeedBench/Inc -I$(FW)/M6DualBench/Inc -I$(FW)/M6Bench/Inc -I$(FW)/M6EncoderBench/Inc -I../dual_motor_encoder/fake_hal
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
CORE = $(FW)/EncoderSpeed/Src/encoder_speed.c $(FW)/EncoderSpeed/Src/wheel_speed.c
BENCH = $(FW)/M7SpeedBench/Src/speed_bench.c $(FW)/M6DualBench/Src/dual_hw.c $(FW)/M6EncoderBench/Src/stm32_encoder.c $(FW)/M6EncoderBench/Src/encoder_count.c
HEADERS = $(wildcard $(FW)/EncoderSpeed/Inc/*.h $(FW)/M7SpeedBench/Inc/*.h $(FW)/M6DualBench/Inc/*.h $(FW)/M6Bench/Inc/*.h $(FW)/M6EncoderBench/Inc/*.h) ../dual_motor_encoder/fake_hal/stm32f4xx_hal.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/core: test_speed.c $(CORE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) test_speed.c $(CORE) -lm -o $@
build/core_san: test_speed.c $(CORE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) test_speed.c $(CORE) -lm -o $@
build/bench: test_bench.c $(CORE) $(BENCH) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) test_bench.c $(CORE) $(BENCH) -lm -o $@
build/bench_san: test_bench.c $(CORE) $(BENCH) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) test_bench.c $(CORE) $(BENCH) -lm -o $@
test: build/core build/bench
	python3 check_profile.py
	python3 test_decode.py
	./build/core
	./build/bench
sanitize: build/core_san build/bench_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/core_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/bench_san
