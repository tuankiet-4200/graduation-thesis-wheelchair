# New cold-boot RAM: READY and release proof observed

Operator bundle `ready-input-coldboot-XnWlcGEf`,13 December2026. Three208-byte RAM
reads decoded offline using the retained powered ELF layout. No new Codex device
access, firmware/helper change, build, flash, reset, K0 or gesture/test action.

| Field | Read1 | Read2 | Read3 |
|---|---:|---:|---:|
| Target tick(ms) |47960 |48222 |48470 |
| State / fault |READY1 /0 |READY1 /0 |READY1 /0 |
| Packet type/source |COMMAND2 /HAND1 |2 /1 |2 /1 |
| Flags |0x01 |0x01 |0x01 |
| VALID / ENABLE / NOT_RELEASED |1 /0 /0 |1 /0 /0 |1 /0 /0 |
| released / source_released |1 /1 |1 /1 |1 /1 |
| Accepted sequence / count |956 /956 |969 /969 |981 /981 |
| RX bytes |76201 |76985 |77671 |
| Receive / beacon age(ms) |9 /81 |7 /31 |14 /86 |
| Packet sensor age(ms) |19 |19 |19 |

All last packets match runtime session, Bridge/Hand IDs, accepted sequence and
beacon; they are not HELLO or unaccepted reports. Publication is even and equals
2×loops in each read. Semantic consistency supports interpretation, but these
are live non-atomic reads, not frozen snapshots or a formal timing trace.

Intent/command/authorization/START0, output_inhibited1; have_rx/have_seq1,
comm_hold/comm_saved_rx/comm_incident0; recoveries/hard0. New session is
`b112c4ab:1fffd2e0`, unchanged throughout. Delta over510ms: accepted/sequence+25,
RX+1470, loops+457; UART/parser/overflow/STOP/soft/resync/hard/recovery deltas0.
UART553, parser1 (PARTIAL reason4 at tick1896), STOP225 and soft1/resync1 are
historical since this boot, not newly observed incidents during the bundle.
Their original startup callers are not reconstructed from these three reads.

CLI's `Reset mode: Software reset` banner is a configured-mode display, not proof
that it reset the MCU. Logs show Hot Plug, while tick/loops/publication progress
and all boot IDs remain unchanged. No reset is observed during the reads.

## Conclusion and limits

**Current cold-boot VALID/release→READY predicate is satisfied. No READY firmware
correction, Hand threshold change or Hand4/4 retest is justified by this result.**
This is a new boot/calibration/context. It cannot identify the missing flags or
the exact five soft callers in tpnov5ld, whose RAM was lost. Do not relabel that
failed capture PASS or claim an electrical/UART root cause has been fixed.
Wire command0 alone does not identify classifier Neutral or Hand qualification q;
the existing fresh-intent gate must still verify the next real Neutral press.

The observed span is510ms, not the2s live baseline requirement. This RAM object
does not include actual STBY/CCRs/drive/PI snapshot fields. Therefore this is
**READY/input proof observed**, not full baseline, powered admission or motor
hardware acceptance. Existing Hand4/4 remains preserved; full B2/active STOP/loss/
reset/powered safety and MOTOR-STARTUP-01 remain OPEN.

## One next separately started operator phase

End the RAM step with VM OFF and Hand released/Neutral. Keep USB/wiring/current
firmware unchanged; no additional cold boot/reset/calibration or standalone Hand/
baseline campaign. A next bounded powered bench phase may reuse the already
prepared `first-forward` command below, under the accepted fixture/cutoff/physical
preflight and current capacitor/bleeder configuration. This is a prepared next
phase, not motion performed or authorized automatically by these RAM reads.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b_lite_powered_bench.py first-forward \
  --vm-off-confirmed \
  --preflight docs/testing/evidence/B_LITE/hardware/powered_bench/preflight_20261213_01.json \
  --manifest docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json \
  --session docs/testing/evidence/B_LITE/hardware/powered_bench/bridge_uart_recovery_retest
```

It establishes fresh same-capture VM-OFF READY/source/output inhibition first;
historical RAM/Hand/baseline evidence never skips that gate. Only its later
ENABLE_VM/Enter and verified fresh Neutral intent cues can proceed to FORWARD.
No K0 is needed for the observed fault0. If a K0 cue/new hard fault appears in
this next phase, keep VM OFF/stop and preserve evidence rather than clearing a
new failure. Session/hold/error/unsafe output at VM ON: release/cut VM and stop,
no reset/retry. Operator remains at the physical cutoff, cutting after about1s
actual wheel rotation or earlier on cue/abnormality; no reaction to RUNNING within
440ms is required. Other acceptance details remain in the existing bench runbook.

[Offline decoded fields/hashes](evidence/B_LITE/ready_input_cold_boot_closeout_20261213_01/verification.json).
