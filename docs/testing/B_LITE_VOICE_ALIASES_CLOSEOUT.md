**16December PC development CLOSED:** actual microphone alias validation passed;
App exit2 was operator Ctrl+C, no spontaneous worker failure. Current local
checkpoint demo-voice-pc-offline-v1 and recoverable dependency/evidence archive
preserve the frozen PC implementation. [PC closure](B_LITE_VOICE_PC_OFFLINE_CLOSEOUT.md),
[current RF4 VM-OFF A/B/C procedure](B_LITE_VOICE_CHECKPOINT_VM_OFF_RUNBOOK.md).
This supersedes old PC hashes, extra offline recognition campaigns and historical
firmware/readback instructions below. Reuse current RF4 identity; no new
build/flash/reset/readback. Powered/physical acceptance remains separately gated.

# PC Voice exact spoken aliases —16 December2026

**Installed:11 exact phrases/five intents. Runtime preserved; prompt disabled.**
No actual microphone, physical UDP/device, firmware operation/build, commit or
push by Codex. [Short operator validation](B_LITE_VOICE_ALIASES_RUNBOOK.md).

## Actual runtime review and recoverable baseline

Original successful session `final_pc_runtime_20261215_01/home_mic_m4fytb` is
unchanged. App exit0, duration456.027s (~7m36),94 completed transcripts,17 pending,
14 successful LOCAL confirmations, one ASR_TIMEOUT/ASR_RECOVERED, no FAIL_CLOSED.
Pending intents: FORWARD2/BACKWARD6/TURN_LEFT6/TURN_RIGHT3. All confirmation outputs
are MOCK_OUTPUT/offline=true/response=null/error empty, not STM32 acceptance.
There were4 local STOP events and3 Stop transcripts. The generic speech/keyboard
mailbox does not uniquely prove each producer; no physical STOP latency inferred.
No incomplete clips were saved in this session;4 stale results were rejected.

The one timeout child PID158222 exceeded2s (cleanup elapsed2.024s), exit−9/reaped
true, then owner approved idle recovery. First subsequent audio started3.654s
AFTER the recovery event; new pending IDs/confirmation were required. Final
first_exception/unhandled_timeout are null, timeout_serial=resume_serial=1, both
workers exited0. Final 'worker process not alive' is expected post-close status,
not a fatal event. No repeat-timeout reliability claim follows from one session.
Underlying rare slow inference remains unconfirmed.

Baseline created BEFORE edits:
`docs/testing/evidence/B_LITE/M9_2_VOICE/recognition_usability_20261216_01/baseline/pc_voice_functional_baseline.tar.gz`

- 356776 bytes/64 members.
- SHA256 `abe5a4efe29ff0b9fbbecfc2c8ce914c32a54acf0a890e1ed83258afa29007cf`.
- Contains exact functional PC tools/source/test fixtures/config/docs, root status
 and successful mic evidence. Persistent installed Whisper/model dependency is
 referenced by path/version/checksum, not redownloaded or duplicated.
- Full extraction+every member hash verified into a disposable empty directory.
- New `baseline/verify_restore.py` refuses nonempty/symlink destinations. It never
 overwrites the production repo. No Git checkpoint/commit or automatic rollback.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B docs/testing/evidence/B_LITE/M9_2_VOICE/recognition_usability_20261216_01/baseline/verify_restore.py
