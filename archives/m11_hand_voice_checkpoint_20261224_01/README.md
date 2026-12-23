# Local M11 HAND/VOICE checkpoint payload

Follows `docs/testing/EVIDENCE_RETENTION.md` and the indexed M9.2 archive policy.
Original source, successful/failed captures, readbacks, artifacts and per-sector
receipts remain at their existing paths. No deletion, move, untracking or remote
backup claim. Archive is excluded from Git objects; copy it with the Git checkout.

`payload.tar.gz`:6541files,693300022uncompressed bytes,463059514compressed bytes.
`inventory.json` binds every path/size/SHA256/mode and the archive identity.
`verification.json` records actual full temporary restore/rehash/mode checks,
30previous archives unchanged and75retained historical payloads SHA256 PASS.
`excluded_cache_paths.json.gz` is path/size-only inventory of existing nonpayload
caches; it does not qualify caches as firmware or claim they were rebuilt.
`checks_payload.tar.gz` is a1006byte independently restore-verified overlay for the
20focused host-test log produced after the main snapshot; its exact inventory and
verification are `checks_inventory.json` / `checks_verification.json`.

Verify with the existing no-overwrite tool, from repository root:

```sh
python3 -B docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/verify_archive.py \
 --inventory archives/m11_hand_voice_checkpoint_20261224_01/inventory.json \
 --report /tmp/m11_checkpoint_restore_review_new.json
```

This restores independently into a temporary directory. For payload recovery, an
explicit `--restore` must name a fresh empty directory; review/copy missing payload
paths from there. Archived pre-checkpoint source/docs are historical snapshots;
the committed Git source/docs take precedence and must not be overwritten by them.
Original paths and older archive chain remain necessary for pinned tests/deployment
tools. This checkpoint authorizes no hardware operation, firmware rebuild or push.
