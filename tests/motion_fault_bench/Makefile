CC = gcc
FW = ../../firmware/stm32_controller
CPPFLAGS = -I$(FW)/M74MotionBench/Inc -I$(FW)/MotionMonitor/Inc -I$(FW)/MotionControl/Inc -I$(FW)/SpeedControl/Inc -I$(FW)/EncoderSpeed/Inc -I$(FW)/M6DualBench/Inc -I$(FW)/M6EncoderBench/Inc -I$(FW)/M6Bench/Inc -I../dual_motor_encoder/fake_hal -DM74_HOST_TEST=1
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all -fno-pie -no-pie
CORE = $(wildcard $(FW)/MotionControl/Src/*.c) $(FW)/MotionMonitor/Src/motion_monitor.c $(FW)/SpeedControl/Src/pi_speed.c $(FW)/EncoderSpeed/Src/encoder_speed.c $(FW)/EncoderSpeed/Src/wheel_speed.c $(FW)/M6DualBench/Src/dual_hw.c $(FW)/M6EncoderBench/Src/stm32_encoder.c $(FW)/M6EncoderBench/Src/encoder_count.c
SOURCES = test_bench.c $(FW)/M74MotionBench/Src/motion_bench.c $(FW)/M74MotionBench/Src/motion_output.c $(CORE)
HEADERS = $(wildcard $(FW)/M74MotionBench/Inc/*.h $(FW)/MotionControl/Inc/*.h $(FW)/SpeedControl/Inc/*.h $(FW)/EncoderSpeed/Inc/*.h $(FW)/M6DualBench/Inc/*.h $(FW)/M6EncoderBench/Inc/*.h $(FW)/M6Bench/Inc/*.h) ../dual_motor_encoder/fake_hal/stm32f4xx_hal.h
POWERED = -DM74_ALLOW_VM=1 -DM74_PROFILE=2
FIXTURE = $(POWERED) -DM74_GEOMETRY_KIND=2 -DM74_TRACK_M=0.172 -DM74_GEOMETRY_CONFIRMED=1 -DM74_MEASURED_MASK=1
.PHONY: test sanitize
build:
	mkdir -p $@
define variant
build/$(1): $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(2) $(SOURCES) -lm -o $$@
build/$(1)_san: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(2) $(SOURCES) -lm -o $$@
endef
$(eval $(call variant,logic,))
$(eval $(call variant,powered,$(POWERED)))
VARIANTS = logic powered
test: $(addprefix build/,$(VARIANTS))
	python3 check_isolation.py
	./build/logic
	./build/powered
	python3 test_helper.py
sanitize: $(addsuffix _san,$(addprefix build/,$(VARIANTS)))
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/logic_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/powered_san
