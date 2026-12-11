# M3.3B deterministic host integration

## Demo_Comm D2 — simplified inhibited communication runtime

Implemented on `feature/demo-runtime`. D2 reuses M1/M2, Runtime Foundation,
UART HAL/transport, TX generations and atomic commit. No ESP32, protocol, motor,
clock, pins, IRQ priority or .ioc changes. No board access/flash/reset occurred.

### Files in this continuation

| File (relative to firmware/stm32_controller) | Purpose |
| --- | --- |
| `Core/Inc/runtime_profile.h` (new) | Default demo0, validate profile; reject demo+diagnostic/profiling combination |
| `Core/Inc/demo_runtime.h`, `Core/Src/demo_runtime.c` (new) | Main-only Runtime → UART → Runtime facade |
| `Core/Inc/grant_link.h`, `Core/Src/grant_link.c` | Compile separate gl_demo_poll; share existing offer body/helpers, preserve advanced path |
| `Core/Inc/stm32_app.h`, `Core/Src/stm32_app.c` | Bind Demo worker and its mid-worker Safety service, no APP_PUBLISH admission |
| `Core/Inc/stm32_runtime.h`, `Core/Src/stm32_runtime.c` | Keep clock/RNG/deadline startup; compile out WB binding/table; Demo build tag and due-Safety gate retry |
| `Core/Src/stm32_uart2.c` | Check explicit BOUNDED policy after init; skip diagnostic ADMIN/continuation in Demo |
| `Core/Src/main.c` | USER CODE profile selection, preserve PA5; original CRLF preserved |
| `.cproject` | Independent Demo_Comm configuration/output; original configurations unchanged |
| `.settings/language.settings.xml` | CubeIDE automatically added Demo_Comm language-provider entry after config appeared; retained, old entries unchanged |

New host files: `tests/demo_runtime/Makefile`, `test_demo.c`,
`fake_hal/stm32f4xx_hal.h`, `check_profile.py`. This README is updated.
Other pre-existing dirty/untracked files are preserved. Total18 files in this
continuation, including the IDE-generated metadata entry above.

### Execution and invariants

`main → demo_runtime_step → Runtime/Safety → stm32_uart2_step → gl_demo_poll`:

1. Drain bounded TX events and reconcile current transport health.
2. Process one D1 slice (at most8 bytes, one nonempty closing candidate).
3. Reconcile recovery/terminal TX even when RX yields; retire physical backlog
   only with the existing certified/fresh clean observation.
4. Call Runtime Foundation after the callback borrow ends, before prepare.
5. Take fresh health/cut, enforce unchanged10ms physical backlog policy.
6. Only with DONE and a currently clean stream: prepare → atomic gate → finish
   or abort, without a yield/checkpoint inside the transaction.
7. Offer a grant only after fresh health and the unchanged M2 cadence/TTL rules.

No loop retries within the worker; main can run repeated slices within one HAL
millisecond. Safety nominal4/max5ms, RNG validation, critical fault latches,
epoch invalidation, STOP precedence, TTL80ms, freshness200ms and motor inhibit
remain. Demo commit gate also returns RETRY if periodic Safety is already due;
main services it after abort. No trial bank/raw pointer persists across a yield.
The count cap and observed target build do not prove ARM WCET or5ms schedulability.

There is no Work Budget table/binding/admission/starvation or CLOSE/POST
continuation in the Demo execution path. Shared UT retains nullable work-hook
checks; with empty hooks these are the existing no-engine fallback, not a fake
always-ALLOW budget shim. gl_demo_poll rejects a misbinding with hooks installed.
The actual Demo ELF has no wb_begin/wb_end/gl_poll/continuation/profiler symbols.
`g_stm32_work_status` may be garbage-collected from the target; its absence is
expected. Do not use it as the Demo hardware-observation interface.

### Actual verification, source/host/target only

```sh
make -C tests/demo_runtime test sanitize
for suite in protocol control stm32_app usart2 runtime grant_link rx_commit slicing rx_trace uart_profile bridge hand espnow prefault; do
    make -C tests/$suite test sanitize || exit 1
done
```

Demo18 scenarios PASS normally and ASan/UBSan,13941 checks per run. Includes
HELLO/PROBE/REPORT, same-batch duplicates, old grants, both STOP orders, partial
RX, malformed CRC/COBS, FE/ORE, overflow, persistent backlog, recovery, bridge
reset, unbound Hand restart, silence, deadline/clock/RNG failure, IRQ before
closure, refused reinit, TX timeout/stale TC and cadence4/due/pending-tick gating.
Tests link real platform Runtime,
UART binding, M1/M2 and atomic gate with fake HAL, without work_budget/profilers.
Profile validation and forbidden-symbol check PASS. All14 existing suites PASS
normal+ASan/UBSan. Logs: `/tmp/demo_d2_test_final.log`, `/tmp/demo_d2_<suite>.log`.

Important limits of these cases: GUARD+TRANSPORT remain asserted. Ordinary
REPORTs can be staged then discarded rather than consumed; duplicate rejection
is demonstrated within the same RX batch. Positive MOVING199/200ms timeout and
bound-source reset behavior remain covered by the unchanged M2 regression suite,
not by authorizing movement in this platform fixture. Silent UART disconnect
has no electrical detection event; unarmed PROBE may continue while old grants
expire. A previously unbound Hand ID cannot identify a reset. Bridge boot-ID
change and actual transport error/recovery revoke the old epoch/session.
No new timeout/reset policy was invented to make those tests pass.

Installed CubeIDE2.2.0/toolchain14.3.rel1 was found and used to build an isolated
copy of current source under `/tmp/demo_d2_target/firmware/`, workspace under
`/tmp/demo_d2_target/workspace`. Both actual ARM builds succeeded:

| Configuration | Errors/warnings | text/data/bss bytes |
| --- | --- | --- |
| Demo_Comm | 0/0 | 29360 /16 /9368 |
| Profile_Os | 0/0 | See `/tmp/demo_d2_advanced_target.log` |

Demo ELF: `/tmp/demo_d2_target/firmware/stm32_controller/Demo_Comm/STM32_GPIO_Register_Demo_Comm.elf`.
SHA256: `0f1659459f2f75f45cb8354d151aa94578a424e086fbf17a06d0c9355fc24752`.
nm verified Demo/M1/M2/atomic symbols and absence of WB/continuation/profilers.
Compiler `.su` reports gl_demo_poll240, rc_prepare112, rc_commit72 bytes per
function; these are static frames, NOT total call-chain stack or runtime watermark.
Pre-existing .cproject configuration blocks and clock/peripheral function bodies
were compared against pre-D2 copies and remained identical. Whitespace check
uses `git -c core.whitespace=cr-at-eol diff --check` for Cube-generated CRLF.

