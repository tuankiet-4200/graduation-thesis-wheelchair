# Powered direction/release STOP: minimal tooling continuation

13 December2026, `develop`. User approved the previous motion-progress review's
helper proposal. **Implemented / Host-tested. Firmware unchanged, no target build;
new direction/STOP hardware NOT VERIFIED.** No Codex device/audio/power access,
flash, reset, commit or push. Existing four physical FORWARD starts, Hand4/4 and
all unsuccessful/interrupted captures remain valid within their original scope.

## Change and decisions

`tools/b_lite_powered_bench.py` reuses `Capture`/`FirstForward`, existing codec/
snapshot decoder, preflight/hash/readback checks and raw-evidence writer. New
`direction-stop --direction backward|left|right` parameterizes command, wheel
targets and signed speed/Monitor checks. Legacy modes retain their behavior;
FORWARD is not an offered new continuation direction.

- Each case includes its own live VM-OFF READY/source/inhibition gate; K0 once
  only if eligible and explicitly cued. VM/Enter window60s; Neutral preparation
  ≥5s within30s; natural gesture15s. No PC command grants motor authority.
- Brief the whole pulse→release action before activation. Short nonblocking
  `spd-say` speech plus bell/text cues supplement it; operator must first hear an
  audio check. No subsecond screen reaction or rapid VM switch/Enter is required.
- Request release on confirmed feedback or the existing1s pulse budget. A source
  STOP with fully inhibited outputs is a safe terminal event even before that
  reminder. No reminder is treated as a physical input edge.
- Require unchanged START/generation, source STOP counter progress and complete
  inhibition; new soft/error/hard-fault paths cannot masquerade as release STOP.
  Preserve the previous worst-case3s active observation abort (1s pulse +2s
  reaction). It is not a firmware deadline or an automatic physical power cut.
- For independent release STOP, operator releases only the button while holding
  pose and maintaining VM. Helper saves source STOP/output inhibition, waits for
  fresh READY/source progress and stationary feedback, then cues physical VM cut.
  Any abnormality calls for immediate cutoff and partial acceptance.
- After cutoff/Neutral, allow60s to report physical direction and actual release
  before cutoff as two separate yes/no observations. A negative/uncertain answer
  retains independent evidence but fails full case completion. v3 does not measure
  GPIO/VM edges, so snapshot spacing is not physical STOP latency.
- Source/fault changes never silently re-arm or retry. Unchanged first-fault
  records survive eligible K0. The generation6 startup first cause predates the
  final old capture and remains distinct from four successful motion generations.

Current combined candidate unchanged:
`docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json`.
The new separate preflight continuation references the old accepted record by
SHA256 and records the user's approval of three contained direction/STOP trials;
it does not invent current-limit/fuse measurements or replace old evidence.

## Verification

Focused Python tooling suite **87/87 PASS**:68 retained cases plus19 new cases.
New coverage: all three signed mappings; fresh intent/preparation; release cue with
held button; bounded active observation; STOP before cue without auto-PASS;
missing STOP counter; new errors/soft/hard faults; signed-speed/target mismatch;
stationary and report windows; separate negative physical observations; no output
return/second START; old first-record preservation; nonblocking speech/failure;
CLI safety gates, interrupted capture and partial-evidence retention.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B -m unittest discover -s tests -p test_b_lite_powered_bench.py -q
```

Audio/programmer are mocked. No C/firmware code changed; firmware normal/sanitizer
regressions and target builds were unnecessary and not repeated. Device-free
`verify-preflight` with the current combined manifest and new continuation record
PASS. All retained firmware-source hashes and candidate artifacts/configurations
are checked locally; no candidate binary or firmware manifest replaced.

[Tooling provenance, saved helper versions and tests](evidence/B_LITE/POWERED_DIRECTION_STOP/software_20261213_01/).
`tooling_manifest.json` is tooling evidence referencing the unchanged firmware
manifest, not a new firmware candidate. The old saved-evidence verifier checked
the then-current helper hash/replayed old data; its original result is historical.
The prior helper source is retained here before changing it, rather than rewriting
that verification evidence to match a new helper.

## Operator continuation and limits

Use only [the concise runbook and full commands](B_LITE_POWERED_DIRECTION_STOP_RUNBOOK.md):
audio check VM OFF, then BACKWARD+release STOP, LEFT+release STOP, RIGHT+release
STOP as independently started cases. No shell loop. Continue only on normal saved
case completion/no abnormality, otherwise preserve evidence and stop. This task
does not run those commands on hardware or claim their acceptance.

After offline review, essential Neutral/INVALID/loss/no-auto-resume/reset/recovery,
startup repeatability and intended-load/source adequacy must pass before controlled
ground Hand motion. Voice follows those gates. No acceptance waived; full B2 and
MOTOR-STARTUP-01 remain OPEN.
