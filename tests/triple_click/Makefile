# Native host only. O must be a fresh evidence output directory.
include ../icr_lite/Makefile
O ?= build
TRIPLE = -DHAND_MODE_TRIPLE_CLICK=1 -DHAND_RF_TWO_STAGE=1 $(HAND_V2_FLAGS)
HM = $(COMMON)/icr/hand_mode.c $(COMMON)/icr/hand_rf.c $(COMMON)/input/triple_click.c
T=../../firmware/esp32_bridge/main/bridge_trace.c
HMB = $(V_APP)/hand_mode_bridge.c
SRC = test_mode.c $(CORE) $(HM) $(HMB) $(V_SRC)
$(O)/mode: $(SRC)
	mkdir -p $(O)
	$(CC) $(FLAGS) $(TRIPLE) $(V_INC) $(SRC) -o $@
$(O)/mode_san: $(SRC)
	mkdir -p $(O)
	$(CC) $(FLAGS) $(SAN) $(TRIPLE) $(V_INC) $(SRC) -o $@
$(O)/hand: test_hand_ordinary.c $(HM) $(CORE) | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(TRIPLE) $(APP_INC) $^ -o $@
$(O)/hand_san: test_hand_ordinary.c $(HM) $(CORE) | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(TRIPLE) $(APP_INC) $^ -o $@
$(O)/bridge: test_bridge_ordinary.c $(HM) $(HMB) $(CORE) $(T) $(V_SRC) | ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(TRIPLE) -DCONFIG_B_LITE_VOICE=1 $(APP_INC) -I$(V_JSON) $^ -Wl,--wrap=read -Wl,--wrap=fcntl -o $@
$(O)/bridge_san: test_bridge_ordinary.c $(HM) $(HMB) $(CORE) $(T) $(V_SRC) | ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(TRIPLE) -DCONFIG_B_LITE_VOICE=1 $(APP_INC) -I$(V_JSON) $^ -Wl,--wrap=read -Wl,--wrap=fcntl -o $@
$(O)/hand_gesture: test_hand_gesture_loop.c $(HM) $(HMB) $(CORE) $(V_SRC) | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(TRIPLE) $(APP_INC) -I$(V_APP) -I$(V_JSON) $^ -o $@
$(O)/hand_gesture_san: test_hand_gesture_loop.c $(HM) $(HMB) $(CORE) $(V_SRC) | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(TRIPLE) $(APP_INC) -I$(V_APP) -I$(V_JSON) $^ -o $@
$(O)/bridge_gesture: test_bridge_gesture_loop.c $(HM) $(HMB) $(CORE) $(T) $(V_SRC) | ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(TRIPLE) -DCONFIG_B_LITE_VOICE=1 $(APP_INC) -I$(V_JSON) $^ -Wl,--wrap=read -Wl,--wrap=fcntl -o $@
$(O)/bridge_gesture_san: test_bridge_gesture_loop.c $(HM) $(HMB) $(CORE) $(T) $(V_SRC) | ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(TRIPLE) -DCONFIG_B_LITE_VOICE=1 $(APP_INC) -I$(V_JSON) $^ -Wl,--wrap=read -Wl,--wrap=fcntl -o $@
SESSION_NATIVE := $(addprefix ../icr_lite/,$(filter-out ../../% /%,$(SESSION_NATIVE))) $(filter ../../% /%,$(SESSION_NATIVE))
$(O)/session_%: $(SESSION_NATIVE) ../icr_lite/voice_session_fixture.c
	$(CC) $(FLAGS) $(TRIPLE) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DSTM32_OBSTACLE=0 -DB2_ALLOW_VM=$* $(V_INC) $(SESSION_NATIVE) -lm -o $@
$(O)/session_san_%: $(SESSION_NATIVE) ../icr_lite/voice_session_fixture.c
	$(CC) $(FLAGS) $(SAN) $(TRIPLE) -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DSTM32_OBSTACLE=0 -DB2_ALLOW_VM=$* $(V_INC) $(SESSION_NATIVE) -lm -o $@

# Current Hand manual-calibration build, with released-only mode admission.
$(O)/mode_hand: test_hand_gesture_loop.c $(HM) $(HMB) $(CORE) $(V_SRC) | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(TRIPLE) -DCONFIG_HAND_MANUAL_CALIBRATION=1 $(APP_INC) -I$(V_APP) -I$(V_JSON) $^ -o $@
$(O)/mode_hand_san: test_hand_gesture_loop.c $(HM) $(HMB) $(CORE) $(V_SRC) | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(TRIPLE) -DCONFIG_HAND_MANUAL_CALIBRATION=1 $(APP_INC) -I$(V_APP) -I$(V_JSON) $^ -o $@
$(O)/mode_release: ../m11/test_mode_release.c $(CORE) $(HM)
	mkdir -p $(O)
	$(CC) $(FLAGS) $(TRIPLE) $(INC) $^ -o $@
$(O)/mode_release_san: ../m11/test_mode_release.c $(CORE) $(HM)
	$(CC) $(FLAGS) $(SAN) $(TRIPLE) $(INC) $^ -o $@
$(O)/hand_final: test_hand_ordinary.c $(HM) $(CORE) | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(TRIPLE) -DCONFIG_HAND_MANUAL_CALIBRATION=1 $(APP_INC) $^ -o $@
$(O)/hand_final_san: test_hand_ordinary.c $(HM) $(CORE) | ../icr_hand/build/stubs ../icr_bridge/build/stubs
	$(CC) $(FLAGS) $(SAN) $(TRIPLE) -DCONFIG_HAND_MANUAL_CALIBRATION=1 $(APP_INC) $^ -o $@