```

To retain a restored copy, add `--restore NEW_EMPTY_DIRECTORY`; source appears
under `voice_repository/` and observed evidence under `microphone_evidence/`.
This archive is local: retain it with its inventory/verifier when transferring.

## Minimal implementation

| Intent | Whole utterances | Semantics retained |
|---|---|---|
| FORWARD |forward; go forward; go straight|continuous request,4s device cap|
| BACKWARD |backward; backwards; go back|continuous request,4s device cap|
| TURN_LEFT |turn left; left|90° target|
| TURN_RIGHT |turn right; right|90° target|
| STOP |stop|restrictive, no confirmation|

The existing parser code is unchanged: normalized full-string dictionary lookup,
case/whitespace/one trailing period/exclamation policy retained. Six aliases were
added to the generator/shared table. Only newly approved left/right are removed
from shared rejection data; extra negation/compound/restriction cases added.
The prior five-row assertion now checks11 rows AND exactly five intent objects;
no original safety test was removed. Shared Java consumer passes the same table;
no Java/Android implementation or APK changed/built.

No substring/fuzzy mappings or transcript corrections. `to left`, `Packwood`,
`turned right`, `go backward`, `all right`, `do not go back`, contradictory/compound
commands remain rejected. Incomplete/stale audio cannot authorize movement.
Alias repeats mapping to the same intent do not extend10s or auto-confirm;
a different intent cancels without replacement. Spoken/keyboard STOP priority,
50ms heartbeat, source freshness, startup/VAD/2s inference/one idle recovery and
4s Voice cap remain unchanged. Wrong ASR that coincidentally outputs an allowed
phrase can still create PENDING; human intent review/confirmation remains vital.
Negation guarantees apply to the transcript, not perfect recognition of speech.

Changed PC files relative to tools/voice:
`shared/grammar.tsv`, `shared/rejected.txt`, `scripts/generate_grammar.py`,
`tests/test_core.py`, new `tests/test_aliases.py`,
`voice_control/operator_console.py` (easy-phrase text only),
README/docs/COMMAND_ALIASES.md/docs/FINAL_RUNTIME.md and PC PROJECT_STATUS.
Core parser/session, audio/ASR/capture/recovery/owner, transport, model and firmware
are byte-unchanged. Main repo adds evidence/closeout/runbook/status notes only.

## Initial prompt evaluation

Locally installed whisper.cpp v1.8.2 supports `--prompt`; source cli.cpp parses it
and sets initial_prompt. Existing binary --help and14 real saved-WAV CLI runs
confirm support. Candidate:
`Voice commands: forward, go forward, go straight, backward, backwards, go back, turn left, left, turn right, right, stop.`
No forced grammar or instruction to always emit a command; other settings identical
English/tiny.en/CPU2/beam5/best5/2s cap. One trial/file/config; no microphone/sink.

| Configuration | Supported clips parsed | Negative command candidates | CLI wall latency min/median/max |
|---|---|---|---|
| Unprompted |2/2|0/5|1.077/1.100/1.208s|
| Initial prompt |1/2|0/5|1.115/1.194/1.248s|

Prompt produced `forward,` once, correctly rejected by unchanged strict punctuation
policy; word recognition itself was not necessarily worse. No demonstrated
usability gain, so **prompt stays disabled**, with no new production prompt flag.
Do not loosen punctuation to improve this benchmark result.

Negative cases: retained quiet, digital silence, deterministic synthetic noise,
two unsupported public JFK speech excerpts. Bare CLI silence stress bypasses
production VAD/silence guard deliberately; this is decoder false-command-candidate
analysis, not a movement/physical false-activation rate. Both configurations also
hallucinated `you` for digital silence, which exact parser rejects. Only two
retained Forward utterances are available; no retained accented Backward/Left/Right
PCM to establish target-population improvement. Latest live transcripts cannot
replace missing audio.14 small samples cannot establish statistical accuracy.

## Verification and remaining scope

188/188 installed PC regressions PASS (178 retained+10 new); includes all localhost
UDP/device simulations with the existing host binary, no firmware rebuild.
Shared Java parser1228 checks/11 rows PASS using the existing bundled JDK; initial
/usr/bin/javac path was absent, no installation performed. No Android/device run.
New tests verify exact whitelist/schema, confirmation, aliases/repeated deadline,
negation/conflict/extraneous text/no fuzzy repair, generation reproducibility,
incomplete/stale results and STOP priority. Existing timeout/VAD/status/TTY/UDP/
logging safeguards retained.

Evidence namespace:
`docs/testing/evidence/B_LITE/M9_2_VOICE/recognition_usability_20261216_01/`.
Contains baseline inventory/restore receipt, microphone review, benchmark audio/
results, source diff/protected hashes and full test logs. All prior evidence and
HAND checkpoint83314ff9/demo-hand-rf4-observed-v2 preserved, no Git mutation.

Actual usability of new simpler aliases still needs one short operator mock check.
No promise of correct non-native recognition, instant acoustic STOP, physical
motor acceptance or readiness for powered operation. After scoped offline review,
prioritize current-firmware Voice integration with fresh current-PC compatibility
and its own mode/readiness/confirmation/VM-OFF and separately approved powered gates.
