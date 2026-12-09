CC = gcc
FW = ../../firmware/stm32_controller
CPPFLAGS = -I$(FW)/MotionMonitor/Inc
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all -fno-pie -no-pie
CORE = $(FW)/MotionMonitor/Src/motion_monitor.c
HEADERS = $(FW)/MotionMonitor/Inc/motion_monitor.h
.PHONY: test sanitize replay replay-sanitize
build:
	mkdir -p $@
build/test: test_motion_monitor.c $(CORE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) test_motion_monitor.c $(CORE) -lm -o $@
build/sanitize: test_motion_monitor.c $(CORE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) test_motion_monitor.c $(CORE) -lm -o $@
build/replay: replay_harness.c $(CORE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) replay_harness.c $(CORE) -lm -o $@
build/replay-sanitize: replay_harness.c $(CORE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) replay_harness.c $(CORE) -lm -o $@
test: build/test
	python3 check_isolation.py
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
replay: build/replay
	python3 replay.py --harness build/replay
replay-sanitize: build/replay-sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 python3 replay.py --harness build/replay-sanitize