Actual headless build command (executed against the isolated copy, no hardware):

```sh
/opt/st/stm32cubeide_2.2.0/headless-build.sh \
  -data /tmp/demo_d2_target/workspace \
  -import /tmp/demo_d2_target/firmware/stm32_controller \
  -build STM32_GPIO_Register/Demo_Comm -no-indexer \
  -vmargs -Duser.home=/tmp/demo_d2_target/java_home
```

### CubeIDE build and D3 board checklist (user executed)

Refresh the existing STM32_GPIO_Register project. Select
Project → Build Configurations → Set Active → Demo_Comm, then Build Project.
Check all C compile commands contain STM32_DEMO_RUNTIME=1, runtime mode0,
UART_PROFILE=0, PREFAULT_TRACE=0, RX_BACKLOG_TRACE=0 and -Os. Output must be
`Demo_Comm/STM32_GPIO_Register_Demo_Comm.elf`, not Profile_Os. Use a new/debug
configuration pointing to that exact ELF; do not reuse the old ELF accidentally.
The .ioc, linker/startup and verified board peripheral configuration are retained.

Only during separately authorized D3: keep motor/driver disconnected, use the
existing GPIO17→PA3, PA2→GPIO16 and common GND. Confirm build tag
`M4.2C_DEMO_COMM_D2_INHIBITED_V1`, valid RNG/epoch and safe outputs. Run three
boards30s, then60s and10min without intermediate halt/live watch polling. After
Suspend, record same-boot snapshots from STM32/Bridge/Hand:

```text
g_stm32_runtime_status.build_tag
g_stm32_runtime_status.runtime
g_stm32_runtime_status.scheduler.service
g_stm32_grant_status
g_stm32_grant_cancel_status->count
g_usart2_status.native_counters
g_usart2_status.native_slice
g_stm32_app_status
```

Require continuing HELLO/GRANT/TC/REPORT/STOP and Bridge/Hand RF counters,
max_bytes<=8, no nominal overflow/recovery storm or timing faults. GUARD/TRANSPORT
and FAULT_LATCHED, motor inhibited1/enabled0 and zero setpoints are expected.
PROBE communication is the acceptance target, not ARM/RUN motion. Test user
STOP, individual board reset and disconnect/reconnect; no automatic motion.
Debugger fault-injection/loopback commands are not serviced in Demo mode.

D3 still must verify signal quality/FE/ORE, RX throughput and deadlines on the
physical board. Build/host PASS does not settle previous electrical/RX instability.
No motor, encoder, obstacle, independent-wheel, IMU or voice feature is added.

## Demo Runtime D1 — explicit UART RX policy

D1 only; no Demo_Comm scheduler or target build. Two transport source files:
`Core/Inc/uart_transport.h`, `Core/Src/uart_transport.c` under
`firmware/stm32_controller/`. Tests extended in
`tests/usart2/test_uart_transport.c` and `tests/grant_link/test_grant_link.c`.
This README is the fifth changed file in this continuation; other working-tree
changes predate D1 and are preserved.

| RX policy | Work hooks | Behavior |
| --- | --- | --- |
| `UT_RX_COMPAT` (ut_init default) | absent | Existing diagnostic/legacy caller budget, capped128 |
| `UT_RX_COMPAT` | installed | Existing advanced behavior: cap8, one nonempty closing candidate |
| `UT_RX_BOUNDED` | absent or installed | Cap8, one nonempty closing candidate; independent of admission |

Caller budgets below8 (including0) still apply. Both valid and rejected closing
candidates end a bounded slice. Existing fresh-clock sampling, ingress timestamps,
borrowed callback lifetime, final cut, TX event service, timeout, recovery and
generation ownership are unchanged. Hooks still enforce DEFER/FAULT when present;
explicit slicing never overrides admission. Removing hooks does not change an
explicit BOUNDED selection. No fake always-ALLOW Work Budget is required.

Future D2 startup, after `ut_init` and before polling:

```c
ut_result_t configured = ut_set_rx_policy(&transport, UT_RX_BOUNDED);
/* On configured != UT_OK, keep safe and reject startup. Do not install WB hooks. */
```

`ut_set_rx_policy` is main-only startup configuration, validates pointer/enum and
leaves state unchanged on invalid arguments; its startup ordering is a caller
contract. `ut_init` resets the policy to COMPAT. Do not call the setter before
ut_init or use it to switch policy while a parser callback/poll is running.
One enum is appended to the transport context; rebuild all dependent objects
before a future target test. No wire or debugger status schema is changed.

Verification commands (host only):

```sh
make -C tests/usart2 test sanitize
make -C tests/grant_link test sanitize
for suite in protocol control stm32_app runtime rx_commit slicing rx_trace uart_profile bridge hand espnow prefault; do
    make -C tests/$suite test sanitize || exit 1
done
```

The original17 transport test output before adding D1 cases matches the
post-patch prefix exactly (`/tmp/d1_transport_before.log`,
`/tmp/d1_transport_after.log`). New cases cover the selection matrix, budget0/3,
half hooks/invalid arguments, R2 raw callback equality vs advanced slices, HAL
timestamp wrap, valid/rejected closing candidates, CRC/COBS/truncation/schema,
continuous malformed traffic, FE/ORE/overflow, TX terminal/stale TC and generation.
The GL test compares explicit BOUNDED/no hooks against advanced slices through
real M1/M2, including STOP/REPORT both orders, TX/TC, recovery and TIMEBASE.
Session regression logs use `/tmp/demo_d1_<suite>.log`.

Actual final results: all14 host suites above PASS normally and with ASan/UBSan.
Transport:23 tests,27867 checks; Grant Link:31 tests,97128 checks. Existing
GL_POST/CLOSE scheduling:25 tests PASS in both RX trace modes. Pre-fault trace
ON/OFF output comparison and sanitizer fixtures PASS. `git diff --check` PASS.
No STM32 target compiler/build, flash, board reset or hardware test was run.

Count bounds are not WCET or a scheduler. D2 must arrange timely repeated calls,
Safety servicing, and fresh commit validation. D1 does not fix RX_BACKLOG,
WB_STARVATION or electrical FE, and makes no STM32 hardware-PASS claim.

## M4.2C POST13 scheduling correction V1 — 29/11/2026

