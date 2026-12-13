# Hand Mount V2 — operator-friendly mapping closeout

**Historical3/4 checkpoint; superseded by [final4/4 Hardware PASS](B_LITE_HAND_MOUNT_V2_HARDWARE_CLOSEOUT.md). RIGHT is now accepted; do not rerun the former next action.**

13 December 2026. Offline review and tooling only; no device access, firmware
change, rebuild, flash or reset. Current manifest stays
`evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json` (SHA256
`12cb340f838e79f7901e06ca31e65174fc0eb06a32e50dc22fb83395ac254204`). Hand application
770784 bytes, SHA256 `de743027cc15e32ae51e738a38a8ddfbed1ac6405e46f2664eb2c43f55e62761`.
Bridge/STM32 identities and wire3/snapshotv3 unchanged. Previous-mount4/4 PASS is
preserved separately; it is not substituted for the new mounting's results.

## Independent hardware verdicts from saved raw evidence

All paths below are under
`evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_v2_revalidation/`.

| Direction | New-mount verdict | Qualified raw snapshots | Wheel targets right/left |
|---|---|---:|---|
| FORWARD | Logical mapping Hardware PASS |3 in `f2y8dsse/capture_i9j1it2m`,4 in `smnvxzgx/capture_8qmudtzt` |+30/+30 RPM |
| BACKWARD | Logical mapping Hardware PASS |4 in `smnvxzgx/capture_8qmudtzt` |−30/−30 RPM |
| LEFT | Logical mapping Hardware PASS |3 in `smnvxzgx/capture_8qmudtzt` |+30/−30 RPM |
| RIGHT | NOT EXERCISED; blocked before START |0 | Not established |

The full directory prefixes are `hand-functional_f2y8dsse` and
`hand-functional_smnvxzgx`. A qualified atomic snapshot supplies all of: firmware-
validated fresh Neutral intent after an independent released press gate, same
session and advancing accepted sequence/RX, new starts/generation/request,
ICR RUNNING/authorized/drive1, fault0, correct command and motion state/reason
STARTED, exact wheel targets, feedback valid and PI mask3. VM-OFF inhibit1,
STBY/CCRs0 also hold. Verdicts use this complete evidence, not direction/START cues.

FORWARD START ticks:16167260 (starts/gen/request1),16206115 (2).
BACKWARD START16234518 (3); LEFT START16262594 (4). FORWARD first qualified sampled
ticks16167337/16206130; BACKWARD16234528; LEFT16262690. The latter capture retained
the already-established immutable first-fault record through subsequent recoveries.

`hand-functional_nye110w2/capture_s1o3xlxz`:433 snapshots, no START; all directions
NOT EXERCISED there. `f2y8dsse`:273 snapshots, FORWARD PASS despite interruption;
other directions NOT EXERCISED. `smnvxzgx`:794 snapshots, three mapping PASS results
remain valid despite final fresh-intent failure. RIGHT press cue tick16284527 was
followed by comm_soft190 at16285858; there was no RIGHT direction cue/new START.
This supports lost intent before exercise, not a RIGHT mapping failure or a
physical RF root-cause conclusion.

Across these captures RX advances+167776/+105953/+310415 bytes; UART/parser/overflow
deltas are0 in each. Soft/resync deltas3/4,0/0,4/6; hard deltas0 throughout. All1500
snapshots were re-decoded from saved CLI dumps and checked for VM-OFF output safety;
each final sample is inhibited. Capture inventories, CLI hashes, current-manifest
hashes and STM3233984-byte full readback identity match. Interrupted overall
procedures are not full acceptance; their independent coherent mapping evidence
is usable. Expected440ms zero-feedback startup faults do not prove independent
STOP, actual motor direction or active loss/reset safety.

`readback_hand_z7oe4e6e`: original correct-MAC write PASS and all three complete
readback hashes PASS (bootloader25984, partition3072, app770784 bytes). No reread
is needed. `hand_console_20261212_194909_jqu3lkxc`:39 Neutral rows, operator-missed
cue means button procedure PARTIAL. `hand_console_20261212_194937_q7lhc761`:40/40
Neutral/cal1/need_neutral0; released raw1/db1/q1, pressed raw0/db2/WAIT_DIRECTION/
intent1, then released ending. Neutral/button PASS; no repeat is needed. Console
VALID/ENABLE wire bits are unavailable and are not inferred as direct captures.

## Minimal orchestration correction

`tools/b2_policy_retest.py`: the CLI retires `hand-functional`; existing single-
direction cases use a state handler: WAIT READY≤30s → press Neutral≤30s (≥5s
preparation, wait for actual fresh intent) → gesture≤15s → coherent START/targets
→ RELEASE/Neutral → safe ending≤30s. There is no1s timer from tilt cue and no
automatic next direction. Same session/intent plus RX/accepted sequence progress
are required; old counters or START alone cannot pass. These are host windows.

An isolated recoverable incident before START discards the proof, cues release/
Neutral and repeats fresh admission for the same direction, at most2 retries.
Each retry/cue records host UTC and frozen snapshot. Continued hold consumes no
extra retry; a third incident or hard/safety failure stops. Existing recoverable
hard fault permits one initial K0 cue only with stationary feedback, advancing
source, safe outputs and no reset-only fault; firmware enforces its additional
release/fresh-source prerequisites. No K0 if already READY or solely for soft hold.
No reset/flash is issued. New hard fault after press stops the case.

After mapping proof, expected same-start zero-feedback Monitor fault may stay
latched; no K0 is requested. Safe ending requires zero authorization/drive/PI/
duties/STBY/CCRs, command/intent0, RX progress, stable inhibition and unchanged
START counters. Physical released/Neutral action still needs operator confirmation:
snapshot inhibition is not independent proof of that action or STOP causation.

`tools/b2_hardware.py` honors callback `False` as normal early completion after
saving the final raw snapshot. Other callbacks still return None and retain their
behavior. The powered first-trial wrapper's separate bounded-energy sequence and
legacy safety cases were not retimed. No motion/safety firmware was changed.

## Focused host verification and next action

96 focused tests PASS:19 state-driven/capture-completion tests,50 existing helper,
13 powered-wrapper compatibility,14 readback-resume compatibility. Device calls
are mocked; these results are software verification, not a new live RIGHT PASS.
Tests cover delayed operator actions, all four target mappings, fresh intent and
session/sequence/RX rejection, retry bound/revocation, K0 gating, wrong targets/
START, deadlines, safe ending/extra START and normal early capture completion.

[Saved verifier, JSON results and test logs](evidence/B_LITE/HAND_MOUNT_V2/operator_revalidation_20261213_01/)
include a pre-edit checkpoint. Re-run only the saved-evidence offline verifier if
needed; it opens no device. Existing firmware/artifacts/manifest and historical
evidence are preserved. No stage/commit/push.

**Only next hardware action:** run the [state-driven RIGHT command](B_LITE_HAND_MOUNT_V2_RETEST_RUNBOOK.md#4-right-only--one-state-driven-independent-case),
VM physically disconnected. FORWARD/BACKWARD/LEFT and Neutral/button need no repeat.
After actual RIGHT acceptance return directly to controlled powered bench physical
preflight. Full B2, powered operation, ground demo, essential bench safety and
MOTOR-STARTUP-01 remain OPEN; no old STOP/manual-encoder or UART campaign is reopened.
