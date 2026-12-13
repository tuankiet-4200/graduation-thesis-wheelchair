# B2 Motion fault correction — one FORWARD VM-OFF reproduction

12/12/2026. **Prepared only; not executed by Codex.** Operator + ChatGPT run later.
Do not use the old default B2 manifest/schema1. Every command below names the new
correction manifest/schema2. No powered phase, reset campaign, tuning or repeated retries.

1. Operator explicitly begins the hardware phase. VM physically disconnected;
   correct STM32/Hand/Bridge labels, unchanged UART/common GND, Hand released/Neutral,
   K0 released. Preserve existing captures/readbacks. No motor power for this case.
2. Verify local full hashes, then operator flash/verify/readback **VM-OFF only**:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --verify-local --manifest docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json
```

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --flash --phase vmoff --manifest docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/motion_fault_retest_flash
```

3. Keep Hand released/Neutral. Wait calibration/session/fresh disabled valid Neutral.
   If initial ICR TRANSPORT/LINK_TIMEOUT remains, K0 once only when its conditions
   hold; READY needs no K0. READY must not START. Baseline must have first_valid0,
   initialized1/profile1/version0xB2000002, output_inhibited1, STBY/CCR1/CCR2=0.
   Existing ICR transport faults do not consume the first downstream fault record.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase vmoff --seconds 20 --allow-fault 1 2 --manifest docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/motion_fault_retest_baseline
```

If first_valid is already1, initialization fails, output invariant fails, or healthy
READY cannot be established, stop and return that evidence. Do not reset-loop to erase it.

4. Start this bounded30s capture, then do **one** fresh cycle: Neutral/released≥2s →
   press/hold Neutral1s → tilt slowly to FORWARD (negative roll) and hold about1s →
   release and return Neutral. Keep encoder wheels stationary for the zero-feedback
   startup-protection case. No further gestures/K0/reset afterward. `--allow-fault4`
   records the expected Motion/Monitor fault; it never disables output checks or
   treats every fault4 as PASS.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 tools/b2_hardware.py --capture --phase vmoff --seconds 30 --interval 0.05 --allow-fault 4 --manifest docs/testing/evidence/B2_ICR/MOTION_FAULT/software_20261212_01/final_manifest.json --stlink 37FF71064E57343643E71443 --session docs/testing/evidence/B2_ICR/hardware/motion_fault_retest_forward
```

Expected evidence:

- Forward command1, authorized1/drive_permit1, request/generation/starts1,
  pi_enables2; refreshes/controls progress without new START or startup reset.
- No spurious FEEDBACK fault from a1ms evaluation-clock advance. Repeated acquisition
  IDs are valid only when their immutable data match; old sample time never changes.
- With zero feedback and no earlier legitimate fault, first_origin8 (B2_MONITOR),
  first_stage4, first_monitor_reason1 (STARTUP_FAILURE),
  first_monitor_trip_ms−first_monitor_start_ms **>=440ms**, at the first serviced
  deadline. This is target-clock evidence; do not demand an exact host timestamp.
- Any earlier B2_MOTION4 is unexpected. Preserve first_stage3 (first Motion step) or7
  (pre-apply step), first_motion_reason, first_odom_reason, first_evaluation_ms,
  first_sample_ms/id, first_speed_age/computed_age and first_motion_last_ms.
  Reason7=FEEDBACK,8=ODOMETRY,13=CLOCK; odom2=DUPLICATE,6=STALE,7=TIME_ORDER,9=DISCONTINUITY.
  Don't reinterpret them as expected440ms startup failure.
- All fault cases: auth/drive/PI off, STBY/CCRs0. first_* stays unchanged through
  cleanup and subsequent snapshots. It is the first downstream fault since init;
  K0 does not clear it. Live state may show later restriction/propagation.

The helper saves frozen78-word snapshots, raw CLI output, commands/timestamps,
readback identity and manifests. Schema1 historical58-word captures remain supported
when their old manifest is explicitly selected; do not mix layouts/images.
Capture exit0 means capture completed, not functional PASS. If there is no START,
mark that case PARTIAL/blocked; preserve it rather than making multiple candidates.

Safety/integrity failure: release Hand, keep/remove VM physically, stop the case;
do not modify firmware during testing. CLI failures have bounded timeouts and do
not trigger automatic reset retries. Host polling cannot measure tight STOP latency.
After the one cycle, keep Hand released/Neutral and send the session directory plus
operator action summary for offline closeout. B2 powered/reset-safety gates and
MOTOR-STARTUP-01 remain OPEN; this single case does not grant full B2 acceptance.
