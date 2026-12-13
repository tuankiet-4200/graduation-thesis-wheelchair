# Hand V2 — readback-only resume

13December2026. VM physically disconnected. **The Hand write already PASSED**;
do not repeat `--flash-hand-only`, `write_flash`, erase or peer programming.
**Historical preparation, now completed:** `readback_hand_z7oe4e6e` has full SHA256
PASS for all3 artifacts. Do not repeat the read command below. Continue only the
[powered bench physical preflight](B_LITE_POWERED_BENCH_RUNBOOK.md); final Hand Mount V2 mapping is now accepted4/4, no additional Hand retest.

## Confirmed original evidence

`hardware/comm_recovery_retest/final_hand_mount_v2_revalidation/flash_hand_ysa9i_s_/`
under `docs/testing/evidence/B_LITE/` is preserved byte-for-byte.
Offline checks confirm:

- Manifest SHA256 `12cb340f838e79f7901e06ca31e65174fc0eb06a32e50dc22fb83395ac254204`,
  correct Hand MAC `38:18:2b:2e:e9:d4`, one write exit0 with exact candidate paths/
  offsets/counts and all three esptool hash confirmations. Write baud38400.
- Bootloader25984 bytes at0x1000 and two65536-byte application chunks at0x10000/
  0x20000 equal the expected artifact bytes. Reuse total157056 bytes.
- Failed read at0x30000 exited2 after receiving65568 instead of65536. Its entire
  payload is excluded; no truncation. The131072-byte partial application aggregate
  is not treated as a complete readback.

## Exact operator command

Keep mounted Hand Neutral and button released; no other console owns the port.
The helper independently checks prior write/MAC/manifest, verifies reusable bytes,
then checks live Hand MAC before reading. Its only serial operations are
`read_mac` and bounded `read_flash`, always Hand-only. Neither STM32 nor Bridge
is contacted. Esptool connect/read can reset Hand; this is not a no-reset capture.

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/b2_policy_retest.py --resume-hand-readback \
  --manifest docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json \
  --readback-from docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_v2_revalidation/flash_hand_ysa9i_s_ \
  --esp-baud 38400 --esp-timeout 300 --esp-read-chunk 32768 \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_v2_revalidation
```

New unique `readback_hand_<random>/`; original files are never overwritten.
All new reads≤32768bytes, timeout300s per process, no automatic retries/fallback.
It reads the missing3072-byte partition table at0x8000 first, then missing app from
0x30000 in32KiB chunks, with a shorter last chunk. No successful prefix is re-read.
Every new chunk must match both exact length and expected artifact bytes before it
enters the reusable cache; an oversized exit0 result is also rejected, never trimmed.

On failure/timeout/MAC/hash mismatch: stop, VM stays OFF, keep printed directory.
Verified chunks are durably checkpointed in `readback_state.json`. For a later
operator-approved resume, use the same command with **only `--readback-from`
changed to that latest `readback_hand_...` directory**. It contains validated copies
of the original prefix plus all newly completed chunks and references the original
successful write. Do not re-run from the original directory and discard progress.
Do not reflash or reset other boards to mask a failed read.

## Completion evidence and current gate

Each artifact is reconstructed contiguously without padding and checked by full
SHA256 using the existing filenames:

| Artifact | Full readback file | Required bytes |
|---|---|---:|
| Bootloader | `hand_0x1000_readback.bin` | 25984 |
| Partition table | `hand_0x8000_readback.bin` | 3072 |
| Application | `hand_0x10000_readback.bin` | 770784 |

Application SHA256:
`de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761`.
Boot/partition hashes must match the unchanged current candidate manifest too.

`result.json` distinguishes `write_status=PASS (verified prior write)` from
`readback_status=FULL READBACK PASS`; `write_performed=false`, `erase_performed=false`.
Composite status `HAND MAC/FLASH/FULL READBACK PASS` and completed ESP list`hand`
combine the prior write with the verified full readbacks, not a new write in this
session. Partial sessions never receive full-readback PASS. Command logs, checkpoint,
full files and `operator_manifest.json` SHA inventory preserve provenance.

Only after full PASS, keep actual comfortable Neutral/released8s after the final
esptool boot, then follow the existing [20s Neutral/button and114s independent
four-direction VM-OFF revalidation](B_LITE_HAND_MOUNT_V2_RETEST_RUNBOOK.md#3-one20s-neutralbutton-check-on-the-new-manifest).
Return original write plus new full-readback directories for combined acceptance.
Image verification alone is not control Hardware PASS or powered admission.

Prepared/host-tested only:14 new resume tests +50 existing helper tests PASS,
including no-write/erase dispatch, exact retained chunks, all full SHA256 checks,
failed/oversized/mismatching reads, timeout, wrong MAC/manifest, evidence tampering,
partial-session resume and original-file preservation. No firmware/source artifact
change, build, device access, flash or commit/push by Codex. Prior write PASS is
verified offline; missing live readbacks remain pending.
