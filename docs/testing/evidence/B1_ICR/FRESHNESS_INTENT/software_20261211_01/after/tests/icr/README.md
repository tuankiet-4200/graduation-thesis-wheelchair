# ICR B1 targeted host verification

Run from repository root:

```sh
python3 tools/verify_icr_b1.py --host
```

This records exact commands/exit codes/output hashes in a new B1 evidence folder.
For the LINK_FAULT correction use `python3 tools/verify_icr_link_fault.py --host`
and its separate evidence namespace; initial B1 hash checks retain their old inputs.
`make -C tests/icr test sanitize` runs11 behavioral groups with complete
publisher→forwarder→codec→runtime fixtures, actual STM32 adapter on fake HAL,
and actual ESP-NOW raw callbacks on existing fake ESP-IDF. All use synthetic
clocks/input. ASan/UBSan enabled; LeakSanitizer disabled because sandbox ptrace
prevents its runtime (firmware cores use no dynamic allocation).

Covers normal directions/periodic intent, bootstrap/session/reset/reconnect,
held input, release/Neutral STOP, invalid/stale gestures, sequence/replay/wrap,
beacon freshness, sticky STOP vs movement, Bridge residence/no cached replay,
fault/K0 recovery/mode revocation, malformed/partial UART recovery, bounded
processing/sustained input, ring/FIFO overflow and callback ownership/loss.
Fake interrupt interleavings validate adapter software behavior; they do not
prove physical ISR timing, radio delay, UART electrical integrity or safety.

Reused suites: protocol/COBS/CRC/parser, Hand (actual RF transport, including
observation-disabled/enabled legacy preservation), gesture and MPU6050. No
unrelated historical motion regression. Build commands:

```sh
python3 tools/verify_icr_b1.py --build hand
python3 tools/verify_icr_b1.py --build bridge
python3 tools/verify_icr_b1.py --build stm32
```

ESP build dirs `firmware/esp32_{hand,bridge}/build/icr_b1` are dedicated to B1.
STM32 build uses isolated copied project/workspace, profile `ICR_Communication`.
Every build attempt archives its own artifacts/config/hashes; no hardware access.
Initial identities/results: `docs/testing/evidence/B1_ICR/software/final_manifest_v2.json`.
Current LINK_FAULT correction identities: `docs/testing/evidence/B1_ICR/LINK_FAULT_RESOLUTION/software_20261211_01/final_manifest.json`.
The added K0/session group and second physical-button host test cover recovery
followed by a READY-state press. RF cases include timely49ms completion consumed
at50ms (including clock wrap), genuine timeout, queue loss, duplicate and wrong
ticket handling. `tests/icr_bridge` exercises the actual Bridge entry point and
first-fault reporting; UART/RF/clock drivers are mocked.
