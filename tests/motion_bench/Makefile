CC = gcc
FW = ../../firmware/stm32_controller
CPPFLAGS = -I$(FW)/M73MotionBench/Inc -I$(FW)/MotionControl/Inc -I$(FW)/SpeedControl/Inc -I$(FW)/EncoderSpeed/Inc -I$(FW)/M6DualBench/Inc -I$(FW)/M6EncoderBench/Inc -I$(FW)/M6Bench/Inc -I../dual_motor_encoder/fake_hal -DM73_HOST_TEST=1
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all
CORE = $(wildcard $(FW)/MotionControl/Src/*.c) $(FW)/SpeedControl/Src/pi_speed.c $(FW)/EncoderSpeed/Src/encoder_speed.c $(FW)/EncoderSpeed/Src/wheel_speed.c $(FW)/M6DualBench/Src/dual_hw.c $(FW)/M6EncoderBench/Src/stm32_encoder.c $(FW)/M6EncoderBench/Src/encoder_count.c
SOURCES = test_bench.c $(FW)/M73MotionBench/Src/motion_bench.c $(FW)/M73MotionBench/Src/motion_output.c $(CORE)
HEADERS = $(wildcard $(FW)/M73MotionBench/Inc/*.h $(FW)/MotionControl/Inc/*.h $(FW)/SpeedControl/Inc/*.h $(FW)/EncoderSpeed/Inc/*.h $(FW)/M6DualBench/Inc/*.h $(FW)/M6EncoderBench/Inc/*.h $(FW)/M6Bench/Inc/*.h) ../dual_motor_encoder/fake_hal/stm32f4xx_hal.h
POWERED = -DM73_ALLOW_VM=1 -DM73_PROFILE=2
FIXTURE = $(POWERED) -DM73_GEOMETRY_KIND=2 -DM73_TRACK_M=0.172 -DM73_GEOMETRY_CONFIRMED=1 -DM73_MEASURED_MASK=1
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
$(eval $(call variant,powered_fixture,$(FIXTURE)))
$(eval $(call variant,powered_physical,$(POWERED) -DM73_TEST_PHYSICAL=1))
$(eval $(call variant,powered_missing,$(POWERED) -DM73_GEOMETRY_KIND=0 -DM73_TRACK_M=0.0 -DM73_GEOMETRY_CONFIRMED=0 -DM73_MEASURED_MASK=0))
$(eval $(call variant,powered_synthetic,$(POWERED) -DM73_GEOMETRY_KIND=1 -DM73_TRACK_M=0.172 -DM73_GEOMETRY_CONFIRMED=1 -DM73_MEASURED_MASK=1))
$(eval $(call variant,powered_unconfirmed,$(FIXTURE) -UM73_GEOMETRY_CONFIRMED -DM73_GEOMETRY_CONFIRMED=0))
$(eval $(call variant,powered_invalid,$(FIXTURE) -UM73_TRACK_M -DM73_TRACK_M=-0.2))
VARIANTS = logic powered_fixture powered_physical powered_missing powered_synthetic powered_unconfirmed powered_invalid
test: $(addprefix build/,$(VARIANTS))
	python3 check_profile.py
	$(foreach v,$(VARIANTS),./build/$(v) && ) true
	python3 test_helper.py
sanitize: $(addsuffix _san,$(addprefix build/,$(VARIANTS)))
	$(foreach v,$(VARIANTS),ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/$(v)_san && ) true

	python3 test_helper.py
