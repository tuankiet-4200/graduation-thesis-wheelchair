# M9 Physical Input / Local ACK evidence

10/12/2026 · IMPLEMENTED / HOST TESTED / BUILT.
**NOT FLASHED / NOT HARDWARE TESTED.** No device access/reset/motor command.

[Implementation and three-board VM-OFF runbook](../../M9_PHYSICAL_INPUT_ACK.md).
[verification.json](verification.json) records actual commands/cwd/exit codes,
compiler/SDK logs, resolved ESP profiles, source/test hashes and final artifacts.
13 targeted suites PASS normal + ASan/UBSan. Physical Hand fixture:12groups/1370checks;
PE4 ACK:7scenarios/32036checks per mode. All timing/IO/HAL/RF fixtures are synthetic.

Reproduction (host/build only):

```sh
python3 -B tools/verify_m9_physical_input.py
```

Hand/Bridge ESP-IDF5.4.1 builds exit0. SDK inherited BT Kconfig visible-if warnings
remain; no compiler warnings/errors in final logs. STM32F407VET6 M9_Comm_Physical
build0 errors/0 warnings; new main-only PE4 ACK, permanent output inhibit. Toolchains:
host GCC15.2.0, Xtensa14.2.0, STM32 Arm14.3.1 / CubeIDE2.2.0. No old-profile rebuild.

[Preservation manifest](preservation.json):2005 pre-existing artifact/config files
(including the accepted first M9 pair),2 metadata files and all23 original XML
configuration blocks verified unchanged. Working tree already contained the
accepted/uncommitted first M9 implementation on entry; no stage/commit/push.
New images live only in separate ignored M9 physical-input build directories.

`logs/development_cached_fixture.txt` retains an earlier failed development run:
a sanitizer executable had consumed an earlier fixture while compilation overlapped
an edit. Final physical tests force fresh compilation and PASS all7 ACK cases in
both modes. This development log is not claimed as successful verification.

Known behavior retained: ACK rotation during active Grant can cause UART recovery /
session GUARD; holding ACK cannot clear it automatically. D2/RX_BACKLOG stability
and actual three-board authorization/recovery remain hardware pending. No Safety,
Grant/Epoch or output-inhibit bypass. External Hand10k pull-up and powered GPIO
levels are not confirmed. MOTOR-STARTUP-01 remains OPEN; no powered motion.

| Target | Final artifact | Bytes | SHA-256 |
|---|---|---:|---|
| hand | `firmware/esp32_hand/build/m9_physical_inputs/wheelchair_hand_m4_2a.elf` | 7862384 | `927c1c3386a0d823d077c00f619915aba1776ec91202d7ee49980bfb2dc31082` |
| hand | `firmware/esp32_hand/build/m9_physical_inputs/wheelchair_hand_m4_2a.bin` | 774288 | `66673093a4f0e46d72b91c2cd60cc34708d935b17e16bccee343ba59eccd9d9c` |
| bridge | `firmware/esp32_bridge/build/m9_physical_inputs/wheelchair_bridge_m4_1.elf` | 7677840 | `3fbcb8bbcf9c89736db816ad88202d45d14d092a8369d0e013676d66f1cb0dd9` |
| bridge | `firmware/esp32_bridge/build/m9_physical_inputs/wheelchair_bridge_m4_1.bin` | 761920 | `f6e17d083a5772fe813c411fd6eb8e70a77ba913be2f8912ba85776816072bc6` |
| STM32F407VET6 | `firmware/stm32_controller/build/m9_physical_inputs/artifacts/STM32_GPIO_Register_M9_Comm_Physical.elf` | 1364612 | `2d48120a11629aabc9d83b68025bb24e9dc53fe216e1d1b714c696456ede346c` |
| STM32F407VET6 | `firmware/stm32_controller/build/m9_physical_inputs/artifacts/STM32_GPIO_Register_M9_Comm_Physical.bin` | 30376 | `661187b320d4994703579107e93b87cd6d6fdeae1b0451899192cd9859e02b7c` |
