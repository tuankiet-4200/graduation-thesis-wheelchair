CC=gcc
R=../..
G=$(R)/firmware/esp32_hand/components/hand_gesture
I=$(R)/firmware/common/input
O?=build
CFLAGS=-std=c11 -O1 -g -Wall -Wextra -Wconversion -Wshadow -Werror -I$(G)/include -I$(I)
SRC=test_manual.c $(G)/hand_manual.c $(G)/hand_gesture.c $(I)/triple_click.c
HEADERS=$(wildcard $(G)/include/*.h $(I)/*.h)
$(O)/manual: $(SRC) $(HEADERS)
	mkdir -p $(O)
	$(CC) $(CFLAGS) $(SRC) -lm -o $@
$(O)/manual_san: $(SRC) $(HEADERS)
	mkdir -p $(O)
	$(CC) $(CFLAGS) -fsanitize=address,undefined -fno-sanitize-recover=all $(SRC) -lm -o $@
test: $(O)/manual $(O)/manual_san
	$(O)/manual
	ASAN_OPTIONS=detect_leaks=0 $(O)/manual_san
