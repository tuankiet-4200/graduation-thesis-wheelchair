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
build/bridge: test_bridge_app.c $(CORE) ../../firmware/esp32_bridge/main/app_b_lite.c ../../firmware/esp32_bridge/main/bridge_trace.c | ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(APP_INC) test_bridge_app.c $(CORE) ../../firmware/esp32_bridge/main/bridge_trace.c -o $@
build/bridge_san: test_bridge_app.c $(CORE) ../../firmware/esp32_bridge/main/app_b_lite.c ../../firmware/esp32_bridge/main/bridge_trace.c | ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(APP_INC) test_bridge_app.c $(CORE) ../../firmware/esp32_bridge/main/bridge_trace.c -o $@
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

build/startup_assist: test_startup_assist.c ../icr_motion/test_motion.c $(CORE) $(MOTION) $(wildcard $(FW)/ICRMotion/Inc/*.h $(FW)/SpeedControl/Inc/*.h) | build
	$(CC) $(FLAGS) $(M_INC) test_startup_assist.c $(CORE) $(MOTION) -lm -o $@
build/startup_assist_san: test_startup_assist.c ../icr_motion/test_motion.c $(CORE) $(MOTION) $(wildcard $(FW)/ICRMotion/Inc/*.h $(FW)/SpeedControl/Inc/*.h) | build
	$(CC) $(FLAGS) $(SAN) $(M_INC) test_startup_assist.c $(CORE) $(MOTION) -lm -o $@
.PHONY: startup_assist startup_assist_sanitize
startup_assist: build/startup_assist
	./build/startup_assist
startup_assist_sanitize: build/startup_assist_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/startup_assist_san

build/demo_duration: test_demo_duration.c ../icr_motion/test_motion.c $(CORE) $(MOTION) $(wildcard $(FW)/ICRMotion/Inc/*.h $(FW)/MotionControl/Inc/*.h) | build
	$(CC) $(FLAGS) -DB2_HAND_DEMO_MS=30000 $(M_INC) test_demo_duration.c $(CORE) $(MOTION) -lm -o $@
build/demo_duration_san: test_demo_duration.c ../icr_motion/test_motion.c $(CORE) $(MOTION) $(wildcard $(FW)/ICRMotion/Inc/*.h $(FW)/MotionControl/Inc/*.h) | build
	$(CC) $(FLAGS) $(SAN) -DB2_HAND_DEMO_MS=30000 $(M_INC) test_demo_duration.c $(CORE) $(MOTION) -lm -o $@
build/hand_interactive: test_hand_interactive.c test_lite.c $(CORE) | build
	$(CC) $(FLAGS) $(INC) test_hand_interactive.c $(CORE) -o $@
build/hand_interactive_san: test_hand_interactive.c test_lite.c $(CORE) | build
	$(CC) $(FLAGS) $(SAN) $(INC) test_hand_interactive.c $(CORE) -o $@
.PHONY: demo_duration demo_duration_sanitize hand_interactive hand_interactive_sanitize
demo_duration: build/demo_duration
	./build/demo_duration
demo_duration_sanitize: build/demo_duration_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/demo_duration_san
hand_interactive: build/hand_interactive
	./build/hand_interactive
hand_interactive_sanitize: build/hand_interactive_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/hand_interactive_san

V_APP = ../../firmware/esp32_bridge/main
V_JSON = $(HOME)/esp/esp-idf/components/json/cJSON
V_SRC = $(V_APP)/voice_b_lite.c $(V_APP)/voice_udp_protocol.c $(V_JSON)/cJSON.c
V_INC = $(M_INC) -I$(V_APP) -I$(V_JSON)
build/voice: test_voice.c ../icr_motion/test_motion.c $(CORE) $(MOTION) $(V_SRC)
	$(CC) $(FLAGS) $(V_INC) test_voice.c $(CORE) $(MOTION) $(V_SRC) -lm -o $@
build/voice_san: test_voice.c ../icr_motion/test_motion.c $(CORE) $(MOTION) $(V_SRC)
	$(CC) $(FLAGS) $(SAN) $(V_INC) test_voice.c $(CORE) $(MOTION) $(V_SRC) -lm -o $@
voice: session_native
voice_sanitize: session_sanitize
build/voice_host_server: voice_host_server.c ../icr_motion/test_motion.c $(CORE) $(MOTION) $(V_SRC) $(V_APP)/voice_udp_listener.c
	$(CC) $(FLAGS) $(V_INC) voice_host_server.c $(CORE) $(MOTION) $(V_SRC) $(V_APP)/voice_udp_listener.c -lm -o $@
VOICE_PLATFORM = test_voice_platform.c $(filter-out test_platform.c,$(PLATFORM))
build/voice_platform_%: $(VOICE_PLATFORM) ../icr_motion/test_platform.c
	$(CC) $(FLAGS) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(VOICE_PLATFORM) -lm -o $@
build/voice_platform_san_%: $(VOICE_PLATFORM) ../icr_motion/test_platform.c
	$(CC) $(FLAGS) $(SAN) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(VOICE_PLATFORM) -lm -o $@
voice_platform: build/voice_platform_0 build/voice_platform_1
	./build/voice_platform_0
	./build/voice_platform_1
voice_platform_sanitize: build/voice_platform_san_0 build/voice_platform_san_1
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/voice_platform_san_0
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/voice_platform_san_1

STARTUP_PLATFORM = test_startup_platform.c $(filter-out test_platform.c,$(PLATFORM))
DEMO_PLATFORM = test_demo_platform.c $(filter-out test_platform.c,$(PLATFORM))
build/demo_platform_%: $(DEMO_PLATFORM) ../icr_motion/test_platform.c $(wildcard $(FW)/ICRMotion/Inc/*.h $(FW)/MotionControl/Inc/*.h)
	$(CC) $(FLAGS) -DB2_HAND_DEMO_MS=30000 -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(DEMO_PLATFORM) -lm -o $@
build/demo_platform_san_%: $(DEMO_PLATFORM) ../icr_motion/test_platform.c $(wildcard $(FW)/ICRMotion/Inc/*.h $(FW)/MotionControl/Inc/*.h)
	$(CC) $(FLAGS) $(SAN) -DB2_HAND_DEMO_MS=30000 -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(DEMO_PLATFORM) -lm -o $@
.PHONY: demo_platform demo_platform_sanitize
demo_platform: build/demo_platform_0 build/demo_platform_1
	./build/demo_platform_0
	./build/demo_platform_1
demo_platform_sanitize: build/demo_platform_san_0 build/demo_platform_san_1
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/demo_platform_san_0
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/demo_platform_san_1
build/startup_platform_%: $(STARTUP_PLATFORM) ../icr_motion/test_platform.c
	$(CC) $(FLAGS) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(STARTUP_PLATFORM) -lm -o $@
build/startup_platform_san_%: $(STARTUP_PLATFORM) ../icr_motion/test_platform.c
	$(CC) $(FLAGS) $(SAN) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(STARTUP_PLATFORM) -lm -o $@
.PHONY: startup_platform startup_platform_sanitize
startup_platform: build/startup_platform_0 build/startup_platform_1
	./build/startup_platform_0
	./build/startup_platform_1
startup_platform_sanitize: build/startup_platform_san_0 build/startup_platform_san_1
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/startup_platform_san_0
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/startup_platform_san_1

.PHONY: voice voice_sanitize voice_platform voice_platform_sanitize

# Characterize current single-flight proof contract; no target build or hardware.
build/keep_contract: test_keep_contract.c $(CORE) $(V_SRC) $(V_APP)/voice_b_lite.h $(COMMON)/icr/icr.h | build
	$(CC) $(FLAGS) $(V_INC) test_keep_contract.c $(CORE) $(V_SRC) -lm -o $@
build/keep_contract_san: test_keep_contract.c $(CORE) $(V_SRC) $(V_APP)/voice_b_lite.h $(COMMON)/icr/icr.h | build
	$(CC) $(FLAGS) $(SAN) $(V_INC) test_keep_contract.c $(CORE) $(V_SRC) -lm -o $@
build:
	mkdir -p $@
.PHONY: keep_contract keep_contract_sanitize keep_client
keep_contract: build/keep_contract
	./build/keep_contract
keep_contract_sanitize: build/keep_contract_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/keep_contract_san
keep_client:
	python3 -B test_keep_client.py
build/keep_pipeline.so: keep_pipeline_fixture.c $(CORE) $(V_SRC) $(V_APP)/voice_b_lite.h $(COMMON)/icr/icr.h | build
	$(CC) $(FLAGS) -fPIC -shared $(V_INC) keep_pipeline_fixture.c $(CORE) $(V_SRC) -lm -o $@
.PHONY: keep_pipeline
keep_pipeline: build/keep_pipeline.so
	python3 -B test_keep_pipeline.py

# Current Voice-session contract; retained old proof-chain tests are historical.
SESSION_PLATFORM = voice_session_fixture.c $(filter-out test_platform.c,$(PLATFORM)) $(V_SRC)
build/voice_session_%.so: $(SESSION_PLATFORM) ../icr_motion/test_platform.c $(V_APP)/voice_b_lite.h | build
	$(CC) $(FLAGS) -fPIC -shared -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(V_INC) $(SESSION_PLATFORM) -lm -o $@
.PHONY: voice_session
voice_session: build/voice_session_0.so build/voice_session_1.so
	python3 -B test_voice_session.py
SESSION_NATIVE = test_voice_session_native.c $(filter-out voice_session_fixture.c,$(SESSION_PLATFORM))
build/session_native_%: $(SESSION_NATIVE) voice_session_fixture.c ../icr_motion/test_platform.c $(V_APP)/voice_b_lite.h | build
	$(CC) $(FLAGS) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(V_INC) $(SESSION_NATIVE) -lm -o $@
build/session_san_%: $(SESSION_NATIVE) voice_session_fixture.c ../icr_motion/test_platform.c $(V_APP)/voice_b_lite.h | build
	$(CC) $(FLAGS) $(SAN) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(V_INC) $(SESSION_NATIVE) -lm -o $@
.PHONY: session_native session_sanitize
session_native: build/session_native_0 build/session_native_1
	for p in 0 1; do for c in arm run results wrap loss uart replay future; do ./build/session_native_$$p $$c || exit 1; done; done
session_sanitize: build/session_san_0 build/session_san_1
	for p in 0 1; do for c in arm run results wrap loss uart replay future; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/session_san_$$p $$c || exit 1; done; done

# Explicit paired V2 candidate; V1/default regression remains independently selectable.
HAND_V2_FLAGS = -DICR_HAND_INTERACTIVE_V2=1 -DB2_HAND_DEMO_MS=30000
HAND_V2_PLATFORM = test_hand_v2_platform.c $(filter-out test_platform.c,$(PLATFORM))
HAND_V2_CASES = natural waiting_neutral waiting_release waiting_change waiting_loss ambiguous direct loss mode stop reset expiry expiry_neutral turn monitor encoder settle waiting_fault service_gap
build/hand_v2: test_hand_v2.c test_lite.c $(CORE) $(COMMON)/icr/icr.h | build
	$(CC) $(FLAGS) $(HAND_V2_FLAGS) $(INC) test_hand_v2.c $(CORE) -o $@
build/hand_v2_san: test_hand_v2.c test_lite.c $(CORE) $(COMMON)/icr/icr.h | build
	$(CC) $(FLAGS) $(SAN) $(HAND_V2_FLAGS) $(INC) test_hand_v2.c $(CORE) -o $@
build/hand_v2_platform_%: $(HAND_V2_PLATFORM) ../icr_motion/test_platform.c $(COMMON)/icr/icr.h
	$(CC) $(FLAGS) $(HAND_V2_FLAGS) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(HAND_V2_PLATFORM) -lm -o $@
build/hand_v2_platform_san_%: $(HAND_V2_PLATFORM) ../icr_motion/test_platform.c $(COMMON)/icr/icr.h
	$(CC) $(FLAGS) $(SAN) $(HAND_V2_FLAGS) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(M_INC) $(HAND_V2_PLATFORM) -lm -o $@
.PHONY: hand_v2 hand_v2_sanitize hand_v2_platform hand_v2_platform_sanitize
hand_v2: build/hand_v2
	./build/hand_v2
hand_v2_sanitize: build/hand_v2_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/hand_v2_san
hand_v2_platform: build/hand_v2_platform_0 build/hand_v2_platform_1
	for p in 0 1; do for c in $(HAND_V2_CASES); do ./build/hand_v2_platform_$$p $$c || exit 1; done; done
hand_v2_platform_sanitize: build/hand_v2_platform_san_0 build/hand_v2_platform_san_1
	for p in 0 1; do for c in $(HAND_V2_CASES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/hand_v2_platform_san_$$p $$c || exit 1; done; done

build/hand_v2_gesture: test_hand_v2_gesture.c test_lite.c $(HAND_SRC) $(COMMON)/icr/icr.h | build ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(HAND_V2_FLAGS) $(APP_INC) test_hand_v2_gesture.c $(HAND_SRC) -lm -o $@
build/hand_v2_gesture_san: test_hand_v2_gesture.c test_lite.c $(HAND_SRC) $(COMMON)/icr/icr.h | build ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(HAND_V2_FLAGS) $(APP_INC) test_hand_v2_gesture.c $(HAND_SRC) -lm -o $@
.PHONY: hand_v2_gesture hand_v2_gesture_sanitize
hand_v2_gesture: build/hand_v2_gesture
	./build/hand_v2_gesture
hand_v2_gesture_sanitize: build/hand_v2_gesture_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/hand_v2_gesture_san

build/hand_v2_faults: test_hand_v2_faults.c ../icr_motion/test_motion.c $(CORE) $(MOTION) $(COMMON)/icr/icr.h | build
	$(CC) $(FLAGS) $(HAND_V2_FLAGS) $(M_INC) test_hand_v2_faults.c $(CORE) $(MOTION) -lm -o $@
build/hand_v2_faults_san: test_hand_v2_faults.c ../icr_motion/test_motion.c $(CORE) $(MOTION) $(COMMON)/icr/icr.h | build
	$(CC) $(FLAGS) $(SAN) $(HAND_V2_FLAGS) $(M_INC) test_hand_v2_faults.c $(CORE) $(MOTION) -lm -o $@
.PHONY: hand_v2_faults hand_v2_faults_sanitize
hand_v2_faults: build/hand_v2_faults
	./build/hand_v2_faults
hand_v2_faults_sanitize: build/hand_v2_faults_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/hand_v2_faults_san

build/hand_responsive: test_hand_responsiveness.c test_lite.c $(HAND_SRC) $(COMMON)/icr/icr.h | build ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(HAND_V2_FLAGS) $(APP_INC) test_hand_responsiveness.c $(HAND_SRC) -lm -o $@
build/hand_responsive_san: test_hand_responsiveness.c test_lite.c $(HAND_SRC) $(COMMON)/icr/icr.h | build ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(HAND_V2_FLAGS) $(APP_INC) test_hand_responsiveness.c $(HAND_SRC) -lm -o $@
.PHONY: hand_responsive hand_responsive_sanitize
hand_responsive: build/hand_responsive
	./build/hand_responsive
hand_responsive_sanitize: build/hand_responsive_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/hand_responsive_san

M11_CONTROL = test_m11_control.c $(filter-out voice_session_fixture.c,$(SESSION_PLATFORM))
build/m11_control_%: $(M11_CONTROL) voice_session_fixture.c test_voice_session_native.c
	$(CC) $(FLAGS) -DHAND_MODE_TRIPLE_CLICK=1 -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(V_INC) $(M11_CONTROL) -lm -o $@
build/m11_control_san_%: $(M11_CONTROL) voice_session_fixture.c test_voice_session_native.c
	$(CC) $(FLAGS) $(SAN) -DHAND_MODE_TRIPLE_CLICK=1 -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=$* $(V_INC) $(M11_CONTROL) -lm -o $@
m11_control: build/m11_control_0 build/m11_control_1 build/m11_control_san_0 build/m11_control_san_1
	for exe in build/m11_control_0 build/m11_control_1 build/m11_control_san_0 build/m11_control_san_1; do for c in read mode busy active timeout preempt schema; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 $$exe $$c || exit 1; done; done

# Explicit reviewed PI ceilings; retained bench default stays200.
PWM_PLATFORM = test_pwm_candidate.c $(filter-out test_platform.c $(FW)/ICRMotion/Src/icr_motion_hw.c,$(PLATFORM))
build/pwm_%: $(PWM_PLATFORM) ../icr_motion/test_platform.c $(FW)/SpeedControl/Inc/pi_speed.h
	$(CC) $(FLAGS) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=1 -DB2_PWM_CAP_PERMILLE=$* $(V_INC) $(PWM_PLATFORM) -lm -o $@
build/pwm_san_%: $(PWM_PLATFORM) ../icr_motion/test_platform.c $(FW)/SpeedControl/Inc/pi_speed.h
	$(CC) $(FLAGS) $(SAN) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DB2_ALLOW_VM=1 -DB2_PWM_CAP_PERMILLE=$* $(V_INC) $(PWM_PLATFORM) -lm -o $@
pwm_candidates: build/pwm_200 build/pwm_300 build/pwm_400 build/pwm_500 build/pwm_san_500
	for exe in build/pwm_200 build/pwm_300 build/pwm_400 build/pwm_500 build/pwm_san_500; do for c in positive negative overcap assist; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 $$exe $$c || exit 1; done; done
