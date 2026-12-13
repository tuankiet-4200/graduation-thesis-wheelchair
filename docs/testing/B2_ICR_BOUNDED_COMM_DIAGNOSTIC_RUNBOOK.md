# B2 — One bounded communication diagnostic campaign

> **CLOSED12/12/2026 after Attempt1. Do not run Attempt2 or another capture.**
> New parser rejection before K0 ended the campaign. [Closeout/policy review](B2_ICR_COMM_DIAGNOSTIC_CLOSEOUT_POLICY_REVIEW.md).
> Original preparation retained below; its former two-attempt allowance is superseded.

12/12/2026. **Original preparation, superseded by closeout above.** Existing corrected firmware
only, `develop`, VM physically disconnected. No target rebuild/flash, motion,
reset, serial-console opening or parameter changes. Preserve the current latch
until the single requested K0 recovery; first_* must survive K0.

## 1. Feasibility and wiring

**Default: existing ST-LINK/three boards, no additional equipment or wiring.**
`tools/b2_comm_diagnostic.py` reuses the existing frozen schema v2 and reads the
existing `g_icr_stm32`/parser blocks. The exact layout was obtained by LOCAL GDB
against corrected ELF SHA e6b64995390f6071ad84272b2a610603b59b81aa136d30d1b5c16dc5c907cef2;
status0x20000090/168B, parser0x20000984/68B. Full image readback must match
VM-OFF33228B/SHA489e70fc1ff6a1cf8729fe9fac43064ee1dd70527d52e33c58dd1f2e917168de.
The manifest is pinned to corrected software SHA
b7b106c03fe62e54371dd1c10a3bca8d1cd222d7d6b8488ee81e81adc9802639.

Added evidence: runtime last_rx/beacon/have_rx, accepted/rejected, tuple/sequence,
last decoded packet, parser used/last_ms/rejections/packets, along with the old
frozen output, fault, recovery and first_* records. Added live fields are **not
atomic/latched**; the script labels that explicitly. Increasing RX or a post-fault
updated beacon cannot alone establish the expired timestamp or exact root cause.

**Optional passive UART:** [inventory](../hardware/CURRENT_HARDWARE_BOM.md) records
one USB Logic Analyzer as owned/in use; this does not confirm its model, current
availability, USB permissions or capture readiness. `sigrok-cli`/PulseView are
installed. No live scan or board capture was performed during preparation.
The prepared CLI integration supports an operator-confirmed FX2/`fx2lafw` analyzer
with 3.3V-compatible inputs and2MHz sampling; other models use the default fallback
rather than an invented driver. No USB-UART adapter is required or assumed owned.

For that optional branch, additional connections required: two signal leads,
one GND lead, and two1kΩ series resistors (use existing stock if available):

| Analyzer input | Passive tap (retain the existing UART wire) |
|---|---|
|D0 / STM_TX|through1kΩ to STM32 PA2 = Bridge GPIO16, STM32→Bridge |
|D1 / BR_TX|through1kΩ to Bridge GPIO17 = STM32 PA3, Bridge→STM32 |
|GND|existing common logic GND |

Connect only high-impedance inputs; never analyzer TX, VCC,5V, VM, RTS or DTR.
Confirm the actual analyzer's allowed input voltage before connecting. Do not
reset/power-cycle boards or disturb existing wiring to install observation: use
safe accessible passive grabber/tap points, GND first. If attachment would require
unsafe probing or logic power-off, **skip UART for this campaign** and use ST-LINK;
the current first record has priority. If the analyzer is absent/unsupported or
setup scan fails, no purchase is required to run the fallback.

Default fallback cannot distinguish on-wire CRC/COBS damage from target-side byte
loss/timestamp gaps. Even UART observation cannot prove the exact RF initiating
cause or source proof at an unrecorded MCU expiry. Preserve these limits.

## 2. Exact commands

