# Corrected Bridge deployed — VM-OFF IDLE and five soft incidents

**Operator continuation:** all boards were powered off overnight, so the RAM from
tpnov5ld is gone. Follow the [new cold-boot RAM instructions](B_LITE_READY_INPUT_COLD_BOOT_RUNBOOK.md)
instead of treating a new dump as tpnov5ld input evidence. No firmware/helper change;
historical analysis and the original proposed command below remain preserved.

13 December2026, develop. Offline review only: no firmware/helper change, build,
flash/reset, board access or new capture by Codex. No additional hardware helper.

## Verified scope and hardware

Bridge `flash_bridge_1kaew5vt`: exact MAC38:3e:51:cb:11:dc,28 command logs/hashes,
bootloader/partition/application full readbacks independently verified. App757728,
SHA212efe88651f4ea6b468b1fbdcd88676f0177d934d2659465dc125aa358cd7c2 matches
the current BRIDGE_UART_RECOVERY manifest. This is deployment PASS, not complete
communication-recovery hardware acceptance.

`vm-on-check_tpnov5ld/capture_on_ygugf`:231 raw snapshots re-decoded and inventories/
exact powered STM32 readback verified. Tick319538→349900 (30362ms), RX+88283 bytes
(2907.68B/s), accepted sequence progresses within each epoch. All samples IDLE0/
fault0, backend0, intent/command/START/generation/authority/drive/PI/duty/STBY/CCRs0.
UART413 unchanged, parser/overflow0; STOP count1 unchanged; hard0/recoveries0.
Soft/resync27→32, session high1087543134 fixed, low469712622→627. No runtime reset.
Only cue `wait`; phase VM_OFF_RECOVERY/WAIT_READY, no ENABLE_VM/press/direction.

Operator confirms **this capture VM physically disconnected, measured0V**. The
preceding VM-already-ON start is invalid as an OFF-start admission test and must
not be treated as this capture or a successful VM transition. The helper cannot
measure VM; profile2 identifies the powered firmware, not physical power state.
These five incidents therefore do not require a VM-switch edge. This does not
disprove an electrical contribution in older, different episodes.

Updated operator configuration: extra470uF removed;10kohm bleeder VM–GND added;
switch remains OUT+ LM2596. This bleeder is distinct from the historical STBY
pull-down. No unreported local bypass inventory or new ON voltage is invented.
[Current hardware record](evidence/B_LITE/hardware/powered_bench/hardware_configuration_20261213_02.json)
and preflight notes updated; previous preflight bytes preserved in review evidence.
Historical physical review flags are not new powered acceptance.

## All five incident intervals

Times are target milliseconds. Ages are at the first changed snapshot, **not a
recorded trip timestamp**. Saved fields remain historical once resync clears hold.

| # / sample | Previous→first changed tick | Saved RX / beacon | Ages RX/beacon | First resync tick | Trigger conclusion |
|---|---|---|---|---|---|
|1 /9 |320603→320733 |320649 /320566 |84/167ms |320859 |Beacon160 expiry possible; an earlier local20ms guard cannot be excluded |
|2 /50 |326010→326133 |326018 /325929 |115/204ms |326133 |Already resynced in this sample;204ms is historical. Beacon expiry or earlier local guard unresolved |
|3 /52 |326250→326371 |326333 /326255 |38/116ms |326491 |Source200/beacon160 expiry excluded: local STM32 service/queued-byte guard class |
|4 /153 |339604→339724 |339672 /339602 |52/122ms |339872 |Same local guard class;120ms admission limit is not the160ms liveness deadline |
|5 /213 |347489→347635 |347482 /347406 |153/229ms |347776 |Beacon160 expiry possible; an earlier local guard cannot be excluded |

Receive200ms expiry is excluded for all five by the preserved proof and upper
bound on the incident time. For3/4, even the beacon160 deadline is later than the
observed active hold. In the current adapter, service gap>20ms (`icr_stm32.c:178`)
and queued-byte age>20ms (`:203`) call `icr_comm_interrupt` without UART/parser
counters or STOP packets. Schema/parser/capacity and failed UART re-arm take their
counted/hard paths. Normal HAL line errors invoke the counted error callback;
counter413 does not change. Both guard paths remain possible; v3 records neither
the caller nor the trip time. Host `stale-service` normal/sanitizer executions of
the unchanged actual STM32 adapter reproduce this guard class,2 PASS runs only.

