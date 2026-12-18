# M10 shared console connection — evidence review and bounded candidate

18December2026. Held-source session01 remains **ABORT / NOT EXERCISED**. No firmware
fault or unique electrical/driver root cause is established. This is a shared host
connection candidate, software/mock verified; its physical effectiveness is not
proven by a mock. No firmware change/build/reset/flash/readback or Codex hardware IO.

## Actual evidence

Hand raw16208 bytes includes10395 non-text bytes; Bridge15951 includes9266. Each
stream uses the same eight byte values00/0c/70/7c/80/8c/f0/fc. Hand has two repeated
whole chunks, but other chunks continue to differ; this is not enough to classify
all data as repeated stale input. Last Hand bad chunk is5.187951s after first RX;
Bridge ends at0.791s. Binary files reconstruct exactly from timestamped RX chunks.
These are actual non-text receive bytes, not terminal rendering of valid ASCII.
No readable reset/boot/calibration/MODE record exists in the failed raw streams.
No VOICE TX/ACK, gesture-phase entry, PC/UDP process or STM32 capture occurred.

Preflight and B map by-path Hand0:4→ttyUSB0, Bridge0:2→ttyUSB1. Both ports report
115200/8N1, raw/no parity/no software or hardware flow control, exclusive access,
requested DTR=false/RTS=false. No conflicting owner was reported at the preflight
checks. This does not prove ownership throughout or measure actual wire baud.
Retained receive diagnostic identifies CP210x, VID10c4/PIDea60; both adapters use
serial0001, so serial alone must not select their roles. No new USB query was run.

The successful diagnostic HAND→VOICE session used the same initializer. It has
readable boot/calibration/Neutral, correlated ACK and full settled telemetry.
Repeated startup fragments there do not prove multiple new physical resets; queued
bytes and acquisition effects remain possible. Requested DTR/RTS states do not
prove electrical line transitions at open. Cross-session monotonic clocks are not
assumed comparable. Current data cannot uniquely distinguish wrong physical baud,
USB-UART state, retained bad backlog, electrical corruption or an unobserved reset.
There is no evidence justifying firmware modification, reflashing or timeout tuning.

## Small shared connection correction

Installed pyserial3.5 reconfigures termios with TCSANOW. Reapplying an already equal
requested115200 setting/readback cannot establish the adapter's actual decoder
state. The new shared open_console requests a single explicit57600→115200 baud
edge on the SAME descriptor before admission. Both requested termios states are
verified.57600 is a standard intermediate line setting, not a firmware/protocol
baud change or a data-transfer experiment. No payload is sent at that rate.

DTR/RTS false-before-open and HUPCL-off remain. No reopen, input flush or discarded
raw bytes. Configuration-step monotonic times and requested baud sequence are
saved in console/serial_settings.json. Existing policy remains: only initial5s
open transients; then5 clean seconds, fresh repeated calibrated Neutral, maximum
30s initialization, actual fresh central mode ACK. Any continuing corruption,
reset, lost calibration or stale telemetry after admission still fails closed.
The exact old byte pattern still fails at the same guard; it is NOT relabeled PASS.

This is one conservative connection-state normalization candidate, not proof that
cached baud was the historical root cause. If the new candidate still produces
bad bytes beyond the unchanged window, stop and preserve evidence; no further
baud sequence, reopen or retry loop is prepared.

The change applies equally to held-source and F-01. Old held01 ABORT and unexecuted
F-01 session01 pins stay untouched. Fresh session02 folders use the new shared
helper. Artifact verification binds the committed stationary closeout identity
record and all seven actual full-image files byte/size/SHA to the reviewed manifest;
it no longer asks a historical deployment's old HOST-source pins to describe newly
edited tools. No firmware identity gate was removed or inferred from Git HEAD.

## Offline review label

New independent reports use declared_phase=held or f01. Unplanned fault capture
for held says NOT PLANNED IN HELD-SOURCE PHASE. The old failed report's triple label
is preserved as raw historical output; the separate derived review corrects its
scope to held-source and NOT EXERCISED. No completion marker or PASS is fabricated.

## Verification and next action

Five focused shared-connection tests: one open/one baud edge, false line requests,
no flush/UART payload, close-on-configuration-error/no retry, exact failed RX replay,
post-admission corruption/reset/stale guards, and held-source label (five test
methods, with subcases).15 retained freshness/settling cases PASS. Both final
assembled normal workflows and one exact-corruption abort are checked with explicit
file-only IO doubles. These verify software behavior, not electrical recovery.

Use [fresh session02 operator commands](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).
Complete held-source first, review any abnormality before F-01; do not rerun closed
stationary Triple Click or powered directions. Current RF5/F-01/V3 identities and
all earlier functional acceptances remain. VM stays physically disconnected.
Derived review, immutable inventories and final software checks are under
`evidence/M10_SYSTEM/console_connection_20261218_01/`.
