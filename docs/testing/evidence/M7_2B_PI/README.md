# M7.2B software verification evidence

08/12/2026. CODE/HOST/BUILD VERIFIED only; no hardware interaction.
`verification.json` contains30-suite normal/sanitizer results,16 offline helper
tests,19 STM32 builds,artifact hashes,ABI/RAM/symbol sizes and preservation checks.
`logs/*.log.txt` retain exact initial/final build and host output bytes. Initial
native-enum ABI assertions and sandbox LSan/UDP failures are retained together with
successful fixes/retries. No device,flash or movement logs exist for this task.

New bench runtime fake VM0:21611 /fake VM1:17319 checks per target; accepted PI
20cases/1956944checks retained. All17 old loadable images match baseline;four
hardware-tested ELFs and powered speed BIN are preserved. New binaries are ignored
build outputs,not hardware evidence. No synthetic plant model or hardware PASS.

[Design/results](../../M7_2B_PI_BENCH.md) ·
[future staged runbook](../../M7_2B_PI_HARDWARE_RUNBOOK.md).