All STOP receptions increment `icr_stops`, including idle STOP, so no received
Bridge/Hand STOP explains these transitions. Peer identity change alone and gesture
invalidity do not increment soft. Bridge line-error STOP would use the same STOP
counter if delivered; no Bridge event log is available to exclude a lost upstream
STOP/other upstream event absolutely. Do not label any one of these five as a
proved Bridge UART error, RF outage, specific host/SWD pause or exact scheduling
caller.1/2/5 cannot be uniquely attributed from these fields.

## Why successful resync still does not admit READY

Resync proves current-session/schema/sequence/beacon admission, **not VALID or
released input**. After resync3, one same-session, hold-free sampled interval lasts
**13113ms**, sequence4→653; every sample still IDLE. Five renewals cannot by
themselves explain this failure of a2s READY gate. A longer30s timeout is not a fix.

`icr_lite.c:96–108` updates RX/sequence and clears hold before checking VALID. With
no authority/intent/fault, READY then requires a report satisfying:

```c
(p->flags & ICR_VALID) && !(p->flags & ICR_ENABLE)
&& !(p->flags & ICR_PRESS) && p->command == 0
```

INVALID reports, VALID-but-not-release-qualified reports, and held ENABLE rejected
for missing release can all advance source counters while leaving IDLE/intent0.
Inactive command0 is not proof of classifier Neutral. Normal valid direction
classification alone also need not explain IDLE: VALID released inactive reports
can establish central READY, while Hand separately enforces Neutral before press.
K0 with fault0 cannot fix this. No stuck communication hold is present in the long
free interval. Brief input transitions between host samples cannot be excluded.

The capture has no accepted flags, release booleans, classifier/calibration/raw/
debounced button diagnostics; operator confirms no same-run Hand log exists.
Therefore exact input cause (INVALID versus missing release/held state) is still
unobserved. **Two issues are distinguished:** local soft revocations (3/4 proved
guard class), and missing stable VALID/release admission. Removing a guard cannot
be claimed to fix READY; forcing VALID/release or relaxing freshness would bypass
the required safety proof. No firmware correction is justified for that predicate
until its false input bit is observed. Do not retune thresholds or blame operator.

## Exactly one next action — existing RAM diagnostics, no Hand retest

Keep VM physically OFF/0V and Hand released at its accepted pose; no K0, gesture,
USB reopen, calibration, reset or reflash. Obtain **one bounded bundle of three
ordinary RAM reads** with the existing CubeProgrammer CLI. No new helper/script
file, firmware, snapshot schema or UART register read is required.

Address0x20000090/208 bytes comes from DWARF in the exact verified powered ELF,
not an assumed layout. It includes `g_icr_stm32.runtime` and `last_packet`. Packet
base0x20000120, flags0x20000148; runtime source_released0x20000118. Type/source are
bytes38/39 in the packet, flags/command bytes40/41. Use COMMAND/type2 + HAND/source1
and matching runtime session/accepted sequence when interpreting packet flags.
These live reads are not atomic/frozen or STOP timing evidence; compare consistency
across the three observations. HELLO must not be mistaken for an INVALID Hand report.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
stm32_input_cli=/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI
input_evidence=$(mktemp -d docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest/ready-input-XXXXXXXX)
for sample in 1 2 3; do
  if ! timeout 5s "$stm32_input_cli" -c port=SWD sn=37FF71064E57343643E71443 mode=HOTPLUG freq=4000 -r32 0x20000090 208 >"$input_evidence/ram_$sample.txt" 2>&1; then
    printf 'STOP: RAM read failed; preserve %s\n' "$input_evidence"
    break
  fi
done
printf 'Evidence: %s\n' "$input_evidence"
```

This touches neither USART SR/DR nor motion/configuration memory; no target write,
halt/reset flag, serial port or automatic retry. Each read is a separate observation,
and any failure stops the bundle. No firmware/helper source changed in this review.

The missing bit determines the smallest correction: source INVALID or release
qualification must be resolved at its producer; a consistent accepted VALID/released
report remaining IDLE would instead justify a narrowly scoped central admission
investigation. This is one missing-observation step, not permission to run both
branches, another baseline or a helper/architecture campaign. Powered motion remains
BLOCKED; full B2/MOTOR-STARTUP-01 OPEN. No commit/push.

[Verification/incident table/ELF layout/host reproduction](evidence/B_LITE/bridge_recovery_vmoff_review_20261213_01/).