This continuation changes only scheduling opportunities, not Work Budget policy.
No STM32 target build, flash, board reset or hardware validation was performed.
Preserve the existing CLOSE V2, recovery-storm patch, UART slicing and motor inhibit.

### Regression before production edits

New `tests/usart2/test_post_continuation.c` compiles the actual UART binding with
the existing fake HAL, actual GL/M2/atomic gate, and real `wb_begin/wb_end`.
No batch/blocked/continuation flags are forced. A valid HELLO is received through
HAL callbacks and processed in 8-byte slices. Injected cycle costs model work;
they are deterministic inputs, not ARM timing or WCET claims.

Closing delimiter starts at Safety age20000; its engineering cost24000 plus
TAIL4000 reaches48000. POST reservation17000 cannot fit the remaining16000;
POST waits from HAL3ms. The activity variant then receives another valid HELLO
through multiple slices; its final POST again defers, without refreshing origin3.
Later Safety releases provide an idle/healthy entry at age44500 (remaining19500).
POST fits there, but legal ADMIN cost3000 leaves16500. Before patch, POST is
attempted after ADMIN, repeatedly defers and STARVATION is detected at14ms.

Pre-patch actual output, both `gap` and `activity`, exit1:

```text
TRACE POST opportunity activity=0 completed=0 faults=1 phase=13 reason=6 since=3 at=14 admin_delta=3
TRACE POST opportunity activity=1 completed=0 faults=1 phase=13 reason=6 since=3 at=14 admin_delta=2
FAIL: faults==0 && budget_status.phase[WB_GL_POST].completed==1
```

Final log: `/tmp/m42c_post_v1_before_final.log`; pre-patch runner:
`/tmp/m42c_post_v1_before_runner_final`. Safety checkpoints remain at4ms spacing
in both models. Production source snapshots before this task's
patch are `/tmp/m42c_post_before_{grant_link,stm32_app}.c` (session-local).
An isolated new `--post-intent` GL case also fails on that saved GL source because
PRE DEFER loses the hint; log `/tmp/m42c_post_intent_before.log`. No working-tree
revert was used for the comparison.

Post-patch output:

```text
TRACE POST opportunity activity=0 completed=1 faults=0 phase=0 reason=0 since=3 at=0 admin_delta=0
TRACE POST opportunity activity=1 completed=1 faults=0 phase=0 reason=0 since=3 at=0 admin_delta=0
```

Here at=0 is an unset first_fault timestamp, not a completion timestamp. CLOSE
still DEFERs in the short remaining window and commits only on the next fresh
release. The test asserts no replayed POST and no ADMIN before that CLOSE retry.
The separate starvation case keeps peripheral pending during early opportunities,
clears it only during late UT TAIL, and still requires STARVATION/epoch0/inhibit.

### Minimal source changes and lifecycle

- `Core/Src/stm32_app.c::stm32_app_runtime_uart_continue`: existing pre-ADMIN
  continuation accepts pending closure POST (`post_pending && (batch_open ||
  blocked)`) as well as pending CLOSE, only when `ut_idle()` is currently true.
  Maintenance POST does not receive this new priority.
- `Core/Src/grant_link.c::gl_poll`: retain closure POST intention across non-idle
  transport, PRE DEFER and UT YIELD. Mandatory transport still runs first on
  dirty/active/error state. CLOSE retains its existing precedence inside GL.
- `grant_link.c::health`: clear the old POST hint on certified recovery or
  generation mismatch; do not clear or refresh Work Budget phase13 waiting.
- Successful CLOSE clears both hints. POST ALLOW consumes its hint as before.
  No raw pointer, RX cut or prepared bank survives a yield. Fresh POST health
  and the unchanged atomic gate remain authoritative after an intervening IRQ.
- `Core/Inc/stm32_app.h`: update helper contract comment.

Test files changed: new UART fixture above, `tests/usart2/Makefile`, and
`tests/grant_link/test_post_schedule.c`. The two older assertions expecting
intent loss on non-idle STOP/peripheral pending now expect retention; their
transport progress, STOP/permission, and no-stale-commit assertions remain.
This README is the seventh changed file in this continuation. Unrelated existing
working-tree modifications are preserved.

### Verification commands

```sh
make -C tests/usart2 post-test post-sanitize
tests/grant_link/build/test_post_schedule --post-intent
for suite in protocol control stm32_app usart2 runtime grant_link rx_commit slicing rx_trace uart_profile bridge hand espnow prefault; do
    make -C tests/$suite test sanitize || exit 1
done
```

The nine new UART modes are `gap activity irq-idle irq-post stop error generation
epoch starvation`. Normal and ASan/UBSan runs pass. The generation case accelerates
the valid uint32 cursor-wrap boundary, then uses the real ISR increment; it does
not fabricate a Grant token. The GL lifecycle case verifies wait origin survives
PRE DEFER/RX slices and certified recovery, while completed closure clears hints.
Existing CLOSE-priority, atomic IRQ races, TX terminal/timeout/stale callbacks,
STOP and Grant authority tests remain required. Session logs:
`/tmp/m42c_post_v1_<suite>.log`, `/tmp/m42c_post_v1_after.log`,
`/tmp/m42c_post_sanitize.log`.
Final new-scenario normal/sanitizer log: `/tmp/m42c_post_v1_final_new.log`.

Final verification: all14 listed host suites PASS normally and with ASan/UBSan.
New UART scenarios:9 PASS,1471 checks per run. Grant Link core:30 PASS,88982
checks; scheduling:25 PASS,15947 checks with RX trace0 and16808 with RX trace1.
Pre-fault ON/OFF comparison and trace-enabled sanitizer fixtures also PASS.
`git diff --check` PASS. No target compiler or hardware verification was run.

### User-executed Profile_Os hardware checklist

No project configuration was changed by this continuation. Before the future
user build, verify all application objects use `-Os`, runtime mode0,
`STM32_PREFAULT_TRACE=0`, `STM32_RX_BACKLOG_TRACE=0`, `STM32_UART_PROFILE=1`.
The current local Profile_Os configuration may still define pre-fault trace1
from the previous capture; do not accidentally reuse that ELF or mixed objects.
Confirm this patch is included in the user-built ELF; no target-build claim here.

Keep motor disconnected/inhibited and use the established three-board UART/RF
wiring. With identical startup order, run30s without breakpoint, intermediate
Suspend or live expression polling; then Suspend once and save:

