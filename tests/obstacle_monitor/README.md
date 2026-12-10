# Obstacle Monitor — offline M8 core

Pure C implementation of [Contract Revision 2.2](../../docs/design/M8_OBSTACLE_MONITOR_CONTRACT_REVISION_2_2.md).
No STM32 profile includes this module. All test distances, times, counts and
coverage flags are **synthetic fixtures**, not operating recommendations.

## API and ownership

- `om_init(ctx, config, now_ms, context_generation)` has no defaults. Front/rear
  IDs differ; clear distance exceeds block distance; count is nonzero; stale and
  service-gap intervals are in `1..2^31-1`. It initializes UNKNOWN with barriers
  at now. Init/reinit is owner-approved quiescent lifecycle recovery, not a motor
  or MCU reset. The owner ledger outside `om_t` issues unique nonzero uint64 tokens,
  including across failed init. The core verifies nonzero/binding, not ledger history.
- `om_update(ctx, input, out)` requires all three pointers. One serialized event
  per call: NONE, MEASUREMENT, READ_ERROR, STREAM_RESET or CONTINUITY_LOST. Provider
  routing ID must match measurement ID. Clock validation and BOTH sensors' aging
  run before ingest, with immediate STOP evaluation; a new sample cannot hide expiry.
- `om_get` copies a snapshot only. `false` means caller must safe-off; do not use
  cached CLEAR. Update/get output contains diagnostics, not authority.
- `om_ack_stopped` requires a current final `om_update(NONE)` with off-state motion
  context, matching generation/STOP/evaluation/time, and every owner proof flag.
  It does not age or increment evaluation ID; it clears only STOP pending/reasons.
  Rejected ACK changes no restriction and is never deferred. An invalid/NULL update
  cannot serve as the final off-state evaluation. Owner changes require another update.

Callers serialize access, preserve the acquisition clock/timestamps, and continue
periodic NONE calls. STOPPING retains the previous active direction with
`motion_possible=true`; set false/STOP only after qualified off/stationary.
No calls means no detection: this core is not a physical watchdog.

Context/config fields are private despite caller-owned static storage. Structural
guards detect selected inconsistent fields; they are not arbitrary memory protection.
Tests inject monitor counter/state faults, never access `sm_t` internal fields.

## State and recovery

Fresh valid distance at/below block immediately BLOCKED; at/above clear confirms
with distinct accepted acquisitions; the band retains a healthy CLEAR/BLOCKED and
resets unfinished confirmation. Invalid samples invalidate clear proof. Duplicate,
out-of-order, NONE/get never earn confirmation or refresh last-good.

Ordinary READ_ERROR records provider diagnostics and sets a reception-time barrier.
Only valid/fresh acquisition strictly after it may requalify, without STREAM_RESET.
Samples at/before barrier never enter the core. Invalid/stale arrivals establish a
new barrier; repeated NONE does not move it. Barrier lifetime is accumulated so it
cannot become comparable again after a full wrap; half-range expiry latches the source.

Known-source contract/continuity faults stay latched until an owner-approved
STREAM_RESET, which resets that validator, sets UNKNOWN/new barrier and confirmation
zero, preserving STOP and the other source. Global/unknown-scope continuity,
service-gap, config/time/contract/context incidents require controlled reinit with a
new lifecycle token. Source resets or fresh measurements cannot clear a global latch.

Source diagnostics expose the core snapshot, which can retain fresh historical good
data while the monitor is restricted. Use monitor classification/masks, not raw
`measurement.valid` as obstacle clearance.

Any UNKNOWN/SENSOR_FAULT inhibits every motion. Otherwise front BLOCKED inhibits
forward/pivots, rear BLOCKED backward/pivots; pivot also needs verified coverage.
STOP is never represented by an inhibit bit and owner must always accept it.
Any affected ongoing/possible motion creates a level STOP pending, held through
sensor recovery and followed by an explicit current proof. A pending STOP inhibits
all new motion; ACK restores only the current policy mask. No output grants ARM,
START, authorization or clears Safety faults. No automatic resume is verified only
at this monitor output contract, not across an unimplemented Safety/Motion adapter.

## Provider boundary

CONTINUITY_LOST accepts FRONT/REAR/GLOBAL mask. `mock_provider` is a four-slot,
sequential host FIFO plus sticky mask, not production queue/atomic code. It models
notification claim before FIFO consumption and new loss after a previous claim.
READ_ERROR/RESET are never overwritten: failed push is explicit, caller retains
the event and stops/retries; control overflow also reports GLOBAL loss. A real
provider must implement the Revision 2.2 handoff/order/backpressure guarantees.

## Reproduce verification

```sh
make -C tests/obstacle_monitor test sanitize isolation
make -C tests/sensor_measurement test sanitize
PYTHONDONTWRITEBYTECODE=1 make -C tests/motion_monitor test sanitize
make -C tests/control test sanitize
python3 tests/obstacle_monitor/verify.py
```

`verify.py` records actual commands, compiler identity, exit codes/stdout/stderr,
source/configuration/binary hashes and whitespace/isolation checks in ignored
`tests/obstacle_monitor/build/verification.json`. The initial task evidence is
[verification.json](../../docs/testing/evidence/M8_OBSTACLE_MONITOR_CORE/verification.json).
Optional `--baseline` audits preexisting Git-visible file hashes and all existing
STM32 ELF/BIN/HEX artifacts captured before the task; it never edits them.

C11 strict warnings are errors. ASan+UBSan run together, fail on errors, with leak
checking disabled as in existing suites; the core allocates no memory. The new suite
uses non-PIE sanitizer binaries for stable host ASan layout, matching Motion Monitor.

Groups cover config/init, direction, thresholds/hysteresis/count, duplicate/reorder,
invalid/read-error, NONE expiry, pre-ingest aging, barrier/backlog, source/global
continuity, service gap/reinit, time/sequence wrap/half-range, barrier lifetime,
pivot, all moving restrictions, ACK, real old-lifecycle proof replay, malformed
inputs, context/counter bounds, delayed stale delivery and mock notification races.

No Sensor Measurement, Motion/Safety or existing configuration changes are required.
No target build, flash/reset, I2C/driver, hardware test or M9 integration. Physical
thresholds/timing/coverage, token policy over full owner restart and provider
synchronization remain unverified. MOTOR-STARTUP-01 parameters remain unchanged.
