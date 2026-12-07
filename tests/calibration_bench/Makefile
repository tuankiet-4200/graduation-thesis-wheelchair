CC = gcc
FW = ../../firmware/stm32_controller
CPPFLAGS = -I$(FW)/M6DualBench/Inc -I$(FW)/M6Bench/Inc -I$(FW)/M6EncoderBench/Inc -I../dual_motor_encoder/fake_hal -I$(FW)/M7CalibrationBench/Inc
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SOURCES = test_calibration.c $(FW)/M6DualBench/Src/dual_hw.c $(FW)/M7CalibrationBench/Src/calibration_bench.c $(FW)/M6EncoderBench/Src/stm32_encoder.c $(FW)/M6EncoderBench/Src/encoder_count.c
HEADERS = $(wildcard $(FW)/M7CalibrationBench/Inc/*.h $(FW)/M6DualBench/Inc/*.h $(FW)/M6EncoderBench/Inc/*.h $(FW)/M6Bench/Inc/*.h) ../dual_motor_encoder/fake_hal/stm32f4xx_hal.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/off: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/powered_mock: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -DM7_BENCH_ALLOW_VM=1 -DM7_PROFILE_ID=2 $(SOURCES) -o $@
build/off_san: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
build/powered_mock_san: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) -DM7_BENCH_ALLOW_VM=1 -DM7_PROFILE_ID=2 $(SOURCES) -o $@
test: build/off build/powered_mock
	python3 check_profile.py
	python3 test_helper.py
	./build/off
	./build/powered_mock
sanitize: build/off_san build/powered_mock_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/off_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/powered_mock_san
