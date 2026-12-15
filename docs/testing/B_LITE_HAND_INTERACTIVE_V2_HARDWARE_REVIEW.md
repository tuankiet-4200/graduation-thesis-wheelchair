# HAND V2 hardware regression review —14/12/2026

**No unique software root cause established. No speculative firmware change or
new firmware build. Current Hand image identity UNVERIFIED; do not call the pair
fully deployed/verified. Preserve V1 demo fallback and remaining16:00 demo time.**

[Raw review](evidence/B_LITE/HAND_INTERACTIVE_V2/hardware_review_20261214_01/hardware_review.json),
[Hand write/readback review](evidence/B_LITE/HAND_INTERACTIVE_V2/hardware_review_20261214_01/Hand_write_review.json),
[review manifest](evidence/B_LITE/HAND_INTERACTIVE_V2/hardware_review_20261214_01/review_manifest.json),
[manual identity/cold-boot/rollback procedure](B_LITE_HAND_INTERACTIVE_V2_HARDWARE_RECOVERY_RUNBOOK.md).

## Observations and deployment correction

- STM32 `deploy_stm32/flash_lfx8sf5b`: exact36588-byte858589eb…ffdb0d,
  FLASH/VERIFY/READBACK PASS, pinned manifest7cc4e415…51b3ac.
- Hand `flash_hand_ds3q9lvy/hand_1.txt`: exit0, MAC38:18:2b:2e:e9:d4; all3
  bootloader/partition/application writes completed, each `Hash of data verified.`.
  Application771232 bytes at0x10000, expected83bc0586…fe1425 artifact. Existing
  helper offline verification confirms exact argv/addresses/lengths/input hashes.
- Only189824 bytes have valid saved readback: complete25984-byte bootloader +
  first163840 application bytes. All match expected V2 bytes exactly. Partition
  and remaining application do not have successful saved readback in this run.
  Failed read at0x38000/32768 exit2 is wholly excluded, including partial bytes.
- `hand_8.txt` ends with running esptool stub and corrupt-data read failure;
  there is no normal Leaving/Hard resetting message. Hand may have remained in
  a programming/stub state, but this is not a proved physical runtime cause.
- Operator withdrew the second-PASS confirmation: no second V2 deployment
  receipt exists. Therefore **Hand deployed identity is UNVERIFIED**, despite
  successful historical write/partial matches. Do not assume either a wrong
  image or a verified full current image. Fresh live read of all3 parts is the
  next identity gate; old cached chunks alone cannot establish present identity.
- Bridge unchanged806384-byte c8ba16ba… image, boot2ae9635786b48dec, original build
  sources/checksums retained. Not rebuilt with V2. PC Voice/UDPv2 unchanged.

## Captures and counters

Raw Programmer dumps were decoded independently and match every JSONL sample;
all1634 recorded CLI operations exit0, both full STM32 readbacks exact V2.
Original FAIL/INTERRUPTED statuses are retained separately from the functional
failure/no-motion observation; exact Ctrl+C timing is not invented.

| Capture | Samples / host span | STOP counter | Sequence | Soft/resync |
|---|---:|---|---|---|
| capture_zemh1lew |623 /104.944s|3135→4400|0 throughout|1/0 unchanged|
| capture_d1caxnnb |192 /32.279s|4781→4989|0→18, max382|soft1→4, resync0→4|

Both: sampled ICR state0/IDLE, command0, authorized0, inhibited1, motion_state0,
starts/icr_starts/generation0, STBY/CCR/PI0, no first/Monitor/hard fault.
UART error38 is pre-existing and constant; parse/overflow0. feedback_valid1.
No PWM ever enabled in saved samples; no basis for motor, encoder, PI tuning.

`icr_stops` counts `icr_stop_local` invocations, including received priority STOP
while already idle. An already retired idle session need not rotate again. Thus
large STOP count is not motor activity or an automatic firmware fault. With
zero starts, normal motion completion cannot explain those STOP counters.
Early state0/seq0/constant session plus repeated STOP gives no effective initial
released-Neutral readiness. RX progress by itself can be HELLO/STOP, not valid
Hand authorization. Sender/reason of each STOP is absent from88-word snapshots.
Potential Bridge RF suspension/frame-error STOP paths exist, but no RF callback
or Hand log was captured to assign them uniquely.

