CC ?= gcc
FW = ../../firmware/stm32_controller
INC = -I$(FW)/ICRMotion/Inc -I$(FW)/MotionControl/Inc -I$(FW)/EncoderSpeed/Inc -I$(FW)/SpeedControl/Inc -I$(FW)/MotionMonitor/Inc -I../../firmware/common/icr -I../../firmware/common/input -I../../firmware/common/protocol
FLAGS = -std=c11 -O1 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SRC = test_motion.c $(FW)/ICRMotion/Src/icr_motion.c $(wildcard $(FW)/MotionControl/Src/*.c) $(FW)/EncoderSpeed/Src/encoder_speed.c $(FW)/SpeedControl/Src/pi_speed.c $(FW)/MotionMonitor/Src/motion_monitor.c ../../firmware/common/icr/icr.c ../../firmware/common/protocol/protocol.c ../../firmware/common/protocol/cobs.c
HEADERS = $(wildcard $(FW)/ICRMotion/Inc/*.h $(FW)/MotionControl/Inc/*.h $(FW)/EncoderSpeed/Inc/*.h $(FW)/SpeedControl/Inc/*.h $(FW)/MotionMonitor/Inc/*.h) ../../firmware/common/icr/icr.h
.PHONY: test sanitize
build/test: $(SRC) $(HEADERS)
	mkdir -p build
	$(CC) $(FLAGS) $(INC) $(SRC) -lm -o $@
build/sanitize: $(SRC) $(HEADERS)
	mkdir -p build
	$(CC) $(FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie $(INC) $(SRC) -lm -o $@
test: build/test
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
PLATFORM_INC = $(INC) -Ishim -I../dual_motor_encoder/fake_hal -I$(FW)/ICR/Inc -I$(FW)/M6DualBench/Inc -I$(FW)/M6EncoderBench/Inc -I$(FW)/M6Bench/Inc
PLATFORM_SRC = test_platform.c $(filter-out test_motion.c,$(SRC)) $(FW)/ICRMotion/Src/icr_motion_hw.c $(FW)/ICR/Src/icr_stm32.c $(FW)/M6DualBench/Src/dual_hw.c $(FW)/M6EncoderBench/Src/stm32_encoder.c $(FW)/M6EncoderBench/Src/encoder_count.c $(FW)/EncoderSpeed/Src/wheel_speed.c
PLATFORM_FLAGS = -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1
build/platform_%: $(PLATFORM_SRC) $(HEADERS) shim/main.h
	mkdir -p build
	$(CC) $(FLAGS) $(PLATFORM_FLAGS) -DB2_ALLOW_VM=$* $(PLATFORM_INC) $(PLATFORM_SRC) -lm -o $@
build/platform_san_%: $(PLATFORM_SRC) $(HEADERS) shim/main.h
	mkdir -p build
	$(CC) $(FLAGS) $(PLATFORM_FLAGS) -DB2_ALLOW_VM=$* -fsanitize=address,undefined,float-cast-overflow -fno-omit-frame-pointer -fno-pie -no-pie $(PLATFORM_INC) $(PLATFORM_SRC) -lm -o $@
.PHONY: platform platform_sanitize
platform: build/platform_0 build/platform_1
	./build/platform_0
	./build/platform_1
platform_sanitize: build/platform_san_0 build/platform_san_1
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/platform_san_0
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/platform_san_1

FAULT_SRC = test_fault.c $(filter-out test_motion.c,$(SRC))
build/fault: $(FAULT_SRC) test_motion.c $(HEADERS)
	mkdir -p build
	$(CC) $(FLAGS) $(INC) $(FAULT_SRC) -lm -o $@
build/fault_san: $(FAULT_SRC) test_motion.c $(HEADERS)
	mkdir -p build
	$(CC) $(FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie $(INC) $(FAULT_SRC) -lm -o $@
.PHONY: fault fault_sanitize
fault: build/fault
	./build/fault
fault_sanitize: build/fault_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/fault_san
.PHONY: clock_sweep clock_sweep_sanitize
clock_sweep: build/platform_0 build/platform_1
	python3 test_clock_sweep.py
clock_sweep_sanitize: build/platform_san_0 build/platform_san_1
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 python3 test_clock_sweep.py sanitize

COMM_SRC = test_comm_platform.c $(filter-out test_platform.c,$(PLATFORM_SRC))
COMM_CASES = idle crc stop_crc cobs length partial repeat deadline stop_batch capacity schema uart queue first_recovery
build/comm_%: $(COMM_SRC) test_platform.c $(HEADERS) shim/main.h
	mkdir -p build
	$(CC) $(FLAGS) $(PLATFORM_FLAGS) -DB2_ALLOW_VM=$* $(PLATFORM_INC) $(COMM_SRC) -lm -o $@
build/comm_san_%: $(COMM_SRC) test_platform.c $(HEADERS) shim/main.h
	mkdir -p build
	$(CC) $(FLAGS) $(PLATFORM_FLAGS) -DB2_ALLOW_VM=$* -fsanitize=address,undefined,float-cast-overflow -fno-omit-frame-pointer -fno-pie -no-pie $(PLATFORM_INC) $(COMM_SRC) -lm -o $@
.PHONY: comm comm_sanitize
comm: build/comm_0 build/comm_1
	for mode in 0 1; do for c in $(COMM_CASES); do ./build/comm_$$mode $$c || exit 1; done; done
comm_sanitize: build/comm_san_0 build/comm_san_1
	for mode in 0 1; do for c in $(COMM_CASES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/comm_san_$$mode $$c || exit 1; done; done

UART_SRC = test_uart_platform.c $(filter-out test_platform.c,$(PLATFORM_SRC))
build/uart_%: $(UART_SRC) test_platform.c $(HEADERS) shim/main.h
	mkdir -p build
	$(CC) $(FLAGS) $(PLATFORM_FLAGS) -DB2_ALLOW_VM=$* $(PLATFORM_INC) $(UART_SRC) -lm -o $@
build/uart_san_%: $(UART_SRC) test_platform.c $(HEADERS) shim/main.h
	mkdir -p build
	$(CC) $(FLAGS) $(PLATFORM_FLAGS) -DB2_ALLOW_VM=$* -fsanitize=address,undefined,float-cast-overflow -fno-omit-frame-pointer -fno-pie -no-pie $(PLATFORM_INC) $(UART_SRC) -lm -o $@
.PHONY: uart uart_sanitize
uart: build/uart_0 build/uart_1
	for mode in 0 1; do for c in recover abort_fail rearm_fail recurring; do ./build/uart_$$mode $$c || exit 1; done; done
uart_sanitize: build/uart_san_0 build/uart_san_1
	for mode in 0 1; do for c in recover abort_fail rearm_fail recurring; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/uart_san_$$mode $$c || exit 1; done; done
