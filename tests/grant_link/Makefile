CC = gcc
CORE = ../../firmware/stm32_controller/Core
COMMON = ../../firmware/common
CPPFLAGS = -I$(CORE)/Inc -I$(COMMON)/protocol -I$(COMMON)/control
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_grant_link.c $(CORE)/Src/grant_link.c $(CORE)/Src/uart_transport.c $(CORE)/Src/rx_commit.c \
          $(wildcard $(COMMON)/protocol/*.c $(COMMON)/control/*.c)
HEADERS = $(CORE)/Inc/rx_commit.h $(CORE)/Inc/grant_link.h $(CORE)/Inc/uart_transport.h \
          $(wildcard $(COMMON)/protocol/*.h $(COMMON)/control/*.h)
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all
.PHONY: test sanitize
build:
	mkdir -p $@
build/test_grant_link: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_grant_link_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test_grant_link
	./build/test_grant_link
sanitize: build/test_grant_link_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_grant_link_sanitize
