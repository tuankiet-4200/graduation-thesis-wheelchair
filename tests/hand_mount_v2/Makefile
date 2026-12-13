CC ?= gcc
HAND = ../../firmware/esp32_hand/components
COMMON = ../../firmware/common
FIXTURE = ../../docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01
INC = -I$(HAND)/hand_gesture/include -I$(HAND)/hand_control_input/include -I$(HAND)/hand_policy/include -I$(HAND)/mpu6050/include -I$(COMMON)/icr -I$(COMMON)/input -I$(COMMON)/protocol -I$(FIXTURE)
SRC = test_mount.c $(HAND)/hand_gesture/hand_gesture.c $(HAND)/hand_control_input/hand_control_input.c $(HAND)/hand_policy/hand_policy.c $(HAND)/mpu6050/mpu6050.c $(COMMON)/icr/icr.c $(COMMON)/icr/icr_lite.c $(COMMON)/protocol/protocol.c $(COMMON)/protocol/cobs.c
FLAGS = -std=c11 -O1 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -DICR_LITE=1
SAN = -fsanitize=address,undefined,float-cast-overflow -fno-sanitize-recover=all -fno-omit-frame-pointer -fno-pie -no-pie
.PHONY: test sanitize
build/test: $(SRC) $(HAND)/hand_gesture/include/hand_mounting.h $(FIXTURE)/measured_poses.h
	mkdir -p build
	$(CC) $(FLAGS) $(INC) $(SRC) -lm -o $@
build/sanitize: $(SRC) $(HAND)/hand_gesture/include/hand_mounting.h $(FIXTURE)/measured_poses.h
	mkdir -p build
	$(CC) $(FLAGS) $(SAN) $(INC) $(SRC) -lm -o $@
test: build/test
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