First nonzero sequence in the second capture is at06:11:35.420UTC/tick412310,
STOP count4988; only one further STOP follows while command-header sequence
progress resumes. This is consistent with resumed Hand delivery, not proof of
an exact operator reconnect timestamp. Hand command-header admission updates
sequence only in HAND mode; it supports HAND routing in that tail, without
exposing selected source/peer IDs continuously in the snapshot. No valid
Neutral/control initialization is evidenced. Missing Mode ACK is not the cause:
console accepted request1/outcome10/selected1/state0/session8f3fde2f57ce5e31.

The console UART_RECOVERY tick439389 is394889 Bridge-ms after mode ACK44500;
a rough equal-rate projection is06:15:30.700UTC, after stored capture windows,
not an exact synchronized timestamp. It may correspond to reported intentional
power-down. Do not label it spontaneous V2 UART regression, or attribute all3
soft incidents to intentional actions without timestamps. Devices are now off;
next session is a fresh cold boot, not continuation of those sessions.

## Hypotheses checked and host coverage gap

Codec/schema is byte-identical to the retained Bridge build. V2 macro definitions
were verified in actual Hand/STM32 consumers; Hand SDK values match V1. The
additional focused mixed-build test links **retained Bridge codec/core with V2
OFF**, raw-byte boundary, to current Hand+actual STM32 UART with V2 ON. Initial/
natural F/B/L/R, loss, mode, STOP and turn scenarios pass (5 scenarios). This
rejects a reproduced basic codec/control-flag incompatibility; it does not prove
physical RF/boot/calibration, full retained Bridge app loop or all deployed states.

Previous platform tests delivered radio messages directly, modeled valid input
and often pre-calibrated the classifier. They compiled the Bridge core in the
same V2 test unit and did not exercise real programming-mode exit, sensor boot/
calibration, RF callbacks or availability. Their PASS did not establish that
Hand was running, qualified, communicating or fully readback-verified on hardware.
This test gap is recorded, not hidden by another broad regression campaign.

**Strongest diagnosis:** blocker precedes directional motor authorization: Hand
identity/runtime/readiness and source delivery/qualification are not established.
No concrete V2 authorization-code defect has been demonstrated. The~2s V1 delay
is not used to justify timer changes. One existing-telemetry released-Neutral
check after full identity/cold boot can distinguish calibration/button/WAIT_LINK
from gateway admission. No source deadlines, filtering, caps or safety gates change.

## Action and fallback

No replacement image/boards to flash for a speculative fix. The existing V2
images remain immutable, hardware acceptance FAILED/UNVERIFIED. Manual procedure
first reads **all current Hand flash bytes live**, reusing only the existing
read-only helper engine and validated prior write provenance. It deliberately
reuses zero cached payload bytes. Esptool read/connect may reset Hand; VM must
remain physically disconnected. Fail/mismatch stops, no retry/reflash loop.

After identity PASS, one fresh cold boot with Hand stationary/released Neutral
and actual mode ACK/safe READY baseline. Use existing periodic Hand telemetry,
15s, no directional motion or sub-second actions. If readiness is still missing,
stop V2 investigation and prioritize V1 rollback for16:00; do not sacrifice Voice
microphone rehearsal for another speculative correction/powered trial.

Verified V1 tag/commit,22 artifacts and local archive remain unchanged. Exact
rollback is **Hand770784/de743027…e62761 +STM3236308/20640400…9640607**, Bridge
unchanged. Requires separate operator deployment approval; no Codex hardware,
reset, flash, firmware build, commit or push. V1 still needs release/Neutral/new
press each movement and retains its scoped bench-only acceptance. Existing new
Voice/mic/assist/30s/90deg/full-safety open scopes remain unaccepted.
