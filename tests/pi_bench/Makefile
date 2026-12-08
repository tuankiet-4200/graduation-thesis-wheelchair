CC = gcc
FW = ../../firmware/stm32_controller
CPPFLAGS = -I$(FW)/M7PIBench/Inc -I$(FW)/SpeedControl/Inc -I$(FW)/EncoderSpeed/Inc -I$(FW)/M6DualBench/Inc -I$(FW)/M6EncoderBench/Inc -I$(FW)/M6Bench/Inc -I../dual_motor_encoder/fake_hal
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all
SOURCES = test_bench.c $(FW)/M7PIBench/Src/pi_bench.c $(FW)/M7PIBench/Src/pi_driver.c $(FW)/SpeedControl/Src/pi_speed.c $(FW)/EncoderSpeed/Src/encoder_speed.c $(FW)/EncoderSpeed/Src/wheel_speed.c $(FW)/M6DualBench/Src/dual_hw.c $(FW)/M6EncoderBench/Src/stm32_encoder.c $(FW)/M6EncoderBench/Src/encoder_count.c
HEADERS = $(wildcard $(FW)/M7PIBench/Inc/*.h $(FW)/SpeedControl/Inc/*.h $(FW)/EncoderSpeed/Inc/*.h $(FW)/M6DualBench/Inc/*.h $(FW)/M6EncoderBench/Inc/*.h $(FW)/M6Bench/Inc/*.h) ../dual_motor_encoder/fake_hal/stm32f4xx_hal.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/logic: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -lm -o $@
build/powered: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -DM72_ALLOW_VM=1 -DM72_PROFILE=2 $(SOURCES) -lm -o $@
build/logic_san: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -lm -o $@
build/powered_san: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) -DM72_ALLOW_VM=1 -DM72_PROFILE=2 $(SOURCES) -lm -o $@
test: build/logic build/powered
	python3 check_profile.py
	./build/logic
	./build/powered
	python3 test_helper.py
sanitize: build/logic_san build/powered_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/logic_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/powered_san
