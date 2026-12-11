# M9 three-board hardware — partial closeout

10/12/2026. **FLASHED / LIMITED HARDWARE OBSERVATION; FULL CONTROL BLOCKED BY RX_BACKLOG.**
Operator chose “Chốt evidence với firmware hiện tại”. No source/profile fix,
rebuild, motor action, stage/commit/push. Serial captures and observers are closed.

[Human closeout report](../../../M9_THREE_BOARD_HARDWARE_CLOSEOUT.md).
[Machine summary](summary.json), [devices](devices.json),
[firmware/config hashes and operator wiring confirmation](preparation.json),
[operator voltage reports](operator_observations.json), [all-file hashes](manifest.json).

- All3 accepted artifacts flashed and verified on MAC/probe-identified boards;
  no build.203 source/profile hashes and artifact/config identities still match.
- Operator measured HandGPIO27 and STM32PE4: released3.2V/pressed0V each.
- Calibration reaches cal1/NEUTRAL; actual neutral REPORT/RF/UART counters progress.
- Physical K0 leads to WAIT_NEUTRAL at firmwaretick1414172ms; next sampled
  state1414423ms is FAULT_LATCHED/RX_BACKLOG.251ms is sample spacing, not latency.
-1060 live samples retain inhibited1 and zero backend outputs, sampled states1/5.
  Live reads are not atomic/frozen snapshots or physical safety measurements.
- ARM/RUN, four-direction control, active release-STOP, dedicated held-boot and
  controlled disconnect/reconnect are NOT VERIFIED / NOT RUN past the blocker.
- Final state: FAULT_LATCHED, reasonRX_BACKLOG, activeGUARD32,unarmed/inhibited,
  K0released. Runtime self-reported time_faults0/missed_deadlines0; not WCET proof.

Raw serial bytes `.raw`, text and per-line host-read UTC/monotonic timestamps:
`serial/`. Two observer folders retain CLI raw words, exact ELF-derived decoding
and samples.jsonl. Per-command records include command/cwd/exit code/time/hash.
There is no raw on-wire packet capture; phase/epoch/sequence/counters and firmware
state are packet-level diagnostics. Boot/partial prefixes remain unmodified.
Operational scripts copied from /tmp are retained under `reproduction/`; do not
rerun hardware actions without current device/VM/authorization checks.

Initial offline-GDB Python request failed because this bundled GDB has no Python;
plain GDB `ptype /o` then succeeded. One later exploratory type name did not exist.
These retained offline diagnostic errors are not target/flash failures. The first
RAM read requested too few bytes; full reads/decoded evidence are separate files.

Verify the archive without hardware:

```sh
python3 docs/testing/evidence/M9_THREE_BOARD_HARDWARE/session_20261210_01/verify.py
```