```text
g_stm32_work_status.disabled
g_stm32_work_status.first_fault
g_stm32_work_status.phase[13]
g_stm32_work_status.phase[7]
g_stm32_work_status.phase[10]
g_stm32_grant_status
g_stm32_grant_cancel_status->count
g_usart2_status.native_counters
g_usart2_status.native_slice
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.scheduler.service
g_stm32_app_status.motor_output_inhibited
g_stm32_app_status.motor_enabled
g_stm32_app_status.left_setpoint
g_stm32_app_status.right_setpoint
```

Expected trial criteria: POST/CLOSE progress, no Work fault/disabled, no Safety
deadline fault; motor remains inhibited with zero outputs. Bridge RX/PROBE and
RF forwarding should progress across two observations; Hand remains safe/locked
under the existing integration guard. Record actual logs, do not infer a Bridge
reception from STM32 TX completion alone. After the stable run, user-performed
Bridge reset/disconnect testing must retain STOP/timeout/fault behavior and must
not restore motion. If fault remains, retain first phase/reason/deferred origin
and distinguish it from RX_BACKLOG/CANCEL recovery counters.

This provides an earlier opportunity, not a bound on dispatch latency. Sustained
RX/TX/peripheral activity can still deny idle windows; admission and starvation
remain fail-closed. RX_BACKLOG instability, actual ARM timing, and end-to-end
three-board reliability remain unverified for this patch. No quota/timeout was
increased and no hard-real-time or hardware-PASS claim is made.

## M4.2C optional pre-fault trace — 29/11/2026

Source/host verification only. No STM32 target build, flash or hardware test was
performed in this task. CLOSE V2 and all existing policies remain unchanged.
The trace is default OFF (`STM32_PREFAULT_TRACE=0`). It does not fix starvation.

### Files and capture boundaries

New files: `Core/Inc/prefault_trace.h`, `Core/Src/prefault_trace.c` under
`firmware/stm32_controller/`, and `tests/prefault/{Makefile,test_trace.c,test_off.c,bench_cost.c}`.
Modified production files in this continuation:

- `stm32_runtime.c`: initialize once before Runtime time anchors; cache the
  pending SysTick observation already used by admission.
- `runtime_foundation.c`: record completed Safety service using existing clocks.
- `stm32_uart2.c`: worker entry, with native transport fields only.
- `grant_link.c`: early CLOSE attempt/skip, CLOSE try/completion/retry,
  invalidation and CANCEL. Reuse existing cuts, never request an extra cut.
- `uart_transport.c`: DONE/YIELD/FAULT exits and recovery entry/exit, outside locks.
- `work_budget.c`: CLOSE admission and other blocking DEFER observations;
  freeze before the first fault callback can change Runtime/Safety state.

Test fixture changes: `tests/grant_link/test_post_schedule.c` initializes the
optional trace with model clocks. This README records verification/instructions.
Other pre-existing working-tree changes are outside this continuation.

### Storage and interpretation

Exactly 16 records, indexed by `at_ms % 16`, with explicit HAL millisecond tags.
One record is 152 bytes; `sizeof(pft_status_t)` is **2496 bytes**. Private state
adds port pointers, three bools and one uint32 (about 20 bytes on a 32-bit ABI,
alignment to be confirmed by a future target map). No stack record array.
Host `gcc -Os` object: text 2291, data 0, BSS 2527 bytes. These are x86 object
figures, not ARM ELF/flash sizes; target flash estimate is a few KiB plus callsites.
OFF object has zero `.text`, `.data`, `.bss` and no trace symbols; GNU `size`
counts its 32-byte ELF property note as text. OFF macros do not evaluate arguments.

For a frozen trace, accept a slot only when `valid != 0` and
`(uint32_t)(freeze_ms - at_ms) < 16`. Old valid slots outside the window must be
ignored. Missing milliseconds stay missing; do not fill/interpolate them.
The window includes fault millisecond and up to 15 preceding milliseconds.
Unsigned HAL/DWT wrap is handled. Backward timestamps beyond the modulo half-range
are dropped and counted in `regressions`. Same-ms events are coalesced, with no
inferred ordering between event bits. Saturating uint16 counters increment
`saturated` when another observation cannot be represented.

| Fields | Meaning |
| --- | --- |
| `at_ms`, `first_cycles`, `last_cycles` | Tag and first/last observed DWT timestamps in bin |
| `events`, `samples`, `coalesced` | Event OR mask and observation counts |
| `state_ms`, `flags`, `flags_seen` | Latest state sample; OR of observed flags |
| `head`, `tail`, `parser_used`, `occupancy_max` | Native RX ring/parser samples and largest stable observed occupancy |
| `tx_state`, `tx_events`, `faults`, `faults_seen` | TX state/event occupancy; latest and ORed active UT fault reasons |
| `first_generation`, `generation`, `first_recoveries`, `recoveries` | First/latest observed ownership in bin |
| `admission_valid`, `age_cycles`, `max_age_cycles`, `required_cycles`, `remaining_cycles`, `min_remaining_cycles` | CLOSE admission or fault timing; unknown until admission_valid |
| `waiting`, `waiting_since_ms` | Work Budget CLOSE waiting state/origin, not Grant Link close_pending |
| `close_allow`, `close_defer`, `close_defer_reasons` | CLOSE decisions and ORed reasons |
| `last_phase`, `last_result`, `blocking_phases`, `defer_reasons` | Latest admission phase/result; ORed blocking phases and timing conditions |
| `service_cycles` | Latest completed Safety service duration, not start-to-start interval |
| `cancel_origins`, `backlog_since_ms` | OR of `1 << GL_CANCEL_*` and latest cancel episode origin |

`required = unit + exit + dispatch + IRQ + sampling`; remaining is nominal period
cycles minus sampled Safety age, clamped at zero. Reason bits: BUDGET=1 (required
>= remaining), DUE=2, pending SYSTICK=4; multiple may apply. They are observations
of admission conditions, not exclusive causes. Non-CLOSE blocker events do not
overwrite CLOSE timing. UINT32_MAX minimum with admission_valid=0 means unknown.

Event bits in header: SAFETY=1, UART=2, EARLY=4, SKIP=8, ALLOW=16, DEFER=32,
DONE=64, YIELD=128, UT_FAULT=256, CLOSE_DONE=512, RETRY=1024, CANCEL=2048,
REC_BEGIN=4096, REC_END=8192, INVALIDATE=16384, FREEZE=32768, CLOSE_TRY=65536.
EARLY/SKIP record the existing continuation choice; state fields help explain a
skip but do not claim an exclusive branch reason or an instantaneous idle check.

