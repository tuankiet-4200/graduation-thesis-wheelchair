**16December superseding startup-calibration edge-case correction:** approved
bounded stability reacquisition is implemented before READY within the unchanged
absolute2.4s sample budget;196 PC tests PASS. The immediate-failure description
below is historical. [Current findings and one offline command](B_LITE_VOICE_VAD_REACQUISITION.md).

**16December final PC runtime update:** idle-only bounded utterance-timeout
recovery/live status/pre-roll correction installed;178 full PC tests PASS.
[Current single offline acceptance run](B_LITE_VOICE_FINAL_RUNTIME_RUNBOOK.md),
[findings/limits](B_LITE_VOICE_FINAL_RUNTIME_CLOSEOUT.md). Retain startup calibration
and all earlier failure evidence; no further startup-only diagnostic campaign.

# Voice startup stabilization correction —15 December2026

**Implemented in the real PC repository;105/105 no-network regressions PASS.**
No actual microphone/UDP/firmware operation, build, commit or push by Codex.
The RF4 HAND checkpoint and all previous FAIL/raw evidence remain unchanged.

## Confirmed mechanism and limits

`startup_only_bb4jgwyd` artifacts match the operator's exact SHA256:

- `startup400ms.wav`: `8fffb53c71a4c38aeb8964f2433442418bcd8d5e1c6f2c43f4dc96a1fb5d7b2c`.
- `calibration.json`: `c22e07328c1cd9170a86d19ff5ed385f5fd5dd4819605b4e747c70dbbaf5d2f8`.

The original production Segmenter reproduces the same frame20 failure. Upper
median390.937385 PCM =.011930462197 normalized; required.029826155493>.016.
Frames2–4 have constant−32768, DC−32768/RMS0: saturation, not valid quiet input.
Frame1 has319/320 near-rail samples; frames2–4 each320; frame5 has178. Frame6
RMS2037.096/DC−24403.378; by400ms DC is still−5411.025. The changing large DC and
saturation are demonstrated startup signal invalidity; they contaminated the
fixed initial400ms noise calibration. A DC-removed RMS alone cannot reject a
constant saturated stream because its RMS is zero.

Prior independent silence/speech recordings pass the original calibration, with
first-window upper medians54.781/45.415 PCM. Both use the same PCM16/mono16kHz
interpretation. The production arecord invocation remains `-q -D default -t raw
-f S16_LE -r16000 -c1`; raw byte buffering/640-byte frames/DC formula are unchanged.
WAV replay strips the header with wave.readframes. No capture-path framing defect
is demonstrated. Driver/hardware/backend origin of the startup transient remains
unknown;400ms cannot measure complete stabilization time or prove ordinary ambient
noise absent. No universal1s or2s device settling guarantee is claimed.

## Minimal correction

Before the original400ms calibration:

1. Discard at least50 frames/1s; no warm audio or pre-roll enters Whisper/results.
2. Require the last10 frames/200ms to have abs(frame DC)<=327.68 PCM, no sample
   at|PCM|>=32760, and DC max−min<=262.144 PCM. Qualify by frame100/2s or fail
   closed. No retry/extension. First possible calibration completion1.4s; latest
   2.4s of valid source sample time. The existing absolute app startup5s timeout,
   PCM backlog/stall checks and ASR health deadline remain unchanged.
3. Continue DC/saturation/stability checks during calibration. Preserve original
   base.008, upper-median×2.5 calculation and required>.016 rejection. A short
   voiced/transient frame in calibration also rejects instead of being hidden by
   the median. No automatic recalibration or forced READY.

Candidate parameter rationale:1–2s is a bounded stabilization candidate within
existing5s startup, not extrapolated/measured recovery. The prior quiet file after
1s has max abs DC118.734 PCM and worst200ms DC range115.631; prior speech has
63.684/114.925.327.68/262.144 give margin over these measured reference values and
still reject every failed400ms frame's DC. Neither is a changed VAD energy
threshold.32760 detects near-full-scale samples in the failing fixture; neither
reference WAV has saturation. These candidate guards may reject a different
microphone environment, loud startup clicks or speech; that remains fail-closed.
Keep volume27% and quiet until READY; do not tune gains/deadlines to hide failure.

Bounded storage retains warm first20/last10 and calibration max20 statistics, not
warm PCM. One startup-summary IPC slot emits `AUDIO_STARTUP` into JSON evidence;
first capture exception includes the same DC/RMS/saturation/threshold context.
READY waits for healthy workers and successful summary publication. The operator
console shows one updated preparation cue without frame/JSON scrolling.
FAILED startup is latched, including direct Segmenter calls; new quiet input
cannot silently turn that same failed startup into READY.

UDP/device protocol/grammar/confirmation10s/age2s/heartbeat50ms/Voice4s, pending
barriers, STOP mailbox, human TTY and evidence backpressure behavior are retained.
No firmware changes. Warm/calibration PCM is discarded even if it contains words.

