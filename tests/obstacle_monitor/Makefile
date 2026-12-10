CC = gcc
FW = ../../firmware/stm32_controller
CPPFLAGS = -I$(FW)/ObstacleMonitor/Inc -I$(FW)/SensorMeasurement/Inc -I$(FW)/MotionControl/Inc
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all -fno-pie -no-pie
SOURCES = test_obstacle_monitor.c mock_provider.c $(FW)/ObstacleMonitor/Src/obstacle_monitor.c $(FW)/SensorMeasurement/Src/sensor_measurement.c
HEADERS = mock_provider.h $(FW)/ObstacleMonitor/Inc/obstacle_monitor.h $(FW)/SensorMeasurement/Inc/sensor_measurement.h $(FW)/MotionControl/Inc/differential_drive.h
.PHONY: test sanitize isolation
build:
	mkdir -p $@
build/test: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test
	./build/test
sanitize: build/sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/sanitize
isolation:
	PYTHONDONTWRITEBYTECODE=1 python3 check_isolation.py
