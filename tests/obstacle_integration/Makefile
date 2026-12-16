CC = gcc
FW = ../../firmware/stm32_controller
COMMON = ../../firmware/common
INC = $(foreach m,ObstacleAcquisition ObstacleIntegration ObstacleMonitor SensorMeasurement ICRMotion MotionControl EncoderSpeed SpeedControl MotionMonitor,-I$(FW)/$(m)/Inc) -I$(COMMON)/icr -I$(COMMON)/protocol -I$(COMMON)/input
FLAGS = -std=c11 -O1 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -DICR_LITE=1 -DICR_HAND_INTERACTIVE_V2=1 -DB2_HAND_DEMO_MS=30000
SAN = -fsanitize=address,undefined,float-cast-overflow -fno-omit-frame-pointer -fno-pie -no-pie
CORE = $(FW)/ObstacleMonitor/Src/obstacle_monitor.c $(FW)/SensorMeasurement/Src/sensor_measurement.c
MOTION = $(FW)/ICRMotion/Src/icr_motion.c $(wildcard $(FW)/MotionControl/Src/*.c) $(FW)/EncoderSpeed/Src/encoder_speed.c $(FW)/SpeedControl/Src/pi_speed.c $(FW)/MotionMonitor/Src/motion_monitor.c
ICR = $(COMMON)/icr/icr.c $(COMMON)/icr/icr_lite.c $(COMMON)/protocol/protocol.c $(COMMON)/protocol/cobs.c
HEADERS = $(wildcard $(FW)/Obstacle*/Inc/*.h) $(FW)/ObstacleAcquisition/Src/vl53_tuning.inc
build/acquisition: test_acquisition.c $(FW)/ObstacleAcquisition/Src/obstacle_acquisition.c $(HEADERS)
	mkdir -p build
	$(CC) $(FLAGS) $(INC) $< $(FW)/ObstacleAcquisition/Src/obstacle_acquisition.c -o $@
build/acquisition_san: test_acquisition.c $(FW)/ObstacleAcquisition/Src/obstacle_acquisition.c $(HEADERS)
	mkdir -p build
	$(CC) $(FLAGS) $(SAN) $(INC) $< $(FW)/ObstacleAcquisition/Src/obstacle_acquisition.c -o $@
build/owner: test_owner.c $(CORE) $(MOTION) $(ICR) $(FW)/ObstacleIntegration/Src/obstacle_owner.c $(HEADERS)
	mkdir -p build
	$(CC) $(FLAGS) $(INC) $< $(CORE) $(MOTION) $(ICR) $(FW)/ObstacleIntegration/Src/obstacle_owner.c -lm -o $@
build/owner_san: test_owner.c $(CORE) $(MOTION) $(ICR) $(FW)/ObstacleIntegration/Src/obstacle_owner.c $(HEADERS)
	mkdir -p build
	$(CC) $(FLAGS) $(SAN) $(INC) $< $(CORE) $(MOTION) $(ICR) $(FW)/ObstacleIntegration/Src/obstacle_owner.c -lm -o $@
.PHONY: test sanitize
test: build/acquisition build/owner
	./build/acquisition
	./build/owner
sanitize: build/acquisition_san build/owner_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/acquisition_san
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/owner_san

PLATFORM_INC = -Ishim $(INC) -I../dual_motor_encoder/fake_hal -I$(FW)/ICR/Inc -I$(FW)/M6DualBench/Inc -I$(FW)/M6EncoderBench/Inc -I$(FW)/M6Bench/Inc
PLATFORM_SRC = test_platform.c $(CORE) $(MOTION) $(ICR) $(FW)/ObstacleIntegration/Src/obstacle_owner.c $(FW)/ObstacleIntegration/Src/obstacle_hw.c $(FW)/ObstacleAcquisition/Src/obstacle_acquisition.c $(FW)/ICR/Src/icr_stm32.c $(FW)/ICRMotion/Src/icr_motion_hw.c $(FW)/M6DualBench/Src/dual_hw.c $(FW)/M6EncoderBench/Src/stm32_encoder.c $(FW)/M6EncoderBench/Src/encoder_count.c $(FW)/EncoderSpeed/Src/wheel_speed.c
PLATFORM_FLAGS = -DSTM32_OBSTACLE=1 -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1 -DOBSTACLE_POLICY=1 -DOBSTACLE_FRONT_BLOCK_MM=100 -DOBSTACLE_REAR_BLOCK_MM=100 -DOBSTACLE_CLEAR_MARGIN_MM=50 -DOBSTACLE_STALE_MS=500 -DOBSTACLE_IO_2V8=1
build/platform_%: $(PLATFORM_SRC) $(HEADERS) shim/main.h
	mkdir -p build
	$(CC) $(FLAGS) $(PLATFORM_FLAGS) -DB2_ALLOW_VM=$* $(PLATFORM_INC) $(PLATFORM_SRC) -lm -o $@
build/platform_san_%: $(PLATFORM_SRC) $(HEADERS) shim/main.h
	mkdir -p build
	$(CC) $(FLAGS) $(SAN) $(PLATFORM_FLAGS) -DB2_ALLOW_VM=$* $(PLATFORM_INC) $(PLATFORM_SRC) -lm -o $@
.PHONY: platform platform_sanitize
platform: build/platform_0 build/platform_1
	for mode in 0 1; do for side in front rear; do ./build/platform_$$mode $$side || exit 1; done; done
platform_sanitize: build/platform_san_0 build/platform_san_1
	for mode in 0 1; do for side in front rear; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/platform_san_$$mode $$side || exit 1; done; done
