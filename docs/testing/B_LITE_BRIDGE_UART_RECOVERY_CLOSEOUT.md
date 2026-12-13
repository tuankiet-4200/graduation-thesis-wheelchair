# B-Lite — Bridge UART recovery software closeout

**Hardware deployment update13December:** corrected Bridge exact MAC/write/all
readbacks PASS (`flash_bridge_1kaew5vt`), independently verified. Latest valid
VM-OFF tpnov5ld has no hard latch but stays IDLE through five soft/resync events;
READY/first powered START remain blocked. This does not prove the line-error
recovery path was exercised or close hardware acceptance. Follow
[current incident/input-proof review](B_LITE_VM_OFF_READY_SOFT_INCIDENT_REVIEW.md).
Software preparation status below is historical; artifacts are unchanged.

13 December2026, develop. **Implemented / Host-tested / Bridge Target-built.
New Bridge NOT flashed or Hardware-verified.** No Codex device access, reset,
flash, powered testing, commit or push. Previous physical trigger remains unknown.

## Correction and safety semantics

`firmware/esp32_bridge/main/app_b_lite.c` previously hard-latched every non-DATA
UART event. FRAME/PARITY/BREAK/DATA_BREAK now enter a recoverable incident:

1. Drop pending source data, old STATUS and parser state; flush UART FIFO/RX ring.
   The task is the only RX reader. ESP-IDF5.4.1 `uart_flush_input` is used; no
   peripheral reinitialization, allocation or new task. Failed flush is hard.
2. Queue existing priority STOP. Until STOP is submitted and UART TX completes,
   drain/discard UART input and reject motion reports. Then flush/reset input a
   second time to discard pre-STOP STATUS bytes. Event queue is **not** cleared:
   a FIFO/capacity event behind a line event still hard-latches.
3. Require two advancing current-session STATUS frames after that boundary, with
   non-RUNNING/command0 proof. STM32 has one outstanding49-byte STATUS at40ms, so
   this excludes the single pre-STOP frame that could already be in flight.
4. Only a current-session Hand report with VALID, Neutral, released, intent0,
   fresh arrival and a beacon at/after the new proof may reopen forwarding.
   Keep ENABLE blocked until that release report has actually been submitted to
   UART; it cannot be overwritten by cached movement while still queued.
5. STM32 remains final authority. It revokes on received STOP (or unchanged source
   timeout if STOP is lost). Fresh release→VALID Neutral→new press is required;
   held input/old session/old beacon cannot resume the prior command.

Repeated line events discard/restart this local proof and keep STOP priority.
Persistent errors or missing STATUS never re-enable reports. Valid data returning
allows recovery, without clearing any hard latch or changing a firmware deadline.
This is local communication resynchronization, not a distributed motor grant.

**Hard behavior retained:** FIFO/buffer/capacity, queue limit, unknown event,
driver read/query/flush or TX failure, existing20ms service guard, valid-CRC
schema/internal and RF ownership/integrity faults. Existing Bridge or STM32 hard
faults never auto-clear. An old STM32 latch may still require a real K0 after fresh
released-source proof, VM OFF only. STOP/timeouts, source sample40ms/beacon120ms,
liveness200ms/deadline160ms, RF50ms, Monitor440ms,4s run bound, PWM/PI/pins and
independent cutoff are unchanged. Bridge cannot directly cut STM32 outputs:
remote STOP delivery/STM32 handling and the timeout fallback retain that role.
No new claim of physical STOP latency or motor stopping behavior.

UART0 retains `FIRST_FAULT reason=...` for hard faults and adds `UART_RECOVERY`
and `UART_RESYNC` cues for line recovery. No wire or STM32 snapshot change:
wire3, schema0xB2000003/88 words/352 bytes.

## Verification