Flag bits: INTENT=1, BATCH=2, BLOCKED=4, READY=8, FAULT=16, OFFLINE=32,
RECOVERING=64, PARTIAL=128, DISCARD=256, TX_PENDING=512, RX_PENDING=1024,
UNSTABLE=2048, CUT_VALID=4096, STATE_VALID=8192, GL_VALID=16384.
TX terminal is the native `UT_TX_TERMINAL` enum in `tx_state`. GL bits are known
only after a GL sample in that bin, and retained across later transport samples.
CUT_VALID means an existing caller cut was supplied, not fresh commit authority.
RX_PENDING is the cut's composite pending flag, not a separate RXNE/IRQ reading.
UNSTABLE marks detected head movement or cut/native ownership mismatch. A zero
flag without its validity marker means unknown, not a proven clean state.
Snapshots are observational and never inputs to Grant/Safety/atomic commit.

Writer is main-only; no ISR logging, DR read, printf or extra IRQ masking.
Freeze is one-time before the Work Budget fault callback. The current wrapper
finishes overhead accounting and makes `publish_seq` even; later hooks do nothing.
UART recovery never resets history. Read after Suspend with even publish_seq;
if odd, the CPU stopped mid-write, so do not treat the record as coherent.

### Actual host verification

```sh
make -C tests/prefault test sanitize bench
for suite in protocol control stm32_app usart2 runtime grant_link rx_commit slicing rx_trace uart_profile bridge hand espnow; do
    make -C tests/$suite test sanitize || exit 1
done
```

All 13 existing suites passed normally and with ASan/UBSan. Examples: M1 17 tests,
1344177 checks; M2 25/22132; M3.1 5/150304; Grant Link 30/88960;
atomic RX 27/9746. Logs: `/tmp/m42c_pft_<suite>_regression.log` (session-local).
New trace suite: 7 scenarios, 99 checks; OFF argument-side-effect test PASS.
Five Runtime platform cases and complete POST scheduling fixture plus four
isolated V2 cases produce identical test output ON/OFF. Trace-enabled Runtime
and POST tests also pass ASan/UBSan. This validates model decisions, not identical
physical execution timing. Final log: `/tmp/m42c_pft_final_delivery.log`.

Five Ubuntu benchmark runs, 100000 event hooks each: OFF 37939–48768 ns total;
ON 7239555–9237628 ns total. Host compiler `-O2`; these numbers are NOT ARM DWT
cycles or WCET. Host scheduling produces large individual outliers. Injected
cycle-reader test reports max=5 by construction, only testing accounting logic.

On STM32, `cost_last_cycles`, `cost_max_cycles`, `cost_total_cycles` measure from
the first cycle-reader result to the second and include ISR interference.
They exclude the entry guard/first-reader prologue and accounting/publication
tail after the second read. Thus they are partial hook elapsed costs, not total
CPU overhead or exclusive execution. Existing whole-worker/Safety profiling
remains necessary. New-ms slot initialization and multiple hooks add overhead;
acceptable overhead at 16 MHz has NOT been demonstrated. No WCET guarantee.

### Future Profile_Os build and board procedure (user executed)

No project settings were changed. In existing CubeIDE project, Refresh, select
`Profile_Os`, confirm Core/Src/prefault_trace.c is included. Add globally for all
application translation units `STM32_PREFAULT_TRACE=1`; keep `-Os`,
`STM32_UART_PROFILE=1`, `STM32_UART_DIAGNOSTIC_MODE=0`,
`STM32_RX_BACKLOG_TRACE=0`. Do not use the old Trace_ON configuration. Build and
confirm the new object and g_prefault_trace in the map/ELF. OFF comparison uses
the same source/settings with STM32_PREFAULT_TRACE=0 and no evaluated trace hooks.
Do not mix ON/OFF objects. Target build/ELF consistency remains unverified here.

Use the existing three-board wiring and safe no-motor setup. Capture an OFF run
then ON run with identical startup/reset order and board firmware. No breakpoints,
single stepping, live memory polling or intermediate Suspend during capture.
Run each for 30 seconds or until the known worker failure; Suspend once and save
the following Expressions. Verify motor inhibited and zero setpoints throughout.

```text
g_prefault_trace
g_prefault_trace.records
g_prefault_trace.records[g_prefault_trace.freeze_ms % 16]
g_prefault_trace.frozen
g_prefault_trace.publish_seq
g_prefault_trace.freeze_ms
g_prefault_trace.freeze_phase
g_prefault_trace.freeze_reason
g_prefault_trace.cost_max_cycles
g_prefault_trace.cost_total_cycles
g_prefault_trace.calls
g_prefault_trace.regressions
g_prefault_trace.saturated
g_stm32_work_status.first_fault
g_stm32_work_status.phase[7]
g_stm32_grant_status
g_stm32_grant_cancel_status->first
g_usart2_status.native_counters
g_usart2_status.native_slice
g_stm32_runtime_status
g_stm32_app_status
```

At first Work fault expect frozen=1, even publish_seq and matching freeze
phase/reason/time with first_fault. Inspect timestamp-tagged bins, not array
order. Separate CLOSE waiting from GL intent/batch, ring occupancy from parser
partial, and terminal TX from recovered generation. Missing bins mean missing
observations. If no Work fault occurs, trace stays live; Suspend gives a partial
history and no frozen-window assertion. If ON introduces an earlier/different
deadline/startup fault or materially different behavior, report perturbation and
do not relax any quota/timeout to obtain a capture. RX_BACKLOG/recovery instability
and the actual hardware cause of CLOSE starvation remain unresolved.

## M4.2C CLOSE continuation V2 — 29/11/2026

V1 dưới đây là lịch sử. Người dùng xác nhận V1 target build/flash thành công nhưng
board vẫn STARVATION phase7 tại2745ms, since2728ms. Không có hardware PASS cho V2.

### Reproduction trước khi sửa production source

Đã thêm regression mới trên V1 trước khi sửa `grant_link.c`, chạy từng case bằng
`tests/grant_link/build/test_post_schedule --v2-{rx,pre,tx,delay}`:

```text
rx exit=1   FAIL: close_pending bị mất khi RX mới cần nhiều slices
pre exit=1  FAIL: close_pending bị mất khi GL_PRE DEFER
tx exit=1   FAIL: không commit được sau terminal service khi POST bị defer
delay exit=0 TRACE delayed CLOSE: since=2728 detected=2745 age_cycles=44411 reason=6 disabled=1
```

Log nguyên văn gồm assertion/file/line tại `/tmp/m42c_v2_before.log`; V1 production
source được giữ ở `/tmp/m42c_close_v1_grant_link.c`. Delay là ca fault đúng chính
sách, không phải ca mong đợi liveness PASS. Clock release giả lập2743ms cộng44411
cycles cho observation HAL2745ms; không tuyên bố tái tạo lịch IRQ vật lý của board.

