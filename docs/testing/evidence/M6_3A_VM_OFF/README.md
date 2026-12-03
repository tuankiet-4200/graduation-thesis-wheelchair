# M6.3A VM-OFF hardware evidence — 03/12/2026

**CONDITIONAL HARDWARE PASS — VM-OFF SIMULATED ENCODER INPUT AND MOTOR TERMINAL STATE.**
User operated all wiring/flash/SWD tests; Codex reviewed saved files offline.
No new device operations, VM=1 authorization or powered integration in this checkpoint.

`archive.json` retains exact contents of **204 files from13 supplied directories**:
original JSON reports, binary uploads/snapshots encoded as hex, and **92 raw CLI
logs** as UTF-8 strings, including original ANSI/CR characters. Each original file
has SHA256. No ELF, object, generated build or credential file is included. Probe
serial in raw logs is hardware identification. Original reports' pending-review
text is preserved; the classification above is this review's conclusion.

Replay from repository root, no probe/CLI invocation:

```bash
python3 docs/testing/evidence/M6_3A_VM_OFF/verify_archive.py
```

Verifier checks all file hashes; JSON against decoded88-byte snapshots; version,
VM0 and status flags; capture request ID; even sequence against the subsequent
separate SWD read; boot mailbox; T1–T7 values/deltas. **16 frozen captures verified**.
All saved CLI operations are HOTPLUG RAM upload or allowed mailbox/capture-ID
writes; connection metadata `Reset mode: Software reset` is not a reset command.
This does not prove zero transient CPU interruption or bound sampling jitter.

## Artifact and physical scope

- Profile M6_Motor_Encoder_Bench, version0x00060301, VM=0.
- User-reported tested local ELF SHA256, matching archived metadata and current
  working ELF: `0521a5bc72bdecbdbc159aae77a1c92ed234c9c4d272df0b1fcd9019ac8557c4`.
- Symbols: input0x20000208, status0x200001b0, snapshot0x20000158,
  snapshot_request0x20000150; apply only to this ELF, not future builds.
- User confirms VM physically disconnected, real encoder C1/C2 disconnected,
  STBY external10kΩ pull-down installed throughout. RAM diagnostics do not prove
  these physical conditions independently.
- User confirms STBY/PWMA/PWMB approximately0V, PA0/PA1 approximately3.3V at boot.
  Exact individual voltages were not supplied. Static levels do not prove transient safety.
- **Flash verification log MISSING** in supplied directories and standard
  `/tmp/m63a-user-flash*.log` locations at review. None of the92 CLI logs is a
  flash operation. Local ELF hash is not a device-flash readback hash; do not
  fabricate flash verification or infer it from version/SWD success.

## Session boundaries and traceability

First boot observation uses snapshot ID1/seq2; stationary-before also ID1/seq2.
The boundary between them is not established by saved files (could be reset or
capture-state change; cause not verified). Do not infer continuity or compare
position/timing from the initial boot to stationary. Session A contains the
stationary pair and bidirectional quadrature; forward/reverse have no reset per
user and progress through IDs3–6. After T3, user powered logic OFF to remove test
wiring then ON and repeated boot. Session B starts there; never compare
accumulated position across that known power cycle.

| Test / session | Original directory under /tmp/ | Saved report labels |
|---|---|---|
| T1, isolated boot | m63a_vmoff_boot_gt0mzaka | boot |
| T2, A | m63a_vmoff_capture_h67ovrh2 | stationary_before |
| T2, A | m63a_vmoff_capture_e1bz9ag0 | stationary_after |
| T3, A | m63a_vmoff_capture_e7gdcbkj | quad_forward_before |
| T3, A | m63a_vmoff_capture_q_pf7srs | quad_forward_after |
| T3, A | m63a_vmoff_capture_61qsx2z9 | quad_reverse_before |
| T3, A | m63a_vmoff_capture_xpq1ovcj | quad_reverse_after |
| Repeat boot, B | m63a_vmoff_boot_gjww44o5 | boot |
| T4, B | m63a_vmoff_held_stop_tjomups8 | held_stop_before/after |
| T5, B | m63a_vmoff_forward_m2v90tgz | pulse_before/pulse_after_timeout |
| T6, B | m63a_vmoff_reverse_rui3h17p | pulse_before/pulse_after_timeout |
| T7, B | m63a_vmoff_capture_4ng4j4wc | post_pulse_quad_before |
| T7, B | m63a_vmoff_capture_p5rmudh5 | post_pulse_quad_after |

## Reviewed results

All16 captures: allow_vm/state/enabled/running/compare=0; encoder_error/faults=0;
position_valid1, sample_gap_ms10. Snapshot sample timestamps below, not CLI times.

| Test | Observed result |
|---|---|
| T1 + repeated boot | raw/position0, reason2 held STOP; mailbox stop1/request0 |
| T2 | raw/position remain0; sample_tick65840→68520, sample_count6584→6852;268samples/2680ms |
| T3 | raw/position0→4 forward,4→0 reverse, no reset between directions; individual edges not measured |
| T4 | ENABLE acknowledged257/0x0101, last_sequence0→1; disabled, reason2 |
| T5 | acknowledged770/0x0302, sequence3, reason3 EXPIRED; position difference0;105samples/1050ms |
| T6 | acknowledged1283/0x0503, sequence5, reason3 EXPIRED; position difference0;109samples/1090ms |
| T7 | raw/position0→4 without reset after T5/T6; ack1283/sequence5/reason2 unchanged; sample_tick190750→402200, count19075→40220;21145samples/211450ms |

The observed averages are10ms/sample, not bounds on individual intervals. T5/T6
snapshots are terminal observations; names `pulse_after_timeout` do not establish
intermediate PULSE, CCR160, exact100ms duration or actual motor movement. ENABLE
expiry can also yield reason3; no pulse/waveform acceptance inferred. T7 proves
continued acquisition after requests, not count changes during an active pulse.

## Remaining limits and readiness

Real encoder topology/HIGH/transitions and actual CPR unverified. No powered
motor/encoder integration, active-pulse count changes/STOP, integrated PULSE/PWM
waveform/duration, dynamic motor supply or protection adequacy evidence. No
independent hardware E-stop/watchdog or transient physical-safety claim.
Commanded state is not physical feedback; live SWD data is not atomic.

Ready to plan real encoder electrical validation while VM remains OFF. This
checkpoint does not implement/authorize M6.3B/C or VM=1. Keep AS5600/I2C and
two-motor/model-motion roadmap requirements. See parent M6.3A doc for software
regression results and unchanged safety contract.