| Evidence | Result |
|---|---|
| Actual Bridge app,35 scenarios × normal and ASan/UBSan/float-cast-overflow |70 executions /163556 checks PASS |
| Actual Bridge connected to real ICR Hand/STM32 core in host fixture |Running→line error→priority STOP/revoke, held no-restart, release/Neutral/new press→new START; repeated/persistent errors, missing STATUS, old-session packets and lost-STOP timeout fallback PASS |
| Error classification and discard |FRAME/PARITY/BREAK/DATA_BREAK, poisoned UART bytes/pending movement, delayed STOP, stale STATUS/beacon, no release, first/second flush failure, FIFO behind line error, pre-existing hard fault/immutable first reason PASS |
| Existing unchanged STM32 output-gate tests: CRC/timeout/peer/Monitor |8 normal/sanitizer executions PASS; existing host binaries, no target rebuild |
| Existing flash helper + powered helper focused Python tests |54 +68 =122 PASS, all hardware subprocesses mocked |
| Local combined artifacts/provenance and recorded preflight |PASS, device-free; live new-Bridge hardware baseline still mandatory |

Initial fixture failures are preserved: continuous STOP correctly preempts HELLO;
lost-STOP resync needs a later fresh operator cycle after source expiry. Successful
final logs and their source hashes identify acceptance; no failed hardware record
has been relabeled. Host timing is simulated, not measured physical timing.

## Build and identities

One isolated Bridge build, sequential `-j1`; RAM/swap/disk checked first, no other
build running. Effective SDK config SHA remains
`b87f6a80545689ebe50b3716e45120f3ab65e586ee31f3d58baa191b99632aab`.
UART2 TX17/RX16,1152008N1, RF peer/channel and all other config values retained.
No C compiler warning; the known SDK BT Kconfig `visible if` warning is preserved.

| Application | Bytes | SHA256 |
|---|---:|---|
| New Bridge |757728 |`212efe88651f4ea6b468b1fbdcd88676f0177d934d2659465dc125aa358cd7c2` |
| Retained Hand Mount V2 |770784 |`de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761` |
| Retained STM32 powered |34156 |`849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff` |
| Retained STM32 VM-OFF |33984 |`1cb0ccaf792c4ee4208e58b04e4a858d42d173be9fdf0001e39725b74bb98e24` |

New [combined manifest](evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json)
retains exact Hand and both STM32 records from the Hand Mount V2 parent, including
all artifacts/configs/addresses.667 protected Hand/STM32/common/ESP-component source
hashes are unchanged. Only Bridge was compiled; all prior images/evidence retained.
Bridge bootloader25984 and partition3072 full hashes/offsets are in the manifest.

## Tooling and next action

No new helper. Existing `b2_policy_retest.py --flash-bridge-only` requires explicit
manifest/proven retained peers, exact Bridge MAC, existing offsets and full
bootloader/partition/app SHA256 readbacks, with bounded low-baud32KiB chunks.
Any failure stops/preserves evidence without touching Hand/STM32.

Existing powered helper accepts the parent Hand4/4 and STM32 baseline history
**only after exact retained Hand/STM32 equality and parent hash checks**. Physical
preflight flags/measurements are not altered. It still requires new live READY/
source proof inside the current capture; old baseline is not new-Bridge acceptance.

**Exactly one next operator action:** VM physically OFF, flash/verify/readback
Bridge only using the [retest runbook](B_LITE_BRIDGE_UART_RECOVERY_RETEST_RUNBOOK.md).
Then one conditional live VM-OFF recovery→VM ON→bounded FORWARD capture, no Hand
mapping retest, extra baseline, reset loop or firmware change during testing.
If a hard fault/no source or VM-switch soft interruption persists, cut VM/stop;
this correction does not claim to fix service-gap, RF integrity or electrical
causes. Do not repeat old idle boot/power sequences or bypass LINK_FAULT.

Full B2/active STOP/loss/reset/powered safety and MOTOR-STARTUP-01 remain OPEN.
[Raw software/build/test/checkpoint evidence](evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/).
