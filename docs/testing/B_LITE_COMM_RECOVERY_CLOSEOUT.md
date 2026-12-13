# B-Lite communication recovery policy — 12/12/2026

**Implemented / Host-tested / STM32 Target-built; new policy NOT flashed/hardware-verified.**
Hand/Bridge retained at exact already-verified identities. Branch develop; no board
access/reset/flash, powered test, commit/push or evidence deletion. Old diagnostics
remain closed. [New manifest](evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json),
[short active runbook](B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md).

## Confirmed evidence and actual discrepancy

[Offline verifier](evidence/B_LITE/software_20261212_02_comm_recovery/reproduction/verify_evidence.py)
checks all3 flash/MAC/full readbacks, manifest/file/CLI hashes, and all838 frozen
snapshots against the original full88-word CLI dumps. [Results](evidence/B_LITE/software_20261212_02_comm_recovery/hardware_verification.json):

| Saved case | Independently verified result |
|---|---|
| `baseline_t2dyqbgo` | 692 samples/90470ms; RX+263360; UART/parser/overflow deltas0; one recovery; continuously sampled READY76557ms; no START/generation; sampled safe outputs PASS |
| `forward_ds28mi7p` | 36 samples/4729ms; RX+13769; deltas0; TRANSPORT2 already latched; no gesture/START. Seven parser errors accrued in the unsampled interval after baseline. FORWARD NOT EXERCISED |
| `baseline_l3qxp6mw/capture_f8przi3f` | 110 samples/14603ms; RX+42532; UART/parser/overflow/comm counters unchanged; starts/generation0. Recovery count2 at cue, then3 after actual K0; longest READY0ms |

Last case: index107 tick989414 has TRANSPORT2/recoveries2. Index108 tick989559 has
**OK0/IDLE/recoveries3/session+1**, followed by index109 tick989679 with
**LINK_TIMEOUT1/session+1**, not TRANSPORT2. Latest parse_reason2/ms970911 did not
change. Positive enum magnitudes:1COBS,2LENGTH,3CRC,4PARTIAL,5CAPACITY,6SCHEMA,7INTERNAL.
The latest parser field is historical, not a first transport-fault origin.

After K0, saved receive989515 and beacon989436 survive unchanged through the final
timeout. Beacon expiry is **989596** (=989436+160), between the last two snapshots;
receive expiry989715 (=989515+200) is later than the final snapshot. In the old
source, successful current-session resync would clear the hold, and a subsequent
fault would save the newer proof. The unchanged proof therefore identifies the
**inherited beacon deadline after K0, before fresh-session resync** as this latch
path. Exact trip tick is unsampled. Final seq2/RX progress reflects continued source
service after the latch; it does not mean the previous deadline was fresh.

The helper correctly detected a new latch0→1 but called both1/2 “New hard
communication fault”, without distinguishing timeout/recovery from parser cause.
Zero error-counter deltas are consistent with a timestamp expiry. It was not a
fabricated parser increment or failure of K0. Its old3s recovery window also caused
the separate FORWARD precondition failure when the operator did not act in time.

**Remaining uncertainty:** the earlier recurrent TRANSPORT2 origin is not uniquely
recorded. Its latch preceded the new partial/length history; comm_soft/hard did not
increase. Old source paths without those counter increments included service/queue
age, LINK_FAULT, UART re-arm and TX submission failures. UART/overflow counters
exclude new recorded callbacks/overflow in these captures, not every driver path
in the unsampled intervals. No particular physical cause is claimed fixed; no
additional capture/investigation cycle is proposed here.

## Exact implementation