### Patch nhỏ và lifecycle

Chỉ1 production file thay đổi trong lượt V2: `Core/Src/grant_link.c`.
`stm32_app` helper, UART binding, Runtime, Work Budget và M1/M2 giữ source V1.

- `close_pending` không bị clear vì non-idle, PRE DEFER, UT YIELD hoặc repeated
  prefix. RX/TX/error/recovery vẫn được phục vụ trước khi có thể đóng transaction.
- Nếu UT trả DONE và M2 còn batch/blocked, pending CLOSE được thử trước POST lặp
  lại. Final cut UT chỉ là observation bookkeeping; unit CLOSE lấy health/cut mới,
  `rc_prepare()` mới và atomic gate đầy đủ như cũ. Không skip UT vì pending hint
  khi UART active/terminal/events/RX/parser/error còn cần service.
- ALLOW chỉ là cơ hội chạy. Nếu cut đổi hoặc gate RETRY, intent vẫn tồn tại qua
  lượt sau; không giữ trial bank/cut/raw pointer qua yield. Không spin trong worker.
- Intent clear khi commit closure thành công, không còn M2 batch/blocked, recovery
  có chứng nhận flush/session mới, generation mismatch đi vào recovery, hoặc
  Work fault/final elapsed check phát hiện fail-closed cancellation.
- Không có code mới sửa `phase[7].waiting/deferred_at`. Chúng vẫn do wb_begin/end
  quản lý: DEFER đầu ghi mốc, DEFER tiếp không refresh, ALLOW xóa waiting theo
  admission contract cũ; end RECOVERY xóa các wait thuộc stream cũ. Intent có thể
  còn true sau ALLOW nhưng atomic RETRY: đó là nhu cầu closure chưa hoàn tất,
  không phải cached permission hoặc tự sửa starvation timer.
- STOP có thể bỏ ordinary candidates và hạn chế quyền; CLOSE còn cần để kết thúc
  batch mới/restricted. Giữ intent không hồi sinh dữ liệu/epoch cũ.

Quota CLOSE20000, reservation25000, threshold8ms, Safety4/5, motor inhibit không đổi.
`tests/grant_link/test_post_schedule.c` thêm5 cases, cập nhật2 ca V1 từ chỉ kiểm
"hint đã mất" sang kiểm cả stale prevention và eventual liveness/recovery.
File thứ3 thay đổi là README này. Giữ nguyên mọi uncommitted M4.2A/B/V1 khác.

### Verification V2

Lệnh chạy từng suite, kiểm exit status riêng, gồm normal và ASan/UBSan:

```sh
for suite in grant_link usart2 runtime rx_commit slicing rx_trace stm32_app protocol control bridge hand espnow uart_profile; do
    make -C "tests/$suite" test sanitize || break
done
```

Kết quả Grant Link chính:

```text
RESULT: 30 grant-link tests passed, 0 failed, 88960 checks
RESULT: 24 GL_POST scheduling tests passed, 0 failed, 14963 checks (trace=0, synthetic costs, NOT WCET)
RESULT: 24 GL_POST scheduling tests passed, 0 failed, 15755 checks (trace=1, synthetic costs, NOT WCET)
```

Case5 kiểm atomic clock RETRY không để prepared bank tồn tại, rồi commit bằng
prepare/cut mới trong lượt sau. RX/peripheral/IRQ-after-idle cases kiểm không
commit/offer stale rồi hoàn tất sau khi transport sạch. Terminal case kiểm UT
đã chạy/retire state trước CLOSE; POST không lấy mất lượt thử lại. Recovery/STOP/
generation tests, true starvation8ms và delayed detection17ms giữ fail-closed.
Logs `/tmp/m42c_v2_{suite}_final.log`. Các costs/clocks là synthetic, không ARM WCET.
Tất cả13 suites trong vòng lặp trên đã hoàn tất exit0, cả normal và sanitizer;
không còn assertion thất bại hoặc ASan/UBSan error trong lượt verification cuối.

### Hardware checklist cho Profile_Os — người dùng thực hiện sau này

Task V2 không target build, không flash/reset/điều khiển board, không commit/push.
ELF có sẵn của V1 không đại diện V2. Trước khi trial: build lại Profile_Os bằng
CubeIDE với source V2, runtime0, profiler giữ cấu hình hiện tại, RX Trace OFF;
ghi build result/path/hash và đúng ELF được nạp. Không đổi UART/clock/IRQ/quota.

1. Chỉ bench không motor; wiring GPIO17→PA3, PA2→GPIO16, GND chung đã xác minh;
   giữ inhibited1/enabled0/setpoints0. Ghi startup/boot IDs của Bridge và Hand.
2. Phiên sạch, nominal traffic30s liên tục không breakpoint/step; lưu hai ESP32
   logs trước khi bắt đầu. Không clear faults/counters để làm đẹp kết quả.
3. Suspend một lần cuối lượt, kiểm publish_seq chẵn và lưu:
   `g_stm32_work_status` (first_fault, phase7/10, disabled/faults/unschedulable),
   `g_stm32_grant_status` (polls/safety_ticks/HELLO/reports/commit/offers/TC/backlog/
   recovery), `g_stm32_runtime_status.runtime` và `.scheduler.service`,
   `*g_usart2_status.native_counters`, `*g_usart2_status.native_slice`,
   `g_stm32_app_status`. Runtime0 copied UART fields vẫn init-only.
4. Mong đợi CLOSE allowed/completed tiến triển, disabled0/faults0, first_fault
   invalid; GL polls và Bridge UART RX/PROBE tiếp tục tăng. Không fault timing;
   motor luôn safe. DEFER không nhất thiết0. Nếu first_fault phase7/reason6 vẫn
   có thì V2 chưa đạt liveness trong load đó, không gọi Hardware PASS.
5. Ghi độc lập RX_BACKLOG/CANCEL/recovery. Nếu CLOSE không starvation nhưng recovery
   vẫn tăng, chỉ ghi CLOSE trial đạt trong lượt đo; UART stability còn pending.
   So boot IDs/timestamps nếu Bridge counters bị reset; không so snapshot hai
   boot khác nhau để suy packet loss hoặc RF không từng chạy.

Expressions có thể expand trực tiếp (không gọi hàm hoặc ghi RAM):

```c
g_stm32_work_status.first_fault
g_stm32_work_status.phase[7]
g_stm32_work_status.phase[10]
g_stm32_work_status.disabled
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_runtime_status.scheduler.service
g_stm32_grant_status
*g_usart2_status.native_counters
*g_usart2_status.native_slice
*g_stm32_grant_cancel_status
g_stm32_app_status
```

