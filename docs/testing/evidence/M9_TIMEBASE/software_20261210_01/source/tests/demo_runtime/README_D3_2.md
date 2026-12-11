# D3.2 — Demo Safety recovery, MOCK ONLY

Source/host/build verified, with subsequent user-confirmed D3.2 hardware
communication evidence recorded below. Codex did not access or flash boards.
The earlier 165-second three-board result belongs to the preceding D2 baseline.

## User-confirmed D3.2 hardware snapshot

Context: STM32F407 Demo_Comm, three-board Hand/Bridge/STM32 integration. The user
reported the following snapshot after D3.2 source/host/sanitizer/target verification.
Elapsed is the reported runtime value, not a timestamp or a measured recovery
latency. Values below are the supplied counters at the snapshot, not deltas.

| Measurement | User-confirmed value |
| --- | --- |
| Elapsed | 234426 ms (234.426 s) |
| Safety state | SF_FAULT_LATCHED |
| Safety reason | SAFE_GUARD |
| Active faults | 0 |
| Armed | 0 |
| Motor enabled | 0 |
| Motor output inhibited | 1 |
| Left / right setpoint | 0 / 0 |
| UART RX bytes | 358873 |
| UART RX packets | 11495 |
| UART RX overflow | 0 |
| UART TX queued / START / TC | 9414 / 9414 / 9414 |
| UART TX fail | 0 |
| Grant offers / completions / failures | 9414 / 9414 / 0 |
| Runtime time faults | 0 |
| Runtime missed deadlines | 0 |
| UART HAL errors | 72 |
| UART recoveries | 349 |
| Grant recovery sessions | 349 |
| Backlog events | 313 |
| REPORT rejected | 5 |

Verification boundary:

- **Hardware communication observed:** UART RX and bidirectional Grant TX/TC
  activity continued to the supplied snapshot, with recovery sessions recorded,
  zero RX overflow and no recorded Runtime time fault/deadline miss.
- **Safe software output state observed on hardware:** unarmed, enabled=0,
  inhibited=1 and both setpoints=0. This is not a motor-driver shutdown, encoder
  or physical motion test.
- **Expected latch behavior observed:** FAULT_LATCHED / SAFE_GUARD with no active
  faults is consistent with waiting for explicit local ACK. Reconnection did not
  automatically arm the controller. Reason is historical, not a current TX error.
- **Host-only:** explicit local ACK, neutral/ACK ordering, fresh ARM and logical
  RUN/MOVING recovery remain verified by host fixtures, not by this board run.
  The Hand firmware still supplies neutral mock input only.

This was not error-free UART operation: HAL errors, recoveries and backlog events
remain nonzero. Their counts do not identify every recovery cause or establish
per-event ordering. No raw trace or flashed ELF hash was supplied with the
snapshot; do not infer them. No complete physical Safety recovery, WCET guarantee,
motor permission or D4 motor-integration acceptance is claimed.

## Policy and ownership

Only `STM32_DEMO_RUNTIME=1` changes. M1/M2, transport, atomic gate, UART scheduling,
4ms nominal / 5ms maximum Safety timing and advanced runtime policies are unchanged.

- Startup asserts RNG + session GUARD, not a fabricated physical TRANSPORT fault.
- Demo owns SF_FAULT_GUARD as missing validated session or missing output inhibit.
  It is not an implementation of a future motor hardware guard. Hardware E-stop,
  obstacle and driver interlocks still require separate integration/validation.
- `demo_session_ready` is one health fact, not another FSM: only a validated HELLO
  sets it; physical fault, uncertain TX or certified recovery invalidates it.
  A clean healthy cut, valid epoch, healthy Grant transport and permanent output
  inhibit are required to clear session GUARD. Byte progress cannot clear it.
- Only the existing incremented UT recovery certificate (quiescence, stream flush,
  new RX generation and successful rearm) clears repaired RX_STREAM / TRANSPORT.
  Ready, HELLO, neutral and elapsed time alone cannot clear those conditions.
  ESTOP/RNG/TIMEBASE and sticky historical counters are retained.
