CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_uart_transport.c $(CORE)/Src/uart_transport.c $(CORE)/Src/usart2_loopback.c \
          $(CORE)/Src/usart2_fault_test.c \
          $(wildcard $(COMMON)/protocol/*.c)
HEADERS = $(CORE)/Inc/uart_transport.h $(CORE)/Inc/usart2_loopback.h \
          $(CORE)/Inc/usart2_fault_test.h \
          $(wildcard $(COMMON)/protocol/*.h) ../protocol/reference_vectors.h
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
BINDING_SOURCES = test_stm32_uart2.c $(CORE)/Src/stm32_uart2.c $(CORE)/Src/stm32_app.c \
                  $(filter-out test_uart_transport.c,$(SOURCES)) $(wildcard $(COMMON)/control/*.c)
BINDING_SOURCES += $(CORE)/Src/grant_link.c $(CORE)/Src/rx_commit.c fake_runtime_clock.c
BINDING_HEADERS = fake_hal/stm32f4xx_hal.h $(CORE)/Inc/stm32_uart2.h $(CORE)/Inc/stm32_app.h \
                  $(wildcard $(COMMON)/control/*.h)
BINDING_HEADERS += $(CORE)/Inc/rx_commit.h $(CORE)/Inc/stm32_runtime.h $(CORE)/Inc/grant_link.h
FAULT_SOURCES = test_uart_faults.c $(filter-out test_stm32_uart2.c,$(BINDING_SOURCES))
.PHONY: all test sanitize
all: build/test_uart_transport build/test_stm32_uart2 build/test_uart_faults
build:
	mkdir -p $@
build/test_uart_transport: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_uart_transport_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
build/test_stm32_uart2: $(BINDING_SOURCES) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(BINDING_SOURCES) -o $@
build/test_stm32_uart2_sanitize: $(BINDING_SOURCES) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(BINDING_SOURCES) -o $@
build/test_uart_faults: $(FAULT_SOURCES) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(FAULT_SOURCES) -o $@
build/test_uart_faults_sanitize: $(FAULT_SOURCES) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(FAULT_SOURCES) -o $@
test: build/test_uart_transport build/test_stm32_uart2 build/test_uart_faults build/test_stm32_uart2_profile build/test_uart_publication
	./build/test_stm32_uart2_profile --trace-freeze
	./build/test_uart_publication
	./build/test_uart_publication --runtime
	./build/test_uart_publication --close
	./build/test_stm32_uart2_profile --grant-runtime
	./build/test_uart_transport
	./build/test_stm32_uart2
	./build/test_stm32_uart2 --grant-runtime
	./build/test_uart_faults
	./build/test_uart_faults --abort-fail
	./build/test_uart_faults --init-fail
	./build/test_uart_faults --abort-defer
	./build/test_uart_faults --drop-echo
	./build/test_uart_faults --stale-probe
	./build/test_uart_faults --runtime-guard
sanitize: build/test_uart_transport_sanitize build/test_stm32_uart2_sanitize build/test_uart_faults_sanitize build/test_stm32_uart2_profile_sanitize build/test_uart_publication_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_stm32_uart2_profile_sanitize --trace-freeze
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_publication_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_publication_sanitize --runtime
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_publication_sanitize --close
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_stm32_uart2_profile_sanitize --grant-runtime
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_transport_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_stm32_uart2_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_stm32_uart2_sanitize --grant-runtime
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --abort-fail
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --init-fail
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --abort-defer
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --drop-echo
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --stale-probe
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_uart_faults_sanitize --runtime-guard

PROFILE_SOURCES = $(BINDING_SOURCES) $(CORE)/Src/uart_profile.c $(CORE)/Src/rx_backlog_trace.c
build/test_stm32_uart2_profile: $(PROFILE_SOURCES) $(HEADERS) $(BINDING_HEADERS) $(CORE)/Inc/uart_profile.h Makefile | build
	$(CC) -DSTM32_UART_PROFILE=1 -DSTM32_RX_BACKLOG_TRACE=1 -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(PROFILE_SOURCES) -o $@
build/test_stm32_uart2_profile_sanitize: $(PROFILE_SOURCES) $(HEADERS) $(BINDING_HEADERS) $(CORE)/Inc/uart_profile.h Makefile | build
	$(CC) -DSTM32_UART_PROFILE=1 -DSTM32_RX_BACKLOG_TRACE=1 -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(PROFILE_SOURCES) -o $@

HEADERS += ../../firmware/stm32_controller/Core/Inc/work_hooks.h

# White-box test compiles the binding via include, retaining actual HAL fixture
# code without adding a target API. Do not also link stm32_uart2.c here.
PUBLICATION_SOURCES = test_uart_publication.c $(filter-out test_stm32_uart2.c $(CORE)/Src/stm32_uart2.c,$(BINDING_SOURCES))
PUBLICATION_HEADERS = test_stm32_uart2.c $(CORE)/Src/stm32_uart2.c $(CORE)/Inc/uart_profile.h
build/test_uart_publication: $(PUBLICATION_SOURCES) $(PUBLICATION_HEADERS) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(PUBLICATION_SOURCES) -o $@
build/test_uart_publication_sanitize: $(PUBLICATION_SOURCES) $(PUBLICATION_HEADERS) $(HEADERS) $(BINDING_HEADERS) Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(PUBLICATION_SOURCES) -o $@

HEADERS += $(CORE)/Inc/rx_backlog_trace.h

POST_SOURCES = test_post_continuation.c $(filter-out test_uart_publication.c,$(PUBLICATION_SOURCES)) $(CORE)/Src/work_budget.c
build/test_post_continuation: $(POST_SOURCES) $(PUBLICATION_HEADERS) $(HEADERS) $(BINDING_HEADERS) $(CORE)/Inc/work_budget.h Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(POST_SOURCES) -o $@
build/test_post_continuation_sanitize: $(POST_SOURCES) $(PUBLICATION_HEADERS) $(HEADERS) $(BINDING_HEADERS) $(CORE)/Inc/work_budget.h Makefile | build
	$(CC) -Ifake_hal $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(POST_SOURCES) -o $@
.PHONY: post-test post-sanitize
post-test: build/test_post_continuation
	for mode in gap activity irq-idle irq-post stop error generation epoch starvation; do ./build/test_post_continuation $$mode || exit 1; done
post-sanitize: build/test_post_continuation_sanitize
	for mode in gap activity irq-idle irq-post stop error generation epoch starvation; do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_post_continuation_sanitize $$mode || exit 1; done
test: post-test
sanitize: post-sanitize
