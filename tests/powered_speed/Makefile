CC = gcc
FW = ../../firmware/stm32_controller
CPPFLAGS = -I$(FW)/EncoderSpeed/Inc -I$(FW)/M7PoweredSpeedBench/Inc -I$(FW)/M7CalibrationBench/Inc -I$(FW)/M6DualBench/Inc -I$(FW)/M6Bench/Inc -I$(FW)/M6EncoderBench/Inc -I../dual_motor_encoder/fake_hal
CPPFLAGS += -DSTM32_M7_POWERED_SPEED_BENCH=1 -DM7_BENCH_ALLOW_VM=1 -DM7_PROFILE_ID=2 -Dg_m71_input=g_m71c_input -Dg_m71_status=g_m71c_execution_status -Dg_m71_snapshot=g_m71c_execution_snapshot -Dg_m71_snapshot_request=g_m71c_execution_snapshot_request
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SOURCES = test_powered_speed.c $(FW)/M7PoweredSpeedBench/Src/powered_speed_bench.c $(FW)/M7CalibrationBench/Src/calibration_bench.c $(FW)/EncoderSpeed/Src/encoder_speed.c $(FW)/EncoderSpeed/Src/wheel_speed.c $(FW)/M6DualBench/Src/dual_hw.c $(FW)/M6EncoderBench/Src/stm32_encoder.c $(FW)/M6EncoderBench/Src/encoder_count.c
HEADERS = $(wildcard $(FW)/M7PoweredSpeedBench/Inc/*.h $(FW)/M7CalibrationBench/Inc/*.h $(FW)/EncoderSpeed/Inc/*.h $(FW)/M6DualBench/Inc/*.h $(FW)/M6Bench/Inc/*.h $(FW)/M6EncoderBench/Inc/*.h) ../dual_motor_encoder/fake_hal/stm32f4xx_hal.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/test: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -lm -o $@
build/sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -lm -o $@
test: build/test
	python3 check_profile.py
	python3 test_helper.py
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
