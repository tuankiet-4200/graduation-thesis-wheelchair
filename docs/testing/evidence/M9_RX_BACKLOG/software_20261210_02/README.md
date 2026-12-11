# M9 RX32 V4 — final software-only evidence

**IMPLEMENTED / HOST TESTED / BUILT. Not flashed / not hardware-tested.**
[A–K report and future hardware runbook](../../../M9_RX_BACKLOG_SOFTWARE_CLOSEOUT.md).

- `verification.json`: all commands/exit codes/log hashes,204 source/test/tool
  hashes, isolated build-source hashes,39 compile commands, artifacts, protected
  files2026 and23 unchanged historical profile blocks.
- `logs/`:7 suites normal+ASan/UBSan, matrix, compiler/build/nm/layout logs,
  old hardware2210-file verifier and whitespace check. No board commands.
- `before_after.json`: exact matrix results; normal/sanitizer pairs agree.
  Repeated3.1ms dispatch means expected Safety fault, not normal-traffic PASS.
- `source/`: exact final204 source/test/tool inputs, all hash-checked.
- `artifacts/`: V4 ELF/BIN/map copies, identical to separate build destination
  `firmware/stm32_controller/build/m9_rx_backlog/software_candidate_v4/`.
- `compile_commands.txt`:39 real compiler commands, Demo1/M9_ACK1/slice32/-Os.
- `manifest.json`: SHA256/size of files in this directory, excluding manifest.

Build tag `M9_RX32_SW_CANDIDATE_VM_OFF_V4`. Native M9 diagnostics remain ON;
WB/profilers/prefault/RX trace engine remain OFF. Source count-bound is32 bytes
and one closing candidate. No MCU WCET claim; prior V3 Safety6ms remains OPEN.

Reproduce with `tools/verify_m9_rx_backlog.py` and NEW evidence/artifact paths.
Do not rerun the old verifier that overwrites accepted physical-input evidence.
