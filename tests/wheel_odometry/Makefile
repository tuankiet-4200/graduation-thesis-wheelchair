CC = gcc
FW = ../../firmware/stm32_controller
CPPFLAGS = -I$(FW)/MotionControl/Inc -I$(FW)/EncoderSpeed/Inc -I$(FW)/M6EncoderBench/Inc -I$(FW)/SpeedControl/Inc
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all
SOURCES = test_odometry.c $(FW)/MotionControl/Src/wheel_feedback.c $(FW)/MotionControl/Src/differential_drive.c $(FW)/MotionControl/Src/wheel_odometry.c $(FW)/M6EncoderBench/Src/encoder_count.c
HEADERS = $(wildcard $(FW)/MotionControl/Inc/*.h $(FW)/EncoderSpeed/Inc/*.h $(FW)/SpeedControl/Inc/*.h $(FW)/M6EncoderBench/Inc/encoder_count.h) ../m73_test_support.h
.PHONY: test sanitize
build:
	mkdir -p $@
build/test: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -lm -o $@
build/sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -lm -o $@
test: build/test
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
