# M9 ACK diagnostic D1 — software-only, 11/12/2026

**IMPLEMENTED / HOST TESTED / BUILT — diagnostic only; NOT FLASHED.**
[Closeout / flow / hardware plan](../../../M9_ACK_SOFTWARE_CLOSEOUT.md).
V5 physical ACK rejection/cancellation cause remains unconfirmed; no Safety,
Grant/Epoch,TTL80,RX32,safe-point or deadline correction was made.

- `verification.json`:209 reviewed source/test/tool hashes,exact commands/results,
  39 compiler invocations,compiler flags,new artifacts and2032 protected hashes.
- `source/`, `before/`, `before_sha256.json`, `git_diff_before.patch`: current D1
  inputs and pre-phase V5 baseline; old uncommitted implementation preserved.
- `logs/`:6 related host suites normal+ASan/UBSan,isolated M9 build,old archive
  verification. `bootstrap01` documents an early host orchestration error before
  tests/build; preliminary logs retained separately.
- `host_reproduction_extract.txt`:stale176 staged-vs-live rejection and20-phase
  normal-stream cases. Clock/IRQ/gate costs are synthetic,not MCU measurements.
- `codecheck.json`, `codecheck/`, `codecheck_reproduction.py`:32 feature-OFF ARM
  Safety text sections and2 feature-ON critical functions byte-identical to V5;
  not a linked-address or execution-time claim.
- `artifacts/`, `compile_commands.txt`, `symbols_sized.txt`, `logs/layouts.txt`,
  `size.txt`:D1 ELF/BIN/map,first-snapshot RAM schema and identities.
- `ACK_threshold_history.txt`:Git M2 source defining80ms from GE_TTL_MS.
- `before_after.json`:scope,model outcomes,V5-vs-D1 sizes and unchanged guards.
- `protected_artifacts.json`, `preservation.json`, `git_status_*`:V5 and all old
  artifacts/configs preserved;23 historical profiles intact,index empty.

`g_sf_ack_diag` is observation only. First snapshots freeze; edge reject mask,
terminal cancel enum and RC retry reason have different namespaces. Read the
decoder notes in closeout section I. Physical/input/neutral counters accumulate;
candidate prepare/retry/terminal counters track the **first M2 edge attempt**,
so subsequent attempts cannot be diagnosed from them. Use one physical press
per clean diagnostic boot. Do not write RAM to clear snapshots or request ACK.

All timestamps captured on future MCU are existing HAL-ms decision/debounce
times,not electrical contact time. No board/serial/ST-LINK/reset/flash or operator
hardware action occurred in this software phase. Only verifier below is offline:

```sh
python3 docs/testing/evidence/M9_ACK/software_20261211_01/verify.py
```

To reproduce software independently,choose NEW evidence/artifact directories:

```sh
python3 tools/verify_m9_ack.py --evidence <new-repo-evidence-directory> --artifacts <new-repo-artifact-directory>
```

That workflow runs host tests and local compiler only; it never flashes. Original
V5 software/hardware/UART/retest archives remain sealed and unchanged.
