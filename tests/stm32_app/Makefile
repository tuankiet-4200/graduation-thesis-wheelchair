CC = gcc
CPPFLAGS = -I../../firmware/stm32_controller/Core/Inc \
           -I../../firmware/common/protocol -I../../firmware/common/control
CFLAGS = -std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror
SOURCES = test_stm32_app.c ../../firmware/stm32_controller/Core/Src/stm32_app.c \
          $(wildcard ../../firmware/common/protocol/*.c ../../firmware/common/control/*.c)
HEADERS = ../../firmware/stm32_controller/Core/Inc/stm32_app.h \
          $(wildcard ../../firmware/common/protocol/*.h ../../firmware/common/control/*.h)
SANFLAGS = -O1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all

.PHONY: all test sanitize
all: build/test_stm32_app
build:
	mkdir -p $@
build/test_stm32_app: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SOURCES) -o $@
build/test_stm32_app_sanitize: $(SOURCES) $(HEADERS) Makefile | build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SANFLAGS) $(SOURCES) -o $@
test: build/test_stm32_app
	./build/test_stm32_app
sanitize: build/test_stm32_app_sanitize
	ASAN_OPTIONS=detect_leaks=0:halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 ./build/test_stm32_app_sanitize
