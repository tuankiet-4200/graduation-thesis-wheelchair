CC = gcc
ME = ../../firmware/stm32_controller/M6MotorEncoderBench
ENC = ../../firmware/stm32_controller/M6EncoderBench
MOTOR = ../../firmware/stm32_controller/M6Bench
CPPFLAGS = -I$(ME)/Inc -I$(ENC)/Inc -I$(MOTOR)/Inc -I../encoder_count/fake_hal
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SOURCES = test_integration.c $(ME)/Src/motor_encoder_bench.c $(ENC)/Src/encoder_count.c $(ENC)/Src/stm32_encoder.c $(MOTOR)/Src/m6_bench.c $(MOTOR)/Src/tb6612_motor.c
HEADERS = $(wildcard $(ME)/Inc/*.h $(ENC)/Inc/*.h $(MOTOR)/Inc/*.h) ../encoder_count/fake_hal/stm32f4xx_hal.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_default: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
# VM=1 is compiled ONLY against fake registers to test the existing drive path.
# No firmware profile or real board is authorized by this host executable.
build/test_mock_powered: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -DM6_BENCH_ALLOW_VM=1 $(SOURCES) -o $@
build/test_default_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
build/test_mock_powered_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) -DM6_BENCH_ALLOW_VM=1 $(SOURCES) -o $@
test: build/test_default build/test_mock_powered
	python3 check_profile.py
	python3 test_vmoff_tool.py
	python3 test_powered_tool.py
	./build/test_default
	./build/test_mock_powered
sanitize: build/test_default_sanitize build/test_mock_powered_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_default_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_mock_powered_sanitize