Nếu cần kiểm hint khi Halt và debug symbols cho static variables còn đầy đủ:
`'stm32_app.c'::grant_link.close_pending`, `.post_pending`, `.safety->batch_open`,
`.safety->blocked` (viết lại đầy đủ prefix cho mỗi field); UART native context
`'stm32_uart2.c'::transport` cho head/tail/parser/tx_state/events/generation/fault.
Không đọc DR, không gọi `ut_idle()`/`ut_rx_cut()` từ Expressions.

Không có hard real-time guarantee. Sustained RX có thể không tạo clean cut; pending
SysTick/IRQ và actual unit duration chưa được chứng minh. RX_BACKLOG/D2 vẫn là
blocker riêng, không được reset wait/tăng threshold hoặc giảm quota để che lỗi.

## M4.2C CLOSE continuation — 29/11/2026

Scope: bản sửa scheduler nhỏ cho hardware first fault phase7/reason6. Không
thay Work Budget, quota CLOSE20000/reservation25000, starvation8ms, cadence4/
deadline5, protocol, M2 hoặc motor inhibit. Các kết quả dưới đây là host-only.
Baseline Git `main` / `01cb502`; giữ nguyên các thay đổi M4.2A/B chưa commit.

Trước patch, CLOSE DEFER không có continuation riêng: vòng sau chạy lại ADMIN,
PRE/UT/POST trước CLOSE. Fixture với entry age20000, PRE12000 + UT2000 + TAIL4000
+ POST12000 đưa age tới50000; reservation25000 không còn vừa cửa sổ64000.
Trên source `HEAD:.../grant_link.c` trích vào `/tmp` (không revert working tree):

```text
BEFORE CLOSE: completed=0 deferred=2 fault=1 phase=7 reason=6 at_ms=11 disabled=1
```

Đây là injected costs, không phải tái tạo timing12069ms trên board. Command GCC
đầy đủ/fixture/output phiên này ở `/tmp/m42c_close_repro/{command.txt,repro.c,
post_fixture.c,grant_link_before.c,output.log}`. Regression mới ban đầu chạy trên
source trước patch cũng FAIL tại `phase[WB_GL_CLOSE].completed==1`.

Sau patch:

- `grant_link.h/.c`: `close_pending` chỉ giữ vị trí scheduler khi CLOSE DEFER;
  thử sớm khi có batch/blocked và `ut_idle()` hiện tại. Không giữ prepared bank,
  raw pointer hoặc cut qua yield. Nếu không idle, dùng đường RX/TX/recovery thường.
- `stm32_app.h/.c`: helper `stm32_app_runtime_uart_continue()` chỉ hoạt động trong
  runtime đã attach và pending CLOSE/idle. Reuse existing runtime UART worker.
- `stm32_uart2.c`: thử helper trước ADMIN. Main vẫn gọi Runtime checkpoint trước
  UART step và sau worker như cũ; không thêm periodic Safety tick hoặc busy-wait.
- CLOSE giữ admission cũ; sau ALLOW drain events và lấy health/cut mới. Nếu dirty/
  fault/generation mismatch thì không prepare/offer. `rc_prepare()` tự lấy cut mới,
  atomic gate tiếp tục revalidate RX/TX/clock/generation trước publish.
- Continuation thất bại DEFER vẫn giữ wait gốc; không reset timer qua progress.
  IRQ sau idle có thể làm worker quay lại normal path, hoặc bị cut/gate từ chối.
  Không bỏ qua queued/active TX, TX events, STOP hoặc recovery để đóng transaction.

Files test thay đổi: `test_post_schedule.c` thêm4 ca; `../usart2/
test_uart_publication.c` thêm case `--close`; `../usart2/Makefile` chạy case này
normal và sanitizer. README này ghi report. Tổng5 source/header +3 test/build
files + README; không đổi CubeMX, HAL, runtime_foundation/stm32_runtime hoặc M1/M2.

Host commands thực tế, mỗi suite được kiểm exit status riêng:

```sh
for suite in grant_link usart2 runtime rx_commit slicing rx_trace stm32_app protocol control bridge hand espnow uart_profile; do
    make -C "tests/$suite" test sanitize || break
done
```

Kết quả chính normal và ASan/UBSan:

```text
RESULT: 30 grant-link tests passed, 0 failed, 97154 checks
RESULT: 19 GL_POST scheduling tests passed, 0 failed, 12677 checks (trace=0, synthetic costs, NOT WCET)
RESULT: 19 GL_POST scheduling tests passed, 0 failed, 13323 checks (trace=1, synthetic costs, NOT WCET)
RESULT: actual UART CLOSE continuation before ADMIN PASS, 116 checks (fake HAL)
```

Ca mới kiểm: CLOSE đủ budget sau Safety release; không lặp prefix; STOP/RXNE;
IRQ ngay sau idle; error và generation đổi trước/sau idle; CANCEL/recovery;
queued TX không bị skip. Ca thật sự không thể admit vẫn STARVATION8ms, disabled,
TIMEBASE, epoch0. Fixture actual UART cố ý DEFER ADMIN nhưng ALLOW CLOSE để chứng
minh continuation nằm trước cổng ADMIN; không phải measurement của HAL/CPU thật.

Trong phát triển, một assertion mới ban đầu coi mọi recovery phải có zero commit
attempt đã FAIL. Source hợp lệ đóng batch rỗng mới sau recovery; fixture được sửa
để kiểm không offer, không staged data cũ, không prepared bank qua yield, và session
chờ HELLO mới. Không sửa recovery policy hoặc bỏ kiểm tra an toàn để ép PASS.

Logs phiên này: `/tmp/m42c_close_{suite}_final.log`. Không target build, flash,
reset, tương tác board hoặc commit/push trong task này. STM32 ELF có sẵn trước
patch **không đại diện source mới**; cần target build trước hardware trial.

Hardware validation sau target build/review và nạp do người dùng thực hiện:

1. Giữ đúng Profile_Os/runtime0, Trace OFF, init-only UART publication, cùng
   MAC/channel/wiring; motor không nối và output inhibited. Ghi ELF/hash đã nạp.
