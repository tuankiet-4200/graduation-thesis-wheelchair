# Stable-VM startup failed — Bridge fault-policy bottleneck

**Approved continuation13December:** the proposed Bridge-only correction is now
[Implemented/Host-tested/Target-built](B_LITE_BRIDGE_UART_RECOVERY_CLOSEOUT.md).
Its new [operator runbook](B_LITE_BRIDGE_UART_RECOVERY_RETEST_RUNBOOK.md) supersedes
the software-only next action below. Original failed evidence and uncertainty
remain unchanged; no new Bridge hardware verification is claimed.

13 December2026. Offline review only. **Idle test FAIL; powered motion BLOCKED.**
No new hardware helper, firmware modification, target build/flash, device access,
reset, K0, capture or repeated power sequence. Preserve every prior capture.

## Verified evidence

Current manifest remains HAND_MOUNT_V2/software_20261213_01. All compared captures
match powered STM3234156-byte SHA256
`849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff`.
419 frozen snapshots, raw CLI dumps, readbacks and file inventories independently
verified across the following five captures. All sampled outputs/authority/START0.

| Case | Recorded result |
|---|---|
| Stable-VM `idle-vm-on_bwyj0247/capture_5dney64s` | **1 snapshot**, tick19241, stateFAULT3/TRANSPORT2 already latched; session3670273253:1099347627; sequence0, RX14014, UART/parser/overflow0; soft0/hard1/resync0/recoveries0; saved proof0, backend0/first_valid0, STBY/CCRs0 |
| VM-OFF PASS `baseline-vm-off_00kttptk` |63 snapshots/7898 target ms; RX+22932, sequence1165 then session renewal→110; UART46 unchanged/parser0/overflow0. Starts with TRANSPORT2, fresh source permits K0, recovery0→1; ends READY/fault0 |
| Original switch `first-forward_8wac09wl` |208 snapshots, final software session+1/soft+1/hold1, fault0; continuous counters, UART47 unchanged |
| OUT+ switch `j6vuk1qt` |119 snapshots, final session+1/soft+1/hold1, fault0; continuous counters, UART93 unchanged |
| OUT+ switch `zlpwh9aw` |28 snapshots, same final soft-retirement signature/fault0, UART93 unchanged |

The new STM32 runtime was reinitialized relative to the earlier switch captures:
new random session, tick19s, counters/ack restarted. This fits the deliberate
operator NRST startup; one snapshot cannot establish a further unintended reset.
The hard fault predates capture. There is **no sampled onset interval or UART/RX
rate**. RX14014 equals286 complete49-byte frame lengths; RX/uptime≈728B/s is only
a whole-boot cumulative ratio, not a measured steady rate. It fits the Bridge's
HELLO100ms + LINK_FAULT200ms traffic (~735B/s), but packet types are not captured.

## Source-level diagnosis

- `icr_lite.c:85`: a decoded Bridge LINK_FAULT hard-latches STM32 TRANSPORT.
  `:86–89`: no HELLO/ACK binding admission; wrong session rejects, ordinary expiry
  produces soft hold. A missing binding by itself does not generate this hard fault.
- `app_b_lite.c:55`: **every UART event other than UART_DATA calls fail(2)**,
  including a single UART_FRAME_ERR. `fail→icr_bridge_fault` is sticky; valid
  subsequent STATUS cannot clear it. `icr_lite.c:207` rejects all Hand commands
  while Bridge faulted; HELLO and periodic LINK_FAULT continue (`app:77–86`).
- This asymmetry can block an otherwise usable link after one transient on the
  STM32→Bridge direction. STM32 UART/error counters measure the opposite receiver;
  their zero values do not rule out a Bridge receive event. A framing/break event
  around peer reset is plausible, not measured in this episode.
- Other Bridge hard causes remain possible: event capacity(1), driver/service
  gap(3), valid-CRC schema/internal(4), RF integrity(5), TX submission(6). Local
  STM32 initialization/re-arm/TX failure can also latch without parser counters.
  Its parser-hard/overflow paths would normally leave their corresponding counts.

**Most likely class:** Bridge hard-fault/report blockade during startup; not a
demonstrated binding deadlock or persistent STM32 UART storm. Exact Bridge
FIRST_FAULT/event type and fault-onset trace are absent, so the unique hardware
trigger and local-driver alternatives remain unresolved. Do not call it proven
power noise, an ORE recurrence, or a fixed physical UART defect.

## Existing host reproduction

Executed existing Bridge test binaries sequentially, normal and ASan/UBSan:
`stable`, `unbound`, `uart_event`, all6 executions PASS. No recompilation.
Stable/unbound each forward15 source commands with fault0. A **single injected
UART_FRAME_ERR**, followed by otherwise valid source/status input, yields fault1,
LINK_FAULT and **0 forwarded source commands**. The actual app is included in the
test harness; its current source SHA matches the exact retained Bridge build
provenance. This confirms the conditional fault-policy behavior, not that this
event occurred on hardware. No claim of a uniquely reproduced physical root cause.

## Exactly one next action — focused Bridge software correction

Propose a Bridge-only correction for **isolated recoverable UART FRAME/PARITY/BREAK
events**, replacing the blanket `non-DATA→hard fault` classification. Bounded
discard/flush of affected UART input, parser/old STATUS and pending report; send
STOP through the existing priority path; reacquire fresh STATUS/source. Existing
STM32 session retirement and release→VALID Neutral→new press remain mandatory.
Neither corrupt bytes nor cached movement may be forwarded or maintain authority.
Repeated disturbance must remain inhibited; failed repair must hard-latch.

Preserve hard latches for capacity/FIFO loss, queue, real driver/repair failure,
valid-CRC schema/integrity and RF ownership faults. Never auto-clear a Bridge or
STM32 hard latch already present. Keep STOP, all freshness deadlines,20ms guards,
boot defaults, output gate, Monitor/PI and independent cutoff unchanged. No
architecture/protocol rewrite or helper expansion is needed. Acceptance must cover
actual Bridge entry, corrupted-input rejection, clean resync/no stale auto-resume,
held Dead-man, STOP/timeout and genuine hard faults on host before any candidate
build/deployment. This is a **proposed availability-policy correction**, not an
assertion that the unknown hardware trigger was uniquely proved or repaired.

No further operator reset/power sequence or hardware capture is recommended now.
No build/flash in this review; the next action is software-only. Hand4/4 and old
baseline PASS remain scoped historical evidence; full B2/powered safety and
MOTOR-STARTUP-01 remain OPEN.

[Raw verification and host reproduction evidence](evidence/B_LITE/vm_stable_boot_failure_review_20261213_01/).
