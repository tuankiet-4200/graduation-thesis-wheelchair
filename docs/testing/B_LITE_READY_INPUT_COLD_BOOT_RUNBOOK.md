# READY input proof — new cold-boot RAM bundle

**Execution update:** operator completed `ready-input-coldboot-XnWlcGEf`. All three
reads show consistent READY1/fault0/VALID1/released1 with advancing accepted source.
Do not repeat this cold boot or RAM bundle. See [offline closeout/next phase](B_LITE_READY_INPUT_COLD_BOOT_CLOSEOUT.md).
This does not reconstruct tpnov5ld or constitute full baseline/powered acceptance.
Original preparation instructions below are retained.

Operator reports all logic power removed overnight; the live RAM that existed
during tpnov5ld is lost. This procedure obtains **new cold-boot evidence only**.
It cannot reconstruct tpnov5ld flags, its exact five soft callers or calibration.
Saved tpnov5ld raw evidence and its offline conclusions remain unchanged.

Prepared instruction, NOT executed by Codex. No firmware/helper change, build,
flash, K0, manual reset, serial console, gesture sequence or Hand4/4 retest.

## Boards, connections and one startup

Keep **motor VM physically disconnected/OFF throughout**. Battery/LM2596 is not
needed for this logic-only observation; do not enable the OUT+ VM switch. Retain
the current extra470uF-removed/VM-GND10kohm-bleeder configuration. Keep existing
UART/common GND, Hand MPU6050/GPIO27 and SWD wiring unchanged.

1. Connect/power STM32 from its existing USB logic supply and ST-LINK USB to the
   laptop. Keep the established ST-LINK SWD connection. If the board has separate
   logic and debugger USB connections, both are needed; do not assume ST-LINK alone
   supplies target logic. Do not change supply wiring.
2. Connect Bridge USB immediately afterward (ESP32 wired by UART to STM32).
   With **both STM32 and Bridge logic powered**, wait **2 seconds**. No K0 or reset.
3. Before powering Hand, rest the assembled Hand in its accepted comfortable
   Neutral pose, Dead-man released. Connect Hand USB (ESP32 with MPU6050), then
   hold it still/released for **at least8 seconds**, and remain in the same pose
   throughout the reads. Use the free hand for USB/terminal actions; support the
   controller hand so typing does not disturb boot calibration. No tilt/press.

Hand automatically attempts calibration at boot. The retained config has200ms
settle/1000ms window/3000ms attempt deadline and120ms dwell. Eight seconds allows
startup/normal settling; it is **not evidence that calibration passed**. There is
no calibration command, mapping/threshold change, or extra reset in this procedure.
Do not repeat startup if it remains IDLE/FAULT. No READY prerequisite is needed
to run the RAM command: observing the blocked state is the purpose.

## One terminal block, three RAM observations

Run after the waits above from a fresh terminal. Requires the already installed
CubeProgrammer CLI/coreutils/Python, no ESP-IDF environment or serial monitor.
The local manifest verification does not contact hardware. Each read gets one5s
deadline; a failure stops the bundle without retry. Three successful reads are
separate observations, spaced0.2s, not three recovery/baseline attempts.

```bash
(
  cd /home/kietnt/Projects/graduation-thesis-wheelchair || exit 1
  stm32_input_cli=/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI
  test -x "$stm32_input_cli" || { printf 'STOP: CubeProgrammer CLI missing\n'; exit 1; }
  input_evidence=$(mktemp -d docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest/ready-input-coldboot-XXXXXXXX) || exit 1
  printf 'Evidence: %s\n' "$input_evidence"
  date -u '+%Y-%m-%dT%H:%M:%SZ' >"$input_evidence/host_start_utc.txt"
  printf '%s\n' \
    'NEW COLD BOOT; NOT reconstruction of tpnov5ld RAM.' \
    'Required: VM physically disconnected; Hand released/Neutral; no K0/reset/gesture.' \
    'Instructed order: STM32+STLINK, Bridge, wait2s, Hand stationary/released, wait8s.' \
    'Order/waits/VM are operator actions, not measured by this command.' \
    'Expected prior-verified STM32 powered SHA256: 849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff' \
    >"$input_evidence/context.txt"
  if ! python3 -B tools/b2_policy_retest.py --verify-local \
    --manifest docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json \
    >"$input_evidence/local_manifest_check.txt" 2>&1; then
    printf 'STOP: local candidate verification failed; preserve %s\n' "$input_evidence"
    exit 1
  fi
  for sample in 1 2 3; do
    date -u '+%Y-%m-%dT%H:%M:%SZ' >"$input_evidence/ram_${sample}_utc.txt"
    if ! timeout 5s "$stm32_input_cli" \
      -c port=SWD sn=37FF71064E57343643E71443 mode=HOTPLUG freq=4000 \
      -r32 0x20000090 208 >"$input_evidence/ram_${sample}.txt" 2>&1; then
      printf 'STOP: RAM read failed; preserve %s\n' "$input_evidence"
      exit 1
    fi
    if [ "$sample" -lt 3 ]; then sleep 0.2; fi
  done
  printf 'DONE: 3 new cold-boot RAM reads saved. Keep VM OFF, Hand released; no further action.\nEvidence: %s\n' "$input_evidence"
)
```

The address/208-byte layout is verified from the exact retained STM32 powered ELF.
No target write, USART SR/DR access, halt/reset flag, flash/ROM query or ESP port
opening. Source capture is live/non-atomic and SWD is not an independent timing
trace; this bundle is not a STOP latency or full READY-baseline acceptance test.

## Offline interpretation and stop

Read `runtime.state/fault/session/seq`, release/source_released, and the last packet
type/source/session/seq/flags. Only interpret flags as current Hand input when
packet type2/source1 and runtime session/accepted sequence agree; HELLO must not be
mistaken for INVALID. Compare all three for consistency before assigning a cause.

- VALID bit1 clear: current input validity proof is absent; this alone does not
  identify calibration/pose/sensor cause.
- VALID set, flag4 NOT_RELEASED set: release qualification is absent; this alone
  does not prove GPIO wiring or an operator-held button.
- Valid released disabled report with command0, matching accepted context: expected
  central READY. Consistent IDLE despite this warrants a central-path check, not
  forcing flags. ENABLE bit2 is separate; no press/intent is requested here.
- Hard fault/no admitted Hand packet: preserve it and report; no K0/reset to make
  the probe pass. READY appearing now is evidence of this new boot only.

After DONE/failure leave VM OFF; do not start FORWARD, rerun cold boot or retest
directions. Return the printed evidence path and note any deviation from startup/
stillness. Offline review selects the smallest justified correction from the new
input proof. Existing Hand4/4 remains preserved; full B2/powered/MOTOR-STARTUP-01 OPEN.
