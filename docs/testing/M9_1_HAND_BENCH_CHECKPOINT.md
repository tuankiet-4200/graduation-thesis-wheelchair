# M9.1 — Hand bench checkpoint, 13 December 2026

Operator-authorized local checkpoint on `develop`, before M9.2 implementation.
Commit message: `feat(m9.1): checkpoint hand four-direction motion and deadman stop`.
Annotated tag: `m9.1-hand-bench-verified`. Resolve its commit with
`git rev-parse 'm9.1-hand-bench-verified^{commit}'`; no push is authorized.

## Acceptance boundary

Actual wireless Hand-controlled motor motion in FORWARD, BACKWARD, LEFT and RIGHT
is observed and supported by saved START/targets/PWM/encoder evidence. Independent
Dead-man release STOP has scoped Hardware PASS on the secured, unloaded,
wheels-off-ground bench. The operator confirmed release while holding the gesture,
VM ON until both wheels stopped, then cutoff. See the
[four-direction closeout](B_LITE_M9_1_FOUR_DIRECTION_MOTION_CLOSEOUT.md) and
[STOP closeout](B_LITE_DEADMAN_STOP_HARDWARE_CLOSEOUT.md).

Original FAIL/interrupted captures remain unchanged, including the late idle
communication incident after the accepted STOP. The operator's YES YES statement
is a separate, hash-linked addendum; it is not inserted into original raw logs.
No physical release-to-PWM stopping latency is claimed from sampled SWD intervals.

| Gate | Status at checkpoint |
|---|---|
| Hand Mount V2 logical mapping / Neutral / button | Hardware PASS within recorded VM-OFF scope |
| Actual Hand motor motion, four directions | Hardware observed/confirmed on unloaded bench |
| Independent Dead-man release STOP | Scoped bench Hardware PASS |
| Active communication loss / reconnect / held no-auto-resume | PENDING / DEFERRED |
| Other incomplete active Neutral / INVALID / reset safety cases | Remain OPEN within their recorded scopes |
| Ground motion / standalone acceptance / full B2 | NOT ACCEPTED / OPEN |
| MOTOR-STARTUP-01 | OPEN |
| M9.2 Voice integration | Review only; implementation NOT STARTED |

This checkpoint changes no firmware, safety deadline, build configuration or
hardware state. It reuses recorded host tests, builds, flash/readbacks and hardware
results, rather than running them again. Fuse/current-limit unknowns and recurring
communication availability limitations are not certified away by the milestone.

## Exact deployed candidate and provenance

Current combined [manifest](evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json)
SHA256: `a75df329b11b779aa13ba97387ca3d0dc61365fa33be1297d7d25ddc3e6ec559`.
Wire3; diagnostic snapshot v3 (`0xB2000003`), 88 words / 352 bytes.

| Firmware | Bytes | Application/BIN SHA256 |
|---|---:|---|
| Hand Mount V2 | 770784 | `de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761` |
| Bridge UART recovery | 757728 | `212efe88651f4ea6b468b1fbdcd88676f0177d934d2659465dc125aa358cd7c2` |
| STM32 powered | 34156 | `849f71505b561a0295e77b8e787ff938513d9ef29564fc9482f193ca294b66ff` |
| STM32 VM-OFF | 33984 | `1cb0ccaf792c4ee4208e58b04e4a858d42d173be9fdf0001e39725b74bb98e24` |

The archive includes all 22 selected artifact/configuration records, including
ESP bootloader/partition images, sdkconfig/header/flasher arguments, ELF/map and
both STM32 profiles. Existing manifests preserve build configurations, source
hashes, test results and readback provenance. Implementation, host-test, build,
flash and scoped hardware verification remain distinct levels of evidence.

## Git content and retained local payload

Git records production source/configuration, reusable helpers/tests, manifests,
verification summaries, closeouts, status/roadmap and the checkpoint inventories.
The pre-existing B2 Motion/Policy C/ORE work is included explicitly as dependency
history for the current B-Lite core/platform adapter and tests. No separate Voice
repository or new M9.2 implementation is included.

Raw CLI logs, JSONL captures, readback binaries, compiled artifacts and rollback
copies remain at their original paths and in the local archive below, following
the [retention policy](EVIDENCE_RETENTION.md) and existing B1 archive mechanism.
No originals were deleted, moved or untracked. Both successful and unsuccessful
campaigns are retained; the [campaign supplement](evidence/M9_1_CHECKPOINT/session_20261213_01/campaign_index.json)
indexes their original results without rewriting them.

| Local ignored archive | Bytes | SHA256 |
|---|---:|---|
| `archives/m9_1_hand_bench_20261213/m9_1_evidence_firmware.tar.gz` | 74983989 | `6d537139c49367aa8705f8b5944de24f2a8db0e5aa230529d745d6712b5882d9` |
| `archives/b1_icr_checkpoint_20261211/b1_evidence_firmware.tar.gz` | 65400128 | `e502b6e9b41a742e60e8f0ff8144933f9930340e6cfcc57358a5e4a1766e621c` |
| `archives/m9_before_icr_20261211/m9_sources_tests_evidence_firmware.tar.gz` | 215795449 | `e9e00acdcaa6ac7147ccd496c9eec572e232d3e2b7c8c52b0b94c4be689de781` |

The new archive contains 25,892 files / 363,534,444 uncompressed bytes from the
B2_ICR and B_LITE evidence trees. Its
[inventory](evidence/M9_1_CHECKPOINT/session_20261213_01/archive_inventory.json)
hashes every member at its original repository-relative path. The
[cache inventory](evidence/M9_1_CHECKPOINT/session_20261213_01/excluded_cache.json)
identifies 12,499 excluded cache/intermediate files, left locally intact. Generated
build caches and unrelated temporary files are outside the commit/archive payload.

**A Git clone alone does not contain these binary/raw payloads.** Copy the matching
three local archives alongside the checkout when transferring it. This checkpoint
provides local restore verification, not an off-machine or remote backup.

## Offline restore verification

The [verification receipt](evidence/M9_1_CHECKPOINT/session_20261213_01/archive_verification.json)
records a full restore to a disposable directory, rehash of all 25,892 members,
verification of the 22 selected artifacts and both historical archive hashes,
and unchanged original files. No build/device access is involved.

From a checkout with the matching archives present, verify using a disposable copy:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B docs/testing/evidence/M9_1_CHECKPOINT/session_20261213_01/verify_archive.py
```

To retain a restored copy, choose a new destination:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B docs/testing/evidence/M9_1_CHECKPOINT/session_20261213_01/verify_archive.py \
  --restore /tmp/m9_1_restored
```

In a separate fresh checkout, `--restore .` restores missing M9.1/B2/B-Lite payload
at its original paths; an existing conflicting file or symlink causes failure,
never overwrite. Historical M9/B1 payload uses its retained
[B1 restore instructions](B1_ICR_EVIDENCE_ARCHIVE.md). Old campaign checks may pin
their original HEAD/document hashes; do not rewrite historical results to match
the new checkpoint. Use the checkpoint verifier for payload integrity.

Pre-checkpoint working-tree hashes, credential review and the final staging audit
are retained under `evidence/M9_1_CHECKPOINT/session_20261213_01/`. Credentials and
build caches are not introduced into Git. Stop at this tag; M9.2 requires the next
separately authorized task.
