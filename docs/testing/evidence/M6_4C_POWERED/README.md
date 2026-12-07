# M6.4C powered bench evidence

Reviewed07/12/2026 · [acceptance report](../../M6_4C_DUAL_MOTOR_ENCODER_POWERED.md).
Classification is a reviewed **M6.4C — Conditional Hardware PASS**; the verifier
checks retained bytes/numeric observations, never automatically physical PASS.

## Inventory and integrity

`archive.json` embeds original UTF-8 text including ANSI/CR bytes and hex-encoded
RAM binaries from **22 directories /480 files**:239 CLI logs,185 binaries,56 JSON
reports/metadata. Frozen captures are34, not185: raw uploads and named snapshots
overlap. No executable/ELF or reconstructed experimental data is stored.

Six more originals are copied unchanged beside the archive: four PulseView PNGs,
`M6_4C_B_REVERSE.sr` and its `.pvs` settings. Total **486 original available files**.
`manifest.json` records original paths, SHA256, byte lengths and archive locations;
its archive SHA256 is
`8ce25b274bb66aec5f25d83ecd46cce8e469f8c1f921c9d008ee51a9397144a5`.
Checksums attest retained-byte integrity, not independent proof of setup provenance.

```sh
python3 docs/testing/evidence/M6_4C_POWERED/verify_archive.py
# Also compare every retained original while the source files remain available:
python3 docs/testing/evidence/M6_4C_POWERED/verify_archive.py --originals
```

Actual result:22 directories,480 embedded originals +6 assets,34 coherent frozen
snapshots,151 successful uploads/87 RAM writes verified offline. Identity ABI60401/
profile2/VM1, JSON/binary, matching request ID and separate even sequence readback,
ACK/command metadata, signed net position changes, raw wrap, disabled/fault states
and final STOP/stationary agreement are checked. Live status is not atomic.
Human motion, wiring, voltages, installed protection and VM observations are
documented separately in the report. No probe/transport is imported by the verifier.

`verification.json` retains current host result lines/counts, effective test logs'
hashes/paths, sandbox failures plus successful retries, and13-profile clean-build
results/identity comparisons. Temporary full build/host logs are referenced, not
firmware build artifacts. They are software verification, not hardware evidence.

## Phases, incomplete evidence and diagnostics

- Initial available session: A connected to TIM2, B not connected to TIM3.
  A movement counts96/−106 are meaningful; zero B is not feedback independence.
  Preliminary B/analyzer operations cannot show B TIM3 feedback.
- Dual-real session starts `boot_l8nmisxk` at ID1, ends final ID18; it includes
  B-only and four BOTH commands. Do not stitch its counts to the initial session.
  The earlier `B_FORWARD_nh0_pa6h` yields zero endpoint changes; no motion PASS
  or specific physical cause is inferred from that record alone.
- `B_REVERSE_v36ac46_` is a **non-motion diagnostic attempt**: user confirms VM
  was not reconnected, then corrected before the successful preliminary repeat.
  Its logical ACK/EXPIRED/zero errors are not proof of physical movement.
- `B_FORWARD_t7795u0d` is an additional acknowledged preliminary attempt with
  B disconnected from TIM3; physical outcome/cause is not established by its logs.
- `capture_jh84ewqh`: only ELF metadata and failed upload log. It prints `Unable
  to get core ID`, `No STM32 target found` and probe3.29V. User identifies an
  attempt before STM32 power; log alone does not establish that root cause or0V.
  No RAM binary or snapshot was produced; none is fabricated.

Missing at review: `/tmp/m64_powered_boot_4aa73a3u`,
`/tmp/m64_powered_capture_6eyhbbpl`, `/tmp/m64-powered-user-flash.AM91x4.log`,
and **`M6_4C_B_FORWARD.sr`**. The dated04/12 progress report retains previously
reviewed values/hashes but cannot replace missing original bytes. Later dual-real
boot/idle is available; flash success remains historical/user-confirmed, not
re-verified from an original flash log in this archive.

Search covered `/tmp`, repository, Downloads/Documents/Pictures, attachments and
a home filename search excluding caches/VCS/tool package directories. Reverse
raw was found at `/home/kietnt/M6_4C_B_REVERSE.sr`; no raw forward was found.
Four originals from Pictures/Screenshots dated07/12 were visually reviewed:
10:38:20 overview with activity;10:39:41 two phase-shifted traces;
10:51:05 flat overview;10:53:34 opposite phase ordering in zoomed traces.
The flat image does not independently identify the VM incident. Screenshots lack
command ACK correlation and are not analog HIGH/LOW voltage measurements. Raw
reverse ZIP/CRC and metadata (8probes,1MHz setting) are checked; it is not motor
PWM or a CPR/pulse-duration calibration. Preserve the user-reported waveform
direction observations without inventing a forward raw capture.
