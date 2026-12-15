CC ?= gcc
INC = -I../../firmware/common/icr -I../../firmware/common/input -I../../firmware/common/protocol
SRC = test_icr.c ../../firmware/common/icr/icr.c ../../firmware/common/protocol/protocol.c ../../firmware/common/protocol/cobs.c
FLAGS = -std=c11 -O1 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
RF_CASES = copy_stop overflow length timeout timely_completion_boundary timely_completion_wrap late_completion_boundary completion_queue_loss duplicate_completion wrong_ticket stable_beacons late_recovery late_recovery_wrap api_failure api_failure_callback mac_failure sustained_mac_loss wrong_owner wrong_peer_callback
.PHONY: test sanitize
build/test: $(SRC) ../../firmware/common/icr/icr.h
	mkdir -p build
	$(CC) $(FLAGS) $(INC) $(SRC) -o $@
build/sanitize: $(SRC) ../../firmware/common/icr/icr.h
	mkdir -p build
	$(CC) $(FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie $(INC) $(SRC) -o $@
ADAPTER_SRC = test_stm32.c ../../firmware/stm32_controller/ICR/Src/icr_stm32.c ../../firmware/common/icr/icr.c ../../firmware/common/protocol/protocol.c ../../firmware/common/protocol/cobs.c
ADAPTER_INC = -Ishim -I../../firmware/stm32_controller/ICR/Inc $(INC)
build/stm32: $(ADAPTER_SRC) shim/main.h ../../firmware/common/icr/icr.h
	mkdir -p build
	$(CC) $(FLAGS) $(ADAPTER_INC) $(ADAPTER_SRC) -o $@
build/stm32_sanitize: $(ADAPTER_SRC) shim/main.h ../../firmware/common/icr/icr.h
	mkdir -p build
	$(CC) $(FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie $(ADAPTER_INC) $(ADAPTER_SRC) -o $@
test: build/test build/stm32 build/rf
	./build/test
	./build/stm32
	for scenario in $(RF_CASES); do ./build/rf $$scenario || exit 1; done
sanitize: build/sanitize build/stm32_sanitize build/rf_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/stm32_sanitize
	for scenario in $(RF_CASES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/rf_sanitize $$scenario || exit 1; done
RF = ../../firmware/esp32_components/espnow_link
RF_INC = $(INC) -I../hand -I../hand/build/sdk_stubs -I../../firmware/esp32_hand/components/hand_policy/include -I$(RF)/include -include ../hand/idf_shim.h -DCONFIG_ICR_ENABLED=1
RF_SRC = test_rf.c $(RF)/espnow_link.c $(RF)/rf_tx.c ../../firmware/esp32_hand/components/hand_policy/hand_policy.c ../../firmware/common/icr/icr.c ../../firmware/common/protocol/protocol.c ../../firmware/common/protocol/cobs.c
../hand/build/sdk_stubs:
	$(MAKE) -C ../hand build/sdk_stubs
build/rf: $(RF_SRC) $(RF)/include/espnow_link.h ../hand/test_idf.c ../hand/idf_shim.h ../hand/build/sdk_stubs
	mkdir -p build
	$(CC) $(FLAGS) $(RF_INC) $(RF_SRC) -o $@
build/rf_sanitize: $(RF_SRC) $(RF)/include/espnow_link.h ../hand/test_idf.c ../hand/idf_shim.h ../hand/build/sdk_stubs
	mkdir -p build
	$(CC) $(FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie $(RF_INC) $(RF_SRC) -o $@

POLICY_SRC = test_comm_policy.c $(filter-out test_icr.c,$(SRC))
build/policy: $(POLICY_SRC) test_icr.c ../../firmware/common/icr/icr.h
	mkdir -p build
	$(CC) $(FLAGS) $(INC) $(POLICY_SRC) -o $@
build/policy_san: $(POLICY_SRC) test_icr.c ../../firmware/common/icr/icr.h
	mkdir -p build
	$(CC) $(FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie $(INC) $(POLICY_SRC) -o $@
.PHONY: policy policy_sanitize
policy: build/policy
	./build/policy
policy_sanitize: build/policy_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/policy_san

# RF4 latest-state transport only; host mocks, no hardware.
build/rf_latest: $(filter-out test_rf.c,$(RF_SRC)) test_rf_latest.c test_rf.c
	$(CC) $(FLAGS) $(RF_INC) test_rf_latest.c $(filter-out test_rf.c,$(RF_SRC)) -o $@
build/rf_latest_san: $(filter-out test_rf.c,$(RF_SRC)) test_rf_latest.c test_rf.c
	$(CC) $(FLAGS) -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie $(RF_INC) test_rf_latest.c $(filter-out test_rf.c,$(RF_SRC)) -o $@