- Normal M2 STOP/ACK epoch rotation does not manufacture another GUARD fault.
  The existing `have_hello`/epoch tracking still requires fresh HELLO before offers.
- Clear active conditions != clear fault latch. No reconnect automatically arms.

`stm32_app_demo_ack_input(bool held)` is a main-only synchronous host/mock LEVEL.
It checks main/unmasked context, services due Runtime, reconciles current TX/health,
then calls M2 `sf_ack_input()`. Return true means delivered, not accepted.
There is no command register, GPIO, ISR, UART or automatic firmware ACK producer.
The unused API may be garbage-collected from the hardware ELF; do not use a debugger
function call as the hardware test procedure.

M2 requires a committed fresh PROBE neutral from a preceding batch, then a NEW
local ACK edge. Early/held/stale ACK cannot be saved for later recovery. Existing
fresh atomic closure publishes recovery; STOP/errors/generation changes cancel
candidates. No prepared bank or borrowed RX pointer is retained across a yield.

Sequence: FAULT_LATCHED -> repaired transport/new session -> fresh neutral -> local
ACK -> WAIT_NEUTRAL/new epoch -> fresh neutral -> WAIT_ARM -> fresh ARM_GATE edge ->
ARMED_IDLE -> fresh enabled RUN direction -> MOVING (INTERNAL DECISION ONLY).

`sf_inhibit_output()` remains installed by app initialization and `rc_init()`;
M2 reset preserves it. M2 output uses `permit && !output_inhibited`. Neither this
API nor this policy can release the inhibit. Enabled=0 and left/right=0 throughout,
even when internal state is MOVING. `decision_motion_permit` is not backend enable.

## D3.2 implementation verification (previous task)

Commands executed from repository root:

```sh
make -C tests/demo_runtime test sanitize
for suite in protocol control stm32_app usart2 runtime grant_link rx_commit slicing rx_trace uart_profile bridge hand espnow prefault; do
    make -C tests/$suite test sanitize || exit 1
done
make -C tests/usart2 post-test post-sanitize
```

All 15 suites PASS normally and with ASan/UBSan; UART POST additional regression
PASS. Demo: 34 scenarios, 141687 checks per normal/sanitizer run. Existing 18 cases
remain; 16 new recovery cases reuse the same real binding + fake HAL/clock fixture.
The old replay expectation was strengthened: healthy-session neutral is now
consumed, so both subsequent replays are rejected, including across batches.

Representative actual host trace (`recover-run`, fake time, not hardware):

```text
STATE t=6 FAULT_LATCHED faults=0 inhibited=1 enable=0 left=0 right=0
STATE t=6 WAIT_NEUTRAL faults=0 inhibited=1 enable=0 left=0 right=0
STATE t=27 WAIT_ARM faults=0 inhibited=1 enable=0 left=0 right=0
STATE t=47 ARMED_IDLE faults=0 inhibited=1 enable=0 left=0 right=0
STATE t=67 MOVING faults=0 inhibited=1 enable=0 left=0 right=0
```

Coverage includes early/held/expired ACK, STOP or recovery after ACK candidate
creation, STOP before/after REPORT, held direction, repeated FE/ORE/re-arm faults, active TX FAIL,
late TC, old-session rejection, and incomplete abort (no certificate => no clear).
RNG timeout, clock/deadline and ESTOP remain fail-closed after HELLO/recovery/ACK.
M2 tests retain exact 199/200ms timeout and 79/80ms TTL checks. The integration
timeout case checks 199ms still moving and fault by the next periodic service
(<=204ms in deterministic fake time), not a new timeout or a WCET guarantee.

Both actual CubeIDE builds used an isolated source copy under
`/tmp/demo_d3_2_a7w5nrmi/target/firmware/`; original hardware ELF was not overwritten.

| Configuration | Errors/warnings | text/data/bss |
| --- | --- | --- |
| Demo_Comm | 0/0 | 29460 / 16 / 9368 |
| Profile_Os | 0/0 | 35268 / 16 / 10232 |

