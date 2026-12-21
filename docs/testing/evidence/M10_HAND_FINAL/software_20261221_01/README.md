# HAND final host verification, no hardware

`software_verification.json` names focused PASS groups/receipt hashes. Fresh native
GCC normal+ASan/UBSan, not cached binaries. Current test entrypoints:

```bash
make -C tests/hand_final O=/tmp/hand-final-offline test
make -B -C tests/hand_final -f Makefile.native O=/tmp/hand-final-native /tmp/hand-final-native/app /tmp/hand-final-native/continuous
/tmp/hand-final-native/app manual_cal
/tmp/hand-final-native/app manual_noref
/tmp/hand-final-native/app manual_old_bridge
/tmp/hand-final-native/app manual_running
/tmp/hand-final-native/app manual_active_late
/tmp/hand-final-native/app natural
/tmp/hand-final-native/continuous
```

Firmware builds used the existing serial builder, hand-final flag, fresh isolated
namespace build_20261221_01; exactly one build per affected board after focused tests.
No target IO, flash/reset/readback. Source checkpoints in candidate_manifest.
Preserved test failures: angle fixture jumped through FAST_MOTION rather than a
valid Neutral transition; continuous fixture expected nonzero PI duty even with
valid enabled/authorized target tracking; wrong old Bridge case name. Corrected
fixtures, not runtime guards. Additional actual-loop regression guards third-hold
against falling through to ordinary movement when oldBridge denies calibration.
Failed receipts remain local/archive; no historical hardware result edited.

Historical M7 isolation verifier freezes old core hashes and fails for reviewed
new source, so its FAIL is retained as such; it was not changed to claim PASS.
Actual retained motion executable1100checks normal+sanitizer PASS. New static source
identity, complete artifact SHA/config and archive verification are under ../build*.
The archive preserves native bins, logs, configs/new artifacts and all3rollbackapps;
original paths unchanged. See M10_HAND_FINAL_IMPLEMENTATION_VI.md for scope/limits.
