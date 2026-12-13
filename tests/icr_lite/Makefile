CC ?= gcc
COMMON = ../../firmware/common
CORE = $(COMMON)/icr/icr.c $(COMMON)/icr/icr_lite.c $(COMMON)/protocol/protocol.c $(COMMON)/protocol/cobs.c
INC = -I$(COMMON)/icr -I$(COMMON)/input -I$(COMMON)/protocol
FLAGS = -std=c11 -O1 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -DICR_LITE=1
SAN = -fsanitize=address,undefined,float-cast-overflow -fno-omit-frame-pointer -fno-pie -no-pie
.PHONY: test sanitize
build/test: test_lite.c $(CORE) $(COMMON)/icr/icr.h
	mkdir -p build
	$(CC) $(FLAGS) $(INC) test_lite.c $(CORE) -o $@
build/sanitize: test_lite.c $(CORE) $(COMMON)/icr/icr.h
	mkdir -p build
	$(CC) $(FLAGS) $(SAN) $(INC) test_lite.c $(CORE) -o $@
test: build/test
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize

RF = ../../firmware/esp32_components/espnow_link
APP = ../../firmware/esp32_hand
APP_INC = $(INC) -I../icr_bridge/build/stubs -I../icr_hand/build/stubs -I$(RF)/include -I$(APP)/components/hand_control_input/include -I$(APP)/components/hand_gesture/include -I$(APP)/components/hand_policy/include -I$(APP)/components/mpu6050/include -DCONFIG_ICR_ENABLED=1
HAND_SRC = $(CORE) $(APP)/components/hand_gesture/hand_gesture.c $(APP)/components/hand_control_input/hand_control_input.c $(APP)/components/hand_policy/hand_policy.c
../icr_bridge/build/stubs:
	$(MAKE) -j1 -C ../icr_bridge build/stubs
../icr_hand/build/stubs:
	$(MAKE) -j1 -C ../icr_hand build/stubs
build/bridge: test_bridge_app.c $(CORE) ../../firmware/esp32_bridge/main/app_b_lite.c | ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(APP_INC) test_bridge_app.c $(CORE) -o $@
build/bridge_san: test_bridge_app.c $(CORE) ../../firmware/esp32_bridge/main/app_b_lite.c | ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(APP_INC) test_bridge_app.c $(CORE) -o $@
BRIDGE_RECOVERY_CASES = stable unbound suspend_missing suspend_no_session uart_corrupt rf_link uart_event uart_parity uart_break uart_data_break uart_repeated uart_persistent uart_no_neutral uart_stale_status uart_old_beacon uart_delayed_stop event_queue fifo buffer_full unknown_event rx_query rx_read rx_residence tx_short flush_fail flush_fail_late hard_then_line soft_then_hard line_and_fifo first_cause recovery_held recovery_repeated recovery_persistent recovery_silence recovery_stop_lost
.PHONY: bridge_recovery bridge_recovery_sanitize
bridge_recovery: build/bridge
	for c in $(BRIDGE_RECOVERY_CASES); do ./build/bridge $$c || exit 1; done
bridge_recovery_sanitize: build/bridge_san
	for c in $(BRIDGE_RECOVERY_CASES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/bridge_san $$c || exit 1; done
build/hand: test_hand_app.c $(HAND_SRC) $(APP)/main/app_icr.c | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(APP_INC) test_hand_app.c $(HAND_SRC) -lm -o $@
build/hand_san: test_hand_app.c $(HAND_SRC) $(APP)/main/app_icr.c | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(APP_INC) test_hand_app.c $(HAND_SRC) -lm -o $@
.PHONY: apps apps_sanitize
apps: build/bridge build/hand
	for c in stable unbound suspend_missing suspend_no_session uart_corrupt rf_link uart_event; do ./build/bridge $$c || exit 1; done
	for c in unbound fault same_loop; do ./build/hand $$c || exit 1; done
apps_sanitize: build/bridge_san build/hand_san
	for c in stable unbound suspend_missing suspend_no_session uart_corrupt rf_link uart_event; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/bridge_san $$c || exit 1; done
	for c in unbound fault same_loop; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/hand_san $$c || exit 1; done

FW = ../../firmware/stm32_controller
MOTION = $(FW)/ICRMotion/Src/icr_motion.c $(wildcard $(FW)/MotionControl/Src/*.c) $(FW)/EncoderSpeed/Src/encoder_speed.c $(FW)/SpeedControl/Src/pi_speed.c $(FW)/MotionMonitor/Src/motion_monitor.c
M_INC = $(INC) -I$(FW)/ICRMotion/Inc -I$(FW)/ICR/Inc -I$(FW)/MotionControl/Inc -I$(FW)/EncoderSpeed/Inc -I$(FW)/SpeedControl/Inc -I$(FW)/MotionMonitor/Inc -I../icr_motion/shim -I../dual_motor_encoder/fake_hal -I$(FW)/M6DualBench/Inc -I$(FW)/M6EncoderBench/Inc -I$(FW)/M6Bench/Inc
PLATFORM = test_platform.c $(CORE) $(MOTION) $(FW)/ICRMotion/Src/icr_motion_hw.c $(FW)/ICR/Src/icr_stm32.c $(FW)/M6DualBench/Src/dual_hw.c $(FW)/M6EncoderBench/Src/stm32_encoder.c $(FW)/M6EncoderBench/Src/encoder_count.c $(FW)/EncoderSpeed/Src/wheel_speed.c
build/platform_%: $(PLATFORM) ../icr_motion/test_platform.c $(COMMON)/icr/icr.h
	$(CC) $(FLAGS) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(PLATFORM) -lm -o $@
build/platform_san_%: $(PLATFORM) ../icr_motion/test_platform.c $(COMMON)/icr/icr.h
	$(CC) $(FLAGS) $(SAN) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(PLATFORM) -lm -o $@
.PHONY: platform platform_sanitize backend backend_sanitize
platform: build/platform_0 build/platform_1
	for mode in 0 1; do for c in 1 2 3 4 timeout crc overflow uart uart-ok uart-rearm uart-integrity stale-service peer monitor; do ./build/platform_$$mode $$c || exit 1; done; done
platform_sanitize: build/platform_san_0 build/platform_san_1
	for mode in 0 1; do for c in 1 2 3 4 timeout crc overflow uart uart-ok uart-rearm uart-integrity stale-service peer monitor; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/platform_san_$$mode $$c || exit 1; done; done
build/backend: ../icr_motion/test_motion.c $(CORE) $(MOTION)
	$(CC) $(FLAGS) $(M_INC) ../icr_motion/test_motion.c $(CORE) $(MOTION) -lm -o $@
build/backend_san: ../icr_motion/test_motion.c $(CORE) $(MOTION)
	$(CC) $(FLAGS) $(SAN) $(M_INC) ../icr_motion/test_motion.c $(CORE) $(MOTION) -lm -o $@
backend: build/backend
	./build/backend
backend_sanitize: build/backend_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/backend_san