Demo flags verified in generated C commands: -Os, DEMO_RUNTIME=1, runtime0 and all
optional profilers/traces OFF. ELF excludes wb_begin/wb_end/gl_poll/continuation;
ARM disassembly confirms rc_init calls sf_inhibit_output. Advanced allocated ELF
sections (including addresses/sizes) match the preceding baseline build exactly.
Build tag: `M4.2C_DEMO_RECOVERY_MOCK_D3_2_V1`.
Actual commands/logs: `/tmp/demo_d3_2_a7w5nrmi/{host,target}_summary.json` and adjacent
`host_*.log`, `target_*.log`. Source manifest records the firmware copied for build.

## Hardware-evidence checkpoint re-verification

After reviewing the seven modified D3.2 source/test files plus this new README
(eight intended files only), the following focused verification was rerun:

```sh
for suite in demo_runtime control usart2 grant_link rx_commit runtime; do
    make -C tests/$suite test sanitize || exit 1
done
```

All six suites completed with exit 0, normal and ASan/UBSan. Demo again passed
34 scenarios / 141687 checks per run. No firmware source or motor-inhibit behavior
was changed during this hardware-evidence/documentation checkpoint.

Demo_Comm was rebuilt with the existing CubeIDE system from an isolated source
copy, with 0 errors / 0 warnings and text/data/bss = 29460 / 16 / 9368 bytes.
Commands and actual logs are under `/tmp/d32_checkpoint_o4zu_8k4/`:
`host_summary.json`, `host_*.log`, `target_summary.json`, `target_Demo_Comm.log`.
These temporary logs are supplementary; the measured hardware values and
verification boundaries above are preserved here in Git.

The hardware snapshot is user-confirmed evidence. This checkpoint performed
no board access, flash, push or PROJECT_STATUS.md changes. Profile_Os was not
rebuilt in this checkpoint; its previous successful build is recorded above.

## Remaining user-operated hardware tests, motors disconnected

1. Keep PA2->Bridge GPIO16, Bridge GPIO17->PA3, shared GND; no motor/driver.
   Select Demo_Comm in CubeIDE and build. Verify the exact ELF and new build tag
   before any separately authorized manual flash. No hardware action is automated.
2. The supplied snapshot above establishes the current communication checkpoint.
   For future firmware changes, repeat a comparable-duration three-board run,
   checking HELLO/PROBE/REPORT counters, RX bounds, Runtime timing and inhibited
   zero outputs. No physical ARM/RUN claim: Hand is neutral.
3. If a real UART fault occurs, capture cause counters, recovery/session generation
   and new epoch. After recovery + fresh HELLO, repaired active bits may clear;
   the FSM MUST remain FAULT_LATCHED without local ACK. Do not clear counters.
   A user-operated Bridge restart can test new-session handling, but does not
   guarantee that a UART hardware error was exercised. Report unexercised paths.
4. Full hardware ACK/ARM/RUN awaits an explicitly approved local ACK and fresh
   Hand input source. This task supplies neither physical input nor motor enable.

Suspend before reading existing native views:

```text
g_stm32_runtime_status.build_tag
g_stm32_runtime_status.runtime.time_faults
g_stm32_runtime_status.runtime.missed_deadlines
g_stm32_app_status
g_stm32_grant_status
g_stm32_grant_cancel_status->count
g_usart2_status.native_counters
g_usart2_status.native_slice->recovery_causes
```

FAULT_LATCHED with active_faults=0 is expected while waiting for local ACK. Reason
retains M2's historical first latch; it is not the current transport error code.
Counts of staged REPORTs alone do not prove neutral consumption or authorization.
HAL framing errors, remaining RX_BACKLOG causes, ARM WCET/IRQ latency, runtime
stack watermark and complete physical recovery are not resolved/certified here.
Motor integration remains blocked pending those applicable bench safety checks,
verified operator inputs and an explicitly approved output-backend milestone.
