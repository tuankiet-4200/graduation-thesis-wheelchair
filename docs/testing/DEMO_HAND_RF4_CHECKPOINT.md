# RF4 HAND local checkpoint —15 December2026

Tag: `demo-hand-rf4-observed-v2`; branch at creation: `develop`.
Commit subject: `checkpoint: preserve RF4 hand control with observed physical functionality`.

**Physical functionality observed; instrumented motor acceptance incomplete;
communication reliability limited.** This checkpoint does not grant full hardware,
safety or reliability acceptance and does not authorize another deployment/test.
Keep V1 tag `demo-hand-interactive-v1` and its original archive unchanged; V1
rollback/redeployment remains canceled. No firmware changed/rebuilt/flashed.

## Exact current firmware

Final manifest:
`docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json`
SHA256 `6316f535774e1f1ecbc0b3f8bf7bb224aed077706714f4eba744867434254025`.
The original software-build manifest's NOT FLASHED text is historical; the later
operator deployment/readback evidence below establishes deployed identity.

| Board | Bytes | Application SHA256 |
|---|---:|---|
| Hand RF4 |772608|f5dfbd47b07f862af4a60e8a2fb478f66fa37883b1618f5fa4b05d79bd468550|
| Bridge RF4 corrected |811344|d17b297147e03b3f443e7e9ecb009b12225634109a205a5d295e113c61f4e1a3|
| STM32 Option C powered profile |38092|1bfef6812cfd4ce18af778609ea82a28e7548d3b69043e16b54783f220e5e647|

Do not substitute rejected Bridge811296 or an older VM-OFF firmware profile.
RF4 payload preserves all22 artifacts listed in the final manifest, including
ELF/MAP/config/ESP bootloader/partition and the historic VM-OFF profile, plus the
retained original Bridge806384. Current restoration identities are the table above.
Build receipts/config/flags/source hashes are retained. Current board-scoped inputs
match87 Hand/86 Bridge/187 STM32 source-record hashes. No bit-identical rebuild is
claimed; exact restoration uses the preserved binaries, without rebuilding.

## Evidence and scope

- Hand `deploy_hand/flash_hand_en_2bxux`: MAC/write/full readback PASS.
- Bridge `deploy_bridge/flash_bridge_6ukaxa1o`: original failed readback preserved;
  `readback_rf4_rom_once_20261215_01/readback_bridge_pl2mf0zk`: prior chunks plus
  live missing regions FULL IDENTITY PASS. Startup/actual HAND ACK evidence retained.
- Original120s zero-incident baseline `capture_06y6734t`: capture COMPLETE,
  acceptance FAIL. Soft+1/resync+2/STOP+2, not relabeled PASS.
- `capture_tl44e_53` and `capture_gk7s9b5h`: rehearsal FAIL/INTERRUPTED retained;
  neither supplied instrumented intended motion acceptance.
- Latest passive `capture_q6y6f0tb`:289 snapshots, capture COMPLETE/admission FAIL,
  START178→178, STOP+6/soft+2/resync+6, no sampled authority/output/hard fault.
- Operator separately observed F/B/L/R correct wheel directions, Neutral STOP,
  same-dead-man-hold direction transitions and dead-man release STOP. Occasional
  unexpected STOP during motion remains unresolved. Informal85–90% impression is
  not a measured/statistical rate or synchronized instrumented motor acceptance.

Full [HAND closeout](B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md), operator JSON,
software manifests/tests, prior candidates, failed deployments and raw evidence
are preserved. No new acceptance or regression campaign performed by checkpoint.
The existing two-stage trust contract/conditional308ms analytical bound is retained;
it is not measured physical STOP latency or MCU WCET.

Only HAND/STM32 Option C/RF4 shared protocol, RF adapter/classifier/trace, relevant
host tests/build tooling and HAND deployment/evidence documents enter this commit.
Inherited firmware Voice UDPv2 support remains part of the deployed Bridge; no
new PC Voice implementation is included. Laptop-specific modified Voice fixtures,
PC runtime/microphone/VAD documents/evidence, retained PCM and startup-capture
proposal remain untouched and uncommitted. The separate Voice repo is unchanged.
`PROJECT_STATUS.md` is staged selectively; its Voice additions remain unstaged.
No `git add -A`, stash/reset/clean, discard or untracking is used.

## Local payload and integrity

Local archive (ignored by Git):
`archives/demo_hand_rf4_20261215/rf4_hand_payload.tar.gz`

- Bytes:72875659; members:18284.
- SHA256: `d905625a1c4d4bde2cf7c7885740e179cb19daa09ff19dc33c7dcf339b01a13a`.
- Tracked inventory/verifier:
  `docs/testing/evidence/DEMO_HAND_RF4/session_20261215_01/`.
- Fresh disposable restore verifies every member byte/hash and all22 artifacts.
  Generated build/work/cache files remain in place but are excluded from payload.
- V1 archive/tag identity is checked and retained. No remote/off-machine backup
  is implied. **A Git tag/clone alone does not contain the local archive.** Transfer
  both matching RF4 and V1 archives when moving this checkpoint to another machine.

Local-only audit files retain original status/diff and protected Voice hashes;
they are excluded from the checkpoint, not archived with RF4 or discarded.
Included paths are recorded in `checkpoint_scope.json` and `included_paths.txt`.

## Verify now — read/restore into a disposable directory only

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B docs/testing/evidence/DEMO_HAND_RF4/session_20261215_01/verify_archive.py
```

## Restore safely beside current work — no checkout/reset/flash

Keep VM physically disconnected. Commands below export tag contents to a fresh
folder and restore local payload; they do not alter the current branch/worktree.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
(
  set -eu
  RF4_ORIGINAL=$PWD
  RF4_RESTORE=$(mktemp -d /tmp/rf4_hand_restore_XXXXXX)
  git archive demo-hand-rf4-observed-v2 | tar -x -C "$RF4_RESTORE"
  mkdir -p "$RF4_RESTORE/archives/demo_hand_rf4_20261215"
  mkdir -p "$RF4_RESTORE/archives/demo_hand_interactive_20261214"
  cp "$RF4_ORIGINAL/archives/demo_hand_rf4_20261215/rf4_hand_payload.tar.gz" \
    "$RF4_RESTORE/archives/demo_hand_rf4_20261215/"
  cp "$RF4_ORIGINAL/archives/demo_hand_interactive_20261214/demo_hand_interactive_payload.tar.gz" \
    "$RF4_RESTORE/archives/demo_hand_interactive_20261214/"
  python3 -B "$RF4_RESTORE/docs/testing/evidence/DEMO_HAND_RF4/session_20261215_01/verify_archive.py" \
    --restore "$RF4_RESTORE" --report "$RF4_RESTORE/rf4_restore_verified.json"
  printf 'Verified RF4 source + exact artifacts: %s\n' "$RF4_RESTORE"
)
```

Hardware restoration/flashing remains a separately approved manual operation;
these commands do not access devices. The old deployment runbooks are historical,
not permission to reset, reflash or repeat any baseline/rehearsal.
