CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control
LINK_SOURCES = ../../firmware/stm32_controller/Core/Src/grant_link.c ../../firmware/stm32_controller/Core/Src/uart_transport.c ../../firmware/stm32_controller/Core/Src/rx_commit.c
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_runtime.c $(CORE)/Src/runtime_foundation.c $(CORE)/Src/stm32_app.c \
          $(wildcard $(COMMON)/protocol/*.c $(COMMON)/control/*.c)
SOURCES += $(LINK_SOURCES) $(CORE)/Src/work_budget.c
ADMISSION_SOURCES = test_admission.c $(filter-out test_runtime.c,$(SOURCES))
HEADERS = $(CORE)/Inc/runtime_foundation.h $(CORE)/Inc/stm32_app.h \
          $(wildcard $(COMMON)/protocol/*.h $(COMMON)/control/*.h)
HEADERS += ../../firmware/stm32_controller/Core/Inc/rx_commit.h ../../firmware/stm32_controller/Core/Inc/grant_link.h ../../firmware/stm32_controller/Core/Inc/uart_transport.h
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
HEADERS += $(CORE)/Inc/work_hooks.h $(CORE)/Inc/work_budget.h
PLATFORM_SOURCES = test_stm32_runtime.c $(CORE)/Src/stm32_runtime.c $(filter-out test_runtime.c,$(SOURCES))
PLATFORM_HEADERS = fake_hal/stm32f4xx_hal.h $(CORE)/Inc/stm32_runtime.h
.PHONY: all test sanitize
all: build/test_runtime
build:
	mkdir -p $@
build/test_runtime: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_runtime_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
build/test_admission: $(ADMISSION_SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(ADMISSION_SOURCES) -o $@
build/test_admission_sanitize: $(ADMISSION_SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(ADMISSION_SOURCES) -o $@
build/test_platform: $(PLATFORM_SOURCES) $(HEADERS) $(PLATFORM_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(PLATFORM_SOURCES) -o $@
build/test_platform_diag: $(PLATFORM_SOURCES) $(HEADERS) $(PLATFORM_HEADERS) Makefile | build
	$(CC) -DSTM32_UART_DIAGNOSTIC_MODE=1 -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(PLATFORM_SOURCES) -o $@
build/test_platform_sanitize: $(PLATFORM_SOURCES) $(HEADERS) $(PLATFORM_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(PLATFORM_SOURCES) -o $@
build/test_platform_diag_sanitize: $(PLATFORM_SOURCES) $(HEADERS) $(PLATFORM_HEADERS) Makefile | build
	$(CC) -DSTM32_UART_DIAGNOSTIC_MODE=1 -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(PLATFORM_SOURCES) -o $@
test: build/test_runtime build/test_platform build/test_platform_diag build/test_platform_profile build/test_admission
	./build/test_admission
	./build/test_platform_profile profile-deadline
	./build/test_platform_profile scheduler
	./build/test_platform_profile work
	./build/test_platform_profile work-mandatory
	./build/test_runtime
	./build/test_platform
	./build/test_platform init-error
	./build/test_platform pll-error
	./build/test_platform tick-error
	./build/test_platform seed-error
	./build/test_platform timeout
	./build/test_platform fatal
	./build/test_platform deadline
	./build/test_platform scheduler
	./build/test_platform work
	./build/test_platform work-mandatory
	./build/test_platform scheduler-jitter
	./build/test_platform_diag
sanitize: build/test_runtime_sanitize build/test_platform_sanitize build/test_platform_diag_sanitize build/test_platform_profile_sanitize build/test_admission_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_admission_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_profile_sanitize profile-deadline
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_profile_sanitize scheduler
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_profile_sanitize work
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_profile_sanitize work-mandatory
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_runtime_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize init-error
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize pll-error
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize tick-error
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize seed-error
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize timeout
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize fatal
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize deadline
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize scheduler
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize work
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize work-mandatory
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_sanitize scheduler-jitter
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_platform_diag_sanitize

PROFILE_SOURCES = $(PLATFORM_SOURCES) $(CORE)/Src/uart_profile.c $(CORE)/Src/rx_backlog_trace.c
build/test_platform_profile: $(PROFILE_SOURCES) $(HEADERS) $(PLATFORM_HEADERS) $(CORE)/Inc/uart_profile.h Makefile | build
	$(CC) -DSTM32_UART_PROFILE=1 -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(PROFILE_SOURCES) -o $@
build/test_platform_profile_sanitize: $(PROFILE_SOURCES) $(HEADERS) $(PLATFORM_HEADERS) $(CORE)/Inc/uart_profile.h Makefile | build
	$(CC) -DSTM32_UART_PROFILE=1 -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(PROFILE_SOURCES) -o $@

HEADERS += $(CORE)/Inc/rx_backlog_trace.h
