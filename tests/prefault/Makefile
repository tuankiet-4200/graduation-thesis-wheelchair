CC = gcc
.DEFAULT_GOAL := test
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
TRACE = $(CORE)/Src/prefault_trace.c
WB = $(CORE)/Src/work_budget.c
HEADERS = $(wildcard $(CORE)/Inc/*.h $(COMMON)/protocol/*.h $(COMMON)/control/*.h)
POLICY = $(wildcard $(COMMON)/protocol/*.c $(COMMON)/control/*.c)
LINK = $(CORE)/Src/grant_link.c $(CORE)/Src/uart_transport.c $(CORE)/Src/rx_commit.c
PLATFORM = ../runtime/test_stm32_runtime.c $(CORE)/Src/stm32_runtime.c $(CORE)/Src/runtime_foundation.c $(CORE)/Src/stm32_app.c $(LINK) $(POLICY) $(WB) $(TRACE)
POST = ../grant_link/test_post_schedule.c $(LINK) $(POLICY) $(WB) $(TRACE)
build/platform_on_sanitize: $(PLATFORM) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) -I../runtime/fake_hal $(CFLAGS) $(SANFLAGS) -DSTM32_PREFAULT_TRACE=1 $(PLATFORM) -o $@
build/post_on_sanitize: $(POST) ../grant_link/test_grant_link.c $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) -DSTM32_PREFAULT_TRACE=1 $(POST) -o $@
build/bench_on: bench_cost.c $(TRACE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -DSTM32_PREFAULT_TRACE=1 bench_cost.c $(TRACE) -o $@
build/bench_off: bench_cost.c $(TRACE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) bench_cost.c $(TRACE) -o $@
.PHONY: bench
bench: build/bench_on build/bench_off
	for run in 1 2 3 4 5; do ./build/bench_off && ./build/bench_on || exit 1; done
.PHONY: test sanitize compare
build:
	mkdir -p $@
build/unit: test_trace.c $(TRACE) $(WB) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -DSTM32_PREFAULT_TRACE=1 test_trace.c $(TRACE) $(WB) -o $@
build/unit_sanitize: test_trace.c $(TRACE) $(WB) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) -DSTM32_PREFAULT_TRACE=1 test_trace.c $(TRACE) $(WB) -o $@
build/off: test_off.c $(TRACE) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) test_off.c $(TRACE) -o $@
build/platform_on: $(PLATFORM) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) -I../runtime/fake_hal $(CFLAGS) -DSTM32_PREFAULT_TRACE=1 $(PLATFORM) -o $@
build/platform_off: $(PLATFORM) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) -I../runtime/fake_hal $(CFLAGS) $(PLATFORM) -o $@
build/post_on: $(POST) ../grant_link/test_grant_link.c $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) -DSTM32_PREFAULT_TRACE=1 $(POST) -o $@
build/post_off: $(POST) ../grant_link/test_grant_link.c $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(POST) -o $@
compare: build/platform_on build/platform_off build/post_on build/post_off
	for mode in ok timeout init-error seed-error deadline; do ./build/platform_on $$mode > build/on.txt && ./build/platform_off $$mode > build/off.txt && diff -u build/off.txt build/on.txt || exit 1; done
	./build/post_on > build/post_on.txt
	./build/post_off > build/post_off.txt
	diff -u build/post_off.txt build/post_on.txt
	for mode in --v2-rx --v2-pre --v2-tx --v2-delay; do ./build/post_on $$mode > build/on.txt && ./build/post_off $$mode > build/off.txt && diff -u build/off.txt build/on.txt || exit 1; done
	@echo 'RESULT: trace ON/OFF identical Runtime/Safety/Grant test outputs PASS'
test: build/unit build/off compare
	for mode in history wrap saturation freeze reasons transport overhead; do ./build/unit $$mode || exit 1; done
	./build/off
sanitize: build/unit_sanitize build/platform_on_sanitize build/post_on_sanitize compare
	for mode in history wrap saturation freeze reasons transport overhead; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/unit_sanitize $$mode || exit 1; done
	for mode in ok timeout init-error seed-error deadline; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/platform_on_sanitize $$mode || exit 1; done
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/post_on_sanitize > build/post_sanitize.txt
	diff -u build/post_off.txt build/post_sanitize.txt