Fresh Ubuntu terminal, no ESP-IDF environment needed. Use only one observer/helper
at a time; close existing hardware tools without changing target state. Do not
open/reopen Hand/Bridge serial consoles just for this campaign (port-open can boot).

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_comm_diagnostic.py --verify-local
```

Default ST-LINK-only attempt1 (recommended, no wiring change):

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_comm_diagnostic.py --capture --stlink 37FF71064E57343643E71443 --campaign docs/testing/evidence/B2_ICR/hardware/bounded_comm_20261212_01 --attempt 1
```

Optional setup check, **operator only**, before choosing attempt1:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
timeout 10s sigrok-cli --driver fx2lafw --scan
```

Only if this identifies the actual available FX2 analyzer, voltage/taps are ready
and D0/D1 are confirmed, use this **instead of** the default attempt1 command:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_comm_diagnostic.py --capture --stlink 37FF71064E57343643E71443 --campaign docs/testing/evidence/B2_ICR/hardware/bounded_comm_20261212_01 --attempt 1 --uart-driver fx2lafw --stm-channel D0 --bridge-channel D1
```

If scan returns multiple devices, unsupported model/permissions error, or the
channel/level check is uncertain, select ST-LINK fallback. No blind retry or udev/
root workaround is required. The scan is not evidence of an electrically valid
UART trace. If optional capture fails after starting attempt1, preserve it and
stop; do not reset boards, erase its directory or start a renamed campaign.