| Source | Targeted change |
|---|---|
| `firmware/common/icr/icr_lite.c:39` | `icr_comm_interrupt`: one recoverable incident entry/revocation; source expiry uses this path; fresh-source resync clears only communication hold |
| `firmware/common/icr/icr_lite.c:31` | `icr_fault` remains hard-latched; count every new TRANSPORT entry, including non-parser callers; never downgrade an existing fault |
| `firmware/common/icr/icr.h:65` | One Lite-only incident bool and API; no new FSM/wire field or Hand/Bridge ABI change |
| `firmware/stm32_controller/ICR/Src/icr_stm32.c:18` | Classify pending UART errors; output commit guard revokes before accepting a recoverable error as repaired |
| `firmware/stm32_controller/ICR/Src/icr_stm32.c:140` | Preserve IRQ mask/abort/SR→DR/discard/re-arm order. One failed repair hard-latches and stops automatic retrying |
| `firmware/stm32_controller/ICR/Src/icr_stm32.c:175` | Stale service/queued bytes discard input/revoke instead of an availability latch; capacity/integrity remain hard |
| `tools/b2_policy_retest.py` | Fault-name/delta record, no parser-origin assumption, no planned-action exemption for a new true hard fault; CLI recovery window15s; one102s baseline/four-direction case |
| Lite/B2/helper tests | Updated expiry expectation only for Lite; actual UART/output gate and driver-failure tests; legacy behavior remains checked |

### Recoverable versus hard

COBS/length/CRC/partial, actual source expiry, peer reconnect and stale service data
reject/STOP/revoke immediately. Persistent silence/garbage cannot hold authority or
extend source deadlines. Repeated errors before validated resync count once; no
session churn. If STOP/reboot/K0 already retired an unused session, its expiry does
not retire that session again. Otherwise an incident retires existing intent once.

Fresh current-session/boot-ID/increasing-sequence/schema-valid source within the
unchanged sample40ms/beacon120ms bounds restores **communication**, including INVALID
reports; it cannot restore motion. Released VALID Neutral then new press is required.
Held input and old session/intent/duplicates/delayed frames cannot restart. INVALID
while RUNNING still revokes. Receive200ms/beacon160ms, queue20ms and RF50ms unchanged.

Known STM32 **PE/NE/FE/ORE only** may recover after successful bounded abort→SR/DR→
discard→re-arm. No source admission until repair succeeds. Initialization/re-arm
failure, unknown/DMA flags, overflow/capacity, schema/version/internal, serious driver
failure, LINK_FAULT and existing motor/encoder/PI/Monitor faults remain hard. Abort/
re-arm failure stops retrying; UART RX cannot recover automatically until explicit
repair/reset. Status servicing continues. Bridge unclassified driver/queue errors
and native RF ownership/missing-callback lock are not downgraded.

Any existing hard fault stays latched; K0 still requires repaired transport, fresh
released VALID Neutral and unchanged backend stationary/recovery prerequisites.
No automatic hard-fault clear. Startup protection440ms, PWM cap, pins, clocks, baud,
gains, encoder mapping, Motion/PI/Monitor/output gate and immutable first downstream
fault record remain unchanged. Wire3 and snapshotv3/88words/352bytes unchanged.

Counters: `comm_soft`=new recoverable incidents; `comm_resyncs`=fresh proof after
context hold (also normal STOP/K0); `comm_hard`=new TRANSPORT latches from any caller.
They do not count every repeated bad byte. UART/parser counters remain cumulative;
delta interpretation is mandatory. Last parser reason/time never substitutes for
first transport-cause evidence.

## Host and target results

[Host stage](evidence/B_LITE/software_20261212_02_comm_recovery/tests/verification.json)
PASS normal+ASan/UBSan/float-cast: Lite13cases/5328checks per mode; actual Hand3 and
Bridge7 scenarios; actual B2 gate14cases×2profiles per mode (56 executions), including
CRC physical inhibit, overflow hard latch, source timeout/no restart, successful UART
repair, abort/re-arm/unknown error failures, stale service, reset and Monitor440ms.
Backend13cases/2764checks per mode; relevant legacy ICR/Policy C/Hand/Bridge/B2 suites
PASS. No historical broad campaign. Early fixture/old-expectation failures retained;
final source maps and successful logs determine acceptance.

