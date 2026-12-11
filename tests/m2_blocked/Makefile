CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -I$(CORE)/Inc -I$(COMMON)/control -I$(COMMON)/protocol -DSTM32_DEMO_RUNTIME=1 -DSTM32_M9_LOCAL_ACK=1 -DUT_RX_SLICE_BYTES=32 -DSF_ACK_DIAGNOSTICS=1
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
SRC = test_blocked.c $(addprefix $(CORE)/Src/,grant_link.c rx_commit.c uart_transport.c) $(wildcard $(COMMON)/control/*.c $(COMMON)/protocol/*.c)
HEADERS = $(wildcard $(CORE)/Inc/*.h $(COMMON)/control/*.h $(COMMON)/protocol/*.h) ../rx_commit/test_rx_commit.c
DIAG ?= 1
CPPFLAGS += -DSTM32_M9_M2_DIAGNOSTICS=$(DIAG)
MODES = normal retry-fault retry-resolve stop physical-backlog
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_$(DIAG): $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SRC) -o $@
build/test_san_$(DIAG): $(SRC) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SRC) -o $@
test: build/test_$(DIAG)
	for mode in $(MODES); do ./build/test_$(DIAG) $$mode || exit 1; done
sanitize: build/test_san_$(DIAG)
	for mode in $(MODES); do ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_san_$(DIAG) $$mode || exit 1; done