Attempt2 is optional and permitted **only** if attempt1 exits0 with a complete,
error-free capture and at least30s continuous sampled READY in one session. The
script enforces this from `summary.json`. Same preparation, no K0 if READY:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_comm_diagnostic.py --capture --stlink 37FF71064E57343643E71443 --campaign docs/testing/evidence/B2_ICR/hardware/bounded_comm_20261212_01 --attempt 2
```

If attempt1 used valid passive UART, append the same three UART flags to attempt2.
Do not add UART wiring between attempts. There is no attempt3 and no auto-retry.
Directories are exclusive; do not delete/rename them to bypass the limit.
Exit2 means stop/review (event, setup failure, or insufficient READY), not a unique
root-cause diagnosis. Exit0 is an observed diagnostic window, **not B2 acceptance**.

## 3. Single-operator sequence

1. Confirm once: VM physically disconnected, all logic powered, wiring unchanged,
   glove at calibrated Neutral and Hand/K0 released. Rest glove on a support so
   it stays still. No direction, Hand press, encoder movement, USB removal or reset
   in this diagnostic campaign.
2. Start the selected command. The helper verifies readback, saves initial frozen
   first_* and live context, then prints `Capture ready`. Set a phone timer10s if
   terminal bell is inaudible; no continuous terminal monitoring is required.
3. At the single10s cue, glance once. If `ACTION: K0 ONCE`, press/release K0 about
   0.5s within the next10s. If `READY: do NOT press K0`, do nothing. Hand remains
   released/Neutral. No READY by25s after initial sample ends the attempt; no
   second K0, board reset or reflash workaround.
4. Leave everything untouched until DONE (each attempt at most90s of target
   observation, including readback; up to5s observer shutdown, then offline decode).
   On a new fault/error the helper saves about3s tail within that bound, ends and
   retains the new latch. Safety invariant/CLI/ack failure ends immediately.
   Do not clear the new fault. Capture ending is not a STOP command.
5. Read only the concise result or `SUMMARY.txt`; submit the campaign directory.
   Attempt2 only under the gate above. After it, the campaign is over even if no
   event occurs. No further action until offline review.

Evidence is automatically saved: raw readback/CLI commands/UTC, frozen+live records,
first history, summary/deltas/transition context and hashed manifest. Optional
`uart.sr`, per-direction decoded frame JSONL and `uart_summary.json` preserve
CRC/COBS/schema anomalies, frame gaps, tuple/sequence/beacon and sample timestamps.
UART sample-relative time is not host UTC; launch time does not establish exact
sample zero. SWD reads/probes may perturb execution or loading; no no-observer comparison is
claimed. Expected observation cadence is CLI-limited, not50Hz or a tight
STOP-latency measurement. No Hand GPIO/RF callback values are fabricated.

## 4. Termination and decision rules

Campaign maximum **two90s attempts** (180s target observation total). A new fault,
parser/UART/overflow delta, unexpected START/intent, MCU discontinuity, first_*
change, output invariant, readback/ack/tool/observer failure, or unavailable READY
ends affected testing; no retry after that. Preserve current fault and all raw data.
Controlled STOP/session renewal without fault is separately counted; it is not
silently classified as RF integrity failure. Frequent interruptions or no usable
steady READY window remain availability blockers.

| Evidence | Decision |
|---|---|
|Malformed wire frame/gap matches parser window|Fault may be correct fail-safe behavior; do not patch parser or enlarge timeout. Record physical/transport availability issue; probe artifact remains possible |
|Missing timely current-tuple source/beacon proof|Timeout can be correct despite RX; identify which proof was lost only if observations establish it. Do not claim RF root cause from this alone |
|Repeatable valid timely wire input, reproduced erroneous parser/session behavior on host|A focused correction can be justified in a **separate software task**, with regression; no edit during capture |
|Live timestamps overwritten/non-atomic or no UART trace|Cause remains unresolved; no speculative correction based solely on polling |
|Two healthy bounded windows, no recurrence|No claim resolved/reliable forever. Review practical impact and resume VM-OFF functional validation if READY/link adequate; keep intermittent issue OPEN |
|New recurring fault, TX/source unavailable or safety violation|Stop; availability/safety blocker remains. Do not start another diagnostic campaign automatically |

## 5. Short route back and the440ms constraint

After offline acceptance of a usable communication window, do not repeat successful
FORWARD/BACKWARD/LEFT mapping. Resume RIGHT, then release/Neutral STOP in independent
short cycles, and loss/reconnect/reset/recovery gates. No waiting for a displayed
RUNNING snapshot within440ms. A short preplanned gesture/release pulse may produce
START+STOP between polls; accept only if saved generation/termination/fault records
and actual input evidence establish the correct independent cause. Monitor winning
or INVALID preemption is not silently credited as the requested STOP case.

**Legitimate manual encoder motion is permitted in principle, not a guaranteed
single-operator solution:** after a stationary200ms start precondition, both real
wheels must move in their commanded signs and meet monitor startup (>=5RPM for60ms,
>=6 directed counts) before440ms; later no-motion, mismatch/wrong-direction and
4s/90deg limits stay active. Moving before START can prevent arming. Turning one
wheel, pushing before qualification, or spinning then coasting cannot be assumed
sufficient. Real movement would be recorded, not synthesized.

Pushing/rolling the chassis with a free hand can drive both encoders for a later
VM-OFF FORWARD/STOP test, but simultaneously keeping glove/button correct and
operating USB/Bridge/STM32 reset is not established feasible for one person. No
new powered roller or physical fixture is presumed owned. For reliable active
loss/reset, use a verified mechanical arrangement/assistance, or separately prepare
a one-shot **real** reset/disconnect actuator after RUNNING; the existing ST-LINK
can support a planned STM32 reset, but no Bridge reset or Hand USB-power switching
capability is assumed. This campaign implements none of these actuators and sends
no reset commands. Do not use host RAM commands, fake encoders or serial close as
physical loss/reset evidence.

If a single-operator arrangement cannot establish/record the active preconditions,
those mandatory gates remain PARTIAL/NOT RUN. STOP/timeout/reset acceptance is not
waived; powered validation stays CLOSED, MOTOR-STARTUP-01 OPEN, no B3.

Host preparation:10 tests PASS, including mocked bounded campaigns, first retention,
command-address guards, new-fault stop/no retry, actual C codec versus offline UART
parser and synthetic .sr input. These fixtures are host evidence only. Firmware,
old capture evidence and first records were not modified; no hardware mode was run.