2. Phiên sạch, chạy30s liên tục không breakpoint/step, sau đó Suspend để chụp.
3. Đọc `g_stm32_work_status.{disabled,faults,first_fault,phase[7],phase[10]}`;
   `g_stm32_grant_status.{polls,safety_ticks,rx_hello,reports_staged,offers,
   completions,backlog_events,recovery_sessions,work_faults,commit}`;
   `g_stm32_runtime_status.runtime.{time_faults,missed_deadlines}` và
   `.scheduler.service`; `*g_usart2_status.native_counters`,
   `*g_usart2_status.native_slice`; `g_stm32_app_status`.
4. Mong đợi disabled0/faults0/first_fault.valid0; phase7 allowed/completed tiến
   triển khi có batch; DEFER được phép nhưng không STARVATION. GL polls/HELLO/PROBE
   và Bridge UART RX/PROBE tiếp tục tăng. Motor enabled0, inhibited1, setpoints0.
5. Ghi riêng backlog/recovery/CANCEL và Hand/Bridge RF errors. Patch không giải
   quyết RX_BACKLOG/D2 của M4.1; không gọi UART stability PASS nếu recoveries còn
   lặp. Không đòi M2 neutral binding/ARM/RUN khi barrier TRANSPORT hiện tại còn.

Giới hạn: chỉ sửa cơ hội admission, không chứng minh WCET/IRQ latency hoặc hard
real-time. IRQ/traffic liên tục vẫn có thể ngăn idle/closure; giữ timeout/backlog/
STARVATION fail-closed. Quota engineering giữ nguyên, cần đo actual CLOSE duration
và Safety intervals trên STM32 trước kết luận hardware PASS.

Từ repo root: `make -C tests/grant_link test sanitize`.
GCC strict C11/Werror, fake clock/UART, gọi M1/M2/UT/grant_link thật. Không có
HAL, board measurement, allocation hoặc production peer simulator.

21 ca có oracle literal: enqueue0/START1/TC4, start tiếp22; một HELLO và Hand
im tới220 ms tạo11 PROBE theo chuỗi1+21*k trong fixture, tối đa4 ISSUED; TTL
79/80, drain9/10, BUSY/queue20, STOP cả hai thứ tự, duplicate, wire/token sai,
raw receive trước/equal/sau TC, overflow +8 error cycles, backlog/gap, binding
đổi, reset/new seed, callbacks cũ, tick wrap và GRANT loopback bị ingress reject.
Mỗi bước assert output0, state FAULT_LATCHED, GUARD+TRANSPORT active và không có
armed freshness. Từ C, safe/no-op commit được phép; authority vẫn bị chặn. Dùng
sf_current để inspect bank authoritative. Không tạo ARMED/MOVING trong runner B.

Audit C bổ sung error ISR ngay trên gate unlock: GL health phải nhận fault trước
offer, repair giữ sticky counters/latch, và UART ready không thay HELLO mới.

M4.1 recovery audit thêm3 ca: một FE + TIMEBASE latch không lặp recovery khi
RX sạch; clock RETRY không phải backlog UART; RX pending mới sau một transaction
time-fault cũ phải có timer9/10 ms riêng, gồm wrap. Trước fix, ca đầu tái hiện
HAL1/recovery30 sau40 ms; sau fix HAL1/recovery1, backlog requests0. M2 blocked,
fault latch/epoch0 và output inhibit giữ nguyên. Xem
[debug report](../../firmware/stm32_controller/DEBUG_M4_1_RECOVERY_STORM.md).

Fake peer chỉ là dữ liệu test. Eligible REPORT bị discard, không consume/bind
Hand hoặc cập nhật watermark; cross-batch candidate có thể lại staging tới
TTL. Đây không phải kiểm nghiệm atomic gate hoặc full command acceptance.

`tests/runtime` thêm ca ghép foundation/app/UT, kiểm một cadence5 ms, metric
motor_disabled vẫn1 khi reserved_grants1 và first-fault gap7 giữ epoch0.
`tests/usart2` thêm `test_stm32_uart2 --grant-runtime`, thực thi binding/callback
production với HAL stub. Xem [API/procedure](../../firmware/stm32_controller/README_M3_3B.md)
và [actual results](../../firmware/stm32_controller/RESULTS_M3_3B.md).

## M4.1 — Deferred GL_POST scheduling

`test_post_schedule.c` dùng fixture GL/UT/M2 và `wb_begin/end` thật với chi phí
injected. Source trước fix tái hiện POST DEFER96/100 → STARVATION104, Safety
releases93/97/101, không pending tick hoặc unit overrun. Fix thử POST sớm ở lượt
sau chỉ khi `ut_idle()`; không giữ raw pointer, RX certificate hoặc prepared bank.
RX/peripheral pending, active/queued/terminal TX và faults giữ đường UT bình thường.
POST và atomic gate vẫn kiểm tra dữ liệu mới; idle không cấp quyền motion.

Make test/sanitize chạy thêm8 ca với RX trace0 và1 (profiler target không chạy
trong portable runner này): prefix liveness/fairness, admission boundary17000,
pending tick/control due, HELLO atomic close, STOP/pending RX, fault/generation,
TX timeout/stale callback, IRQ sau idle và starvation8ms vẫn fail closed.
Đây là synthetic timing, không ARM WCET hoặc kết quả hardware.
Xem [results mới](../../firmware/stm32_controller/RESULTS_M4_1_GL_POST.md).

## M4.1 — Closure POST và Maintenance POST

Runner hiện có15 scheduling/policy cases với RX trace0/1. Phase13 chỉ dùng khi
`batch_open || blocked`; phase14 là maintenance, cùng quota12000 và reservation
17000, chỉ miễn STARVATION. Budget/clock/interval/elapsed checks giữ nguyên.
Maintenance có wait riêng, không xóa/refresh wait13. Chuỗi maintenance0..8 rồi
closure12 phải fault20 nếu vẫn bị defer. Closure chỉ chuyển thành maintenance
sau khi M2 closure thực sự hoàn tất; POST ALLOW/CLOSE DEFER vẫn mandatory và
CLOSE starvation8ms vẫn latch TIMEBASE/epoch0. RX progress/YIELD không reset wait.

Regression chính: TX START2, maintenance DEFER3/7/11 khi TX age9<10 không được
phát sinh Work fault; TC11 drain12 vẫn hợp lệ. Đây là injected schedule với real
GL/UT/M2/budget code, không measured ARM timing. Tests thêm mỗi nhánh batch/blocked,
maintenance overrun14001 vẫn fault (quota12000 + IRQ2000), và giữ toàn bộ ca cũ.
Target binding tests kiểm status version2, IDs13/14 và cùng quota/reservation.
Chi tiết/ELF mới: [classification results](../../firmware/stm32_controller/RESULTS_M4_1_POST_CLASSIFICATION.md).
