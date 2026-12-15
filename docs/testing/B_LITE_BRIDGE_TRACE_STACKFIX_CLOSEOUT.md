# Bridge trace startup stack regression —15/12/2026

**Minimal fix implemented / focused software PASS / ONE Bridge build PASS.
NOT FLASHED or hardware-verified. Powered HAND remains blocked.**
[New manifest](evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/final_manifest.json),
[updated existing runbook](B_LITE_BRIDGE_FIRST_INCIDENT_RUNBOOK.md),
[stack evidence](evidence/B_LITE/HAND_INTERACTIVE_V2/bridge_trace_stackfix_20261215_01/stack_analysis.json).

## Confirmed cause and exact deployed image

Operator Bridge MAC/flash/full-readback PASS `flash_bridge_pmw5gvc5`; failed
console `incident_zjhfrxth` is preserved, including original missing-ACK status.
The raw log contains4 explicit `bridge_trace` stack-overflow errors and4 complete
SW_CPU_RESET records, no MODE_RESULT/BT_ARM/BT_BEGIN. This is a real diagnostic
startup crash loop, **not evidence of the original unexpected Bridge STOP cause**.

Saved ELF SHA256
`7956c70a1482ff07a51c808d641a896583fff21f68ed9933f8b4b9353e35373b`
matches reported prefix7956c70a1. Exact addr2line mapping:

```
40081c31 panic_abort
4008a5c1 esp_system_abort
4008b4c2 vApplicationStackOverflowHook
4008c803 vTaskSwitchContext
4008b5cc _frxt_dispatch
4008b57e _frxt_int_exit
```

This identifies canary detection during context switching, not the exact earlier
instruction that crossed the stack boundary. No live stack dump/HWM was obtained.

**Root defect:** installed ESP-IDF5.4.1 Xtensa uses `portSTACK_TYPE uint8_t`, so
`StackType_t logger_stack[1024]` was **1024 bytes**. Passing `sizeof logger_stack`
therefore requested1024, not4096. Old ELF independently confirms symbol size0x400.
The earlier host shim incorrectly used `uint32_t StackType_t`, producing4096 and
concealing this target ABI error. The prior4096-byte claim was wrong.

Logger reserved608 bytes immediately on entry for automatic record456/line100
plus frame overhead, before blocking at the empty queue. No export was armed,
so printf is not proved to have initiated the startup crash. RTOS queue/wrapper,
register spills/context-save need further stack; the1024 allocation was inadequate.
Export would also be invalid: logger608 + checksum/line496 already exceeds1024
before formatting library calls. Do not attribute these explicit panics to the
older truncated boot-fragment anomaly or RF proof timing.

## Minimal correction / ownership

Only production firmware change: `firmware/esp32_bridge/main/bridge_trace.c`.

- Allocate named4096 **bytes** as `StackType_t[4096/sizeof(StackType_t)]`, assert
  `sizeof logger_stack==4096`, pass that actual byte size to task creation.
- Put logger record456 bytes and line100 bytes in private preallocated static
  storage. Single logger is their only writer. Producer copies the frozen source
  to its independent one-slot FreeRTOS queue; queue synchronization unchanged.
- Remove456-byte automatic word arrays from checksum/format helpers. Load one
  scalar word using `memcpy`, retain identical endian/format/checksum and helper
  reentrancy. No shared mutable scratch buffer or allocation introduced.
- Empty logger blocks on queue, no startup formatting. Export still starts after
  STOP UART submission, idle priority, fixed chunks/yields. Task priority, capture
  arming, diagnostic fields/semantics and communication code unchanged.

`tools/bridge_first_incident.py` now scans a bounded32KiB raw tail before ACK
handling/transmission. Explicit stack overflow, panic/abort or repeated **complete**
SW_CPU_RESET records terminate promptly, close serial and save startup-failure
status/raw. Partial task names/chunks and no-newline panic are handled; malformed
`rst:ets` fragments alone are not counted as resets. No retry/reset/trace arm.

Test changes only: actual1-byte Xtensa shim and cold-empty-queue/static destination
checks in `test_bridge_trace_export.c`; panic/reset-loop and mocked serial-loop
tests in `test_bridge_trace_decode.py`. Existing runbook updated with new hashes/
namespace/startup stop conditions; previous version copied to evidence/before.

## Stack analysis and focused checks

Exact target compile command + `-fstack-usage` for two standalone analysis objects
(old/new), no additional firmware link/build:

| Function's own compiler frame | Old | New |
|---|---:|---:|
| logger |608|48|
| bt_checksum |496|48|
| bt_line |496|64|

New linked ELF disassembly confirms48/48/64 and stack symbol0x1000. Target port
context frame192/coprocessor save96, TLS section size0 in the inspected old image.
These values are not all necessarily simultaneously live at every program point.

4096 allocation includes engineering headroom for the actual integer-only format
path, not merely the48-byte logger frame. Inspected linked library frames include
snprintf192, `_svfprintf_r`/`_vfprintf_r`800, esp_log_write80, esp_log_writev48,
vprintf48, queue64 and wrapper32; buffering helpers/locks/VFS/indirect calls and
Xtensa window/context spills must also fit. For example listed direct formatter
frames48+64+192+800=1104 before remaining library/port overhead. Moving bulk buffers
off stack and providing real4096 addresses the demonstrated1024-byte defect.
This is a bounded engineering allocation, **not a certified worst-case sum or a
measured ESP32 high-water mark**. The VM-OFF startup/trace gate is still mandatory.
Stack canary detection stays enabled; no safety detector was disabled.

**50 focused evaluations PASS:**34 actual-app trace normal/sanitizer;2 actual
ESP-only exporter normal/sanitizer with1-byte RTOS shim and startup blocking;
14 decoder/startup-console tests. Actual saved panic is detected before the
recorded first LOCAL_TX; mocked serial integration sends no mode/arm command.
Serialized114-word export is byte-for-byte identical to old valid host output.
No host stack budget is represented as MCU HWM or physical startup PASS.

## Frozen candidate / remaining boundary

Exactly one ESP-IDF5.4.1 Bridge configure/build PASS. No C warning; existing SDK
Bluetooth Kconfig visible-if warning retained. Effective CONFIG values exactly
match failed808832 and `CONFIG_FREERTOS_CHECK_STACKOVERFLOW_CANARY=y` stays enabled.

- New BIN **808832 bytes**, SHA256
  **ce99b123914aad4f6b8e1d2db81851a69dfd384523ad4add61c40f01fc69dce2**.
- Same size as failed808832/**2da0ad47…5057d5**; use manifest/hash, never size alone.
- Exact STM32 Option C38092, Hand771360, Voice/common/RF/application communication
  source untouched. Original Bridge806384, failed808832, V1 archive/tag and all
  raw/manifests/artifacts preserved. No STM32/Hand build.
- No hardware/flash/reset/commit/push. Deployment requires separate approval.

Use updated existing runbook for one manual Bridge-only MAC/full-readback,
VM physically disconnected, startup/HAND ACK/READY then one released-Neutral
first-incident trace. No cold-boot/retry campaign or powered step. If startup
panic recurs, preserve raw and stop immediately; do not classify it as the original
STOP cause. Only after valid first-event evidence choose a practical correction
or explicit fallback. Original communication root cause and powered/full safety
acceptance remain OPEN; Voice hardware remains deferred.
