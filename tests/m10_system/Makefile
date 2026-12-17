# Consumed only in the isolated, identity-verified RF4 source snapshot.
include ../icr_lite/Makefile
M10_SRC = test_transitions.c $(filter-out test_platform.c,$(PLATFORM)) $(COMMON)/icr/hand_rf.c
M10_INC = $(M_INC)
M10_FLAGS = $(FLAGS) $(EXTRA_FLAGS) -DICR_HAND_INTERACTIVE_V2=1 -DB2_HAND_DEMO_MS=30000 -DSTM32_OBSTACLE=0 -DSTM32_ICR_MOTION=1 -DSTM32_ICR_RUNTIME=1
build/transition_%: $(M10_SRC)
	mkdir -p build
	$(CC) $(M10_FLAGS) -DB2_ALLOW_VM=$* $(M10_INC) $(M10_SRC) -lm -o $@
build/transition_san_%: $(M10_SRC)
	mkdir -p build
	$(CC) $(M10_FLAGS) $(SAN) -DB2_ALLOW_VM=$* $(M10_INC) $(M10_SRC) -lm -o $@

build/recovery_proof: test_recovery_proof.c $(MOTION) $(CORE)
	mkdir -p build
	$(CC) $(M10_FLAGS) $(M_INC) $< $(MOTION) $(CORE) -lm -o $@
build/recovery_proof_san: test_recovery_proof.c $(MOTION) $(CORE)
	mkdir -p build
	$(CC) $(M10_FLAGS) $(SAN) $(M_INC) $< $(MOTION) $(CORE) -lm -o $@