[SR/DR model](evidence/B_LITE/software_20261212_02_comm_recovery/srdr/attempt_01/verification.json)
normal+san PASS for old, legacy-corrected and new Lite repair. Old10000 callback storm
reproduced; retained SR/DR clear gives10000 quiet no-input IRQs, clean RX resumes,
erroneous/queued/partial bytes discarded,1000 recurring line errors remain safely
handled. Abort/re-arm failure each makes only one repair attempt;100 further calls
do not retry. Unknown/DMA remains hard. Actual runtime/gate is tested separately;
register side effects are a host model, not new physical UART proof.

[Tooling](evidence/B_LITE/software_20261212_02_comm_recovery/host/tooling_02.json):
32 tests PASS, including exact saved0→1 transition replay, unchanged counters,
15s window, independent four-direction cues and genuine hard-fault stop after an
intentional action. Mocked subprocesses only; capture completion is never acceptance.

STM32 VM-OFF/powered serial-j1 builds PASS, compiler warnings0. Snapshot fields/
addresses come from new ELFs. Hand/Bridge **not rebuilt/reflashed**: source/ABI/codec/
config/function comparison and actual linked ELF symbols show all changed central
functions absent from their executable dependency path; actual apps were recompiled
and tested on host. [Retention proof](evidence/B_LITE/software_20261212_02_comm_recovery/retained_esp.json).

| Firmware | BIN bytes | SHA256 |
|---|---:|---|
| New STM32 VM-OFF | 33984 | `1cb0ccaf792c4ee4208e58b04e4a858d42d173be9fdf0001e39725b74bb98e24` |
| New STM32 powered, gated | 34156 | `849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff` |
| Retained Hand | 770720 | `b04278a54e459292fd43db208666a31c1be42776719051ec61e77c1645050acf` |
| Retained Bridge | 756784 | `fe7c2e0c7502f3dd58376ce8e0d28e28de9799e3bfcd4c8125235c3020a1a50a` |

New [manifest](evidence/B_LITE/software_20261212_02_comm_recovery/final_manifest.json)
SHA256 `5ce2f506a60b07e64588c3141d52449981c8e5a57ae5dff1893dfd662a8e6ddd`.
It records build configurations/artifact hashes, retained ESP identities/evidence,
source/test inputs, policy and unchanged schema. No prior candidate replaced.

## Limits and next operator phase

Old B-Lite communication/READY baseline is observed PASS in one90s window; four
directions in those sessions were NOT EXERCISED. New policy has no hardware runtime
acceptance yet. Physical communication cause, full B2/independent STOP/active reset/
loss gates and powered acceptance remain OPEN/BLOCKED. MOTOR-STARTUP-01 OPEN.
Startup preemption is PARTIAL, never fabricated STOP/reset safety coverage. A practical
real-feedback arrangement is still needed for sustained active loss/reset tests.

Historical evidence/candidates/uncommitted source preserved at original paths;
targeted ignore retained. New session has before snapshots, preservation hashes,
failed/final logs, manifest and final check. No source discard, archive move,
untracking, OS/swap changes, staging/commit/push. No simultaneous heavy suites/builds.
Exactly one next phase: [operator STM32-only VM-OFF retest](B_LITE_COMM_RECOVERY_RETEST_RUNBOOK.md),
starting with its device-free exact-manifest verification, then flash/readback and
the combined102s baseline/four-direction sequence. No new diagnostic campaign.

Git/evidence final inventory: 329 status entries before this task →354 after implementation/evidence records (18 tracked modified +336 untracked), staged0;9372 tracked paths unchanged. All35305 prior evidence files verified byte-identical, none missing. [Inventory](evidence/B_LITE/software_20261212_02_comm_recovery/hygiene_final.json). Counts include pre-existing changes and operator evidence; no file cleanup/deletion was performed.
