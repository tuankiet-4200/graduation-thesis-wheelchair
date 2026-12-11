# M9 Hand input / RF control — software evidence

10/12/2026, base `9cb448cf9207a9c22be73265051849882dacc8c2`.
**IMPLEMENTED / HOST TESTED / BUILT; NOT FLASHED / NOT HARDWARE TESTED.**

[Report and next hardware runbook](../../M9_HAND_CONTROL_INPUT_RF.md).
[Machine evidence](verification.json) records19 actual commands, all exit0,
11 focused suites normal+ASan/UBSan, two ESP-IDF5.4.1/esp32 control builds,
resolved configuration, required ELF symbols,146 source/test/profile hashes and
firmware identities. Actual compiler/SDK output is retained under `logs/`.
New adapter:8groups/808checks per mode, including the actual Bridge Core UART
roundtrip with synthetic grants/operator edges and STOP superseding REPORT.

```sh
python3 tools/verify_m9_hand_control.py
```

Host GCC15.2.0; target GCC14.2.0 (`esp-14.2.0_20241119`), ESP-IDFv5.4.1.
Inherited SDK BT Kconfig `visible if` warning remains; no compiler warnings/errors
in final control build logs. No device access/flash/monitor commands executed.
Build-log flash suggestions are ESP-IDF output, not actions performed.

| New application | BIN bytes | SHA-256 |
|---|---:|---|
| Hand `build/m9_hand_control/wheelchair_hand_m4_2a.bin` |770560|`02da495376406f4685b6cecd494357d19af2d377594f938fc0418b61dccdfa13`|
| Bridge `build/m9_hand_control/wheelchair_bridge_m4_1.bin` |761920|`f93509a530b8bf9f35de22a4e719d689e366adab916f86a7c99b3f0a935b280d`|

ELF, bootloader and partition identities are in verification.json. Basenames
retain old project names; use the M9 directory, resolved profile and hashes.
New artifacts stay in ignored build directories, separate from accepted images.

[Preservation manifest](preserved_esp32_artifacts.json):269 existing ESP32
ELF/BIN/SDKCONFIG files outside M9 dirs captured while only isolated new M9 builds
were writing; all rechecked unchanged at final verification. This is scoped
preservation, not a new historical hardware or whole-repository audit.

Firmware operator binding remains all false by user decision; real neutral
REPORT can flow on STM32 Grants, directional REPORT cannot be authorized yet.
Host ARM/enable/STOP fixtures do not implement physical inputs. Local STM32 ACK,
D2 bounded recovery/RX_BACKLOG stability and full RF control lifecycle remain
unverified. Observation profiles/evidence and STM32 firmware are unchanged.