Changed PC files relative to `tools/voice`:
`voice_control/interactive_audio.py`, `voice_control/interactive.py`,
`voice_control/operator_console.py`; adjusted startup timing in
`tests/test_interactive.py`, `tests/test_runtime_usability.py`; new
`tests/test_vad_startup.py`, `tests/fixtures/vad_startup/` (three unchanged WAVs plus
provenance); `docs/MIC_RUNTIME.md` and PC PROJECT_STATUS. Main repo adds this
review/evidence and essential superseding notes/status only. No protected protocol
or backend files changed.

## Verification

Production installed suite:105/105 PASS in9.336s, consisting of85 relevant existing
no-network cases and20 new cases. Original133-case suite retained without removed
cases;48 UDP/device-module tests not rerun under this task's no-UDP restriction.
Only startup expectations/placement of generated test speech were updated.

- Actual failed400ms fixture alone: no READY, no clip/pre-roll, remains WARMUP.
- Failed400ms followed by later retained quiet PCM: READY at1.4s sample time,
  zero clips. This concatenation is a regression construction, **not measured
  settling of the failed live stream**.
- Prior5s silence: READY1.4s, zero clips; prior speech: READY1.4s, two complete
  clips, original source timestamps retained.
- Positive/negative/zero-mean rail saturation, large DC and moving DC block READY;
  unstable input fails at2s, no restart. Last allowed stability at2s can complete
  calibration at2.4s. Lost stability during calibration fails immediately.
- Sustained excessive noise preserves original rejection; brief/actual speech in
  calibration rejects. Synthetic80ms voiced STOP-like energy after READY survives.
  Existing ASR priority STOP tests use executable stubs and retain capped-clip
  STOP/pending/ACTIVE/keyboard behavior. This is not actual human STOP recognition.
- Actual production capture_worker tested with a fake arecord executable feeding
  retained failed PCM followed by quiet, and sustained saturation. No real arecord
  or microphone used; first-cause diagnostics/zero warm clips verified.
- Existing pending/noise/conflict/barrier, health failure, heartbeat-independent
  fake ACTIVE, TTY/readability/logging and no-socket local MockSink cases PASS.

Evidence: `docs/testing/evidence/B_LITE/M9_2_VOICE/vad_startup_fix_20261215_01/`.
Source preimages/diff, before/after PCM replay, full test log, installed hashes and
fixture provenance retained. No after-fix human audio/UDP/physical STOP latency
was measured. Do not run the old20-frame `startup_capture_proposal.py` against
this new startup state; preserve that script/evidence as historical.

## One next offline microphone verification — operator only

Home Wi-Fi, VM physically disconnected, volume27%, no boards/mode ACK or Terminal
A/B needed. No tee, stay quiet before launching and until READY. One run only;
on failure preserve JSON and stop rather than retry/adjust thresholds.

```bash
cd /home/kietnt/Projects/graduation-thesis-voice
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice
source tools/voice/demo.env
(
  set -e
  test -x "$VOICE_WHISPER_CLI"
  printf '%s  %s\n' 921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f "$VOICE_MODEL" | sha256sum --check
  VOICE_VAD_DIR=$(mktemp -d /home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/B_LITE/M9_2_VOICE/vad_startup_fix_20261215_01/home_mic_XXXXXX)
  printf 'Evidence: %s/events.jsonl\n' "$VOICE_VAD_DIR"
  set +e
  python3 -B -u -m voice_control --interactive-mic --offline-mic --device-profile MOCK_ONLY \
    --console human --event-log "$VOICE_VAD_DIR/events.jsonl" \
    --whisper-cli "$VOICE_WHISPER_CLI" --model "$VOICE_MODEL" \
    --threads 2 --device default --asr-timeout 2 --vad-rms .008 --vad-endpoint .20 --clip-cap 2
  VOICE_VAD_RC=$?
  printf '%s\n' "$VOICE_VAD_RC" > "$VOICE_VAD_DIR/app_exit.txt"
  printf 'App exit=%s\n' "$VOICE_VAD_RC"
  exit "$VOICE_VAD_RC"
)
```

Require `LOCAL MOCK — NO UDP / NO MOTOR` and VOICE READY after qualification.
Remain quiet5s: no repeated transcript scrolling/BLOCKED. Say Forward, require
correct pending intent/current confirmation ID, then say a naturally short Stop:
local STOP must cancel pending without confirmation. Repeat one fresh command
with exact `/confirm ID` (LOCAL ONLY), then keyboard `/stop`; finish `/quit`.
This tests startup and local microphone interaction, not central ACTIVE or motors.
Keep any miss/failure evidence. JSON must retain AUDIO_STARTUP phase READY,
actual warmup_frames50..100, successful calibration/thresholds and final worker
diagnostics; failure retains first_exception.startup and/or startup summary.
