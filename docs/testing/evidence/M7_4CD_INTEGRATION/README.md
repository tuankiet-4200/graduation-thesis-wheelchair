# M7.4C/D compact software/build evidence — hardware PENDING

`verification.json` summarizes actual host/build results and pending physical gates.
`host.json` references original normal/sanitizer logs; synthetic trip timestamps are
software observations, never hardware PASS. `build.json` records exact ELF/BIN/MAP
identities and durable isolated build workspace/full log. `elf_logic.json` and
`elf_powered.json` are actual offline symbol/geometry inspections, not device reads.
`preservation.json` and `manifest.json` cover intentional changes and retained sources.
No original M7.2/M7.3 acquisition is duplicated here. Approved A/B files stay unchanged.

Reproduce essential host checks:

```sh
make -C tests/motion_fault_bench test sanitize
```

Use the [operator runbook](../../M7_4CD_MOTION_FAULT_INTEGRATION.md) for build, exact
VM-OFF flash/HOTPLUG commands and acceptance gates. Old checkers hardcode21 profiles;
new isolation checks all21 accepted configurations plus the two isolated additions.
Existing regression unit binaries were built/run directly, without editing old checks.
No hardware operation, firmware flash/reset, motor command, staging, commit or push
was performed. Stage B needs its own reviewed source-protection/readiness confirmation.
