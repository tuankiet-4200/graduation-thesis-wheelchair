# One unloaded powered Voice rehearsal — approved, not executed

Operator explicitly approved ONE rehearsal in the current conversation. The
session now contains `operator_powered_approval.json`; preparation was reverified
offline in `approved_preparation_review.json`. Hardware actions remain manual
operator-only. No Codex hardware execution; no further powered test is authorized
before offline review of this rehearsal.

Fresh session: `evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/`.
Exact V3 commit854c032c/source/62 hashes, RF4 artifact+deployment receipts pinned;
no firmware/Voice change, build, flash, reset, rollback, readback or HAND retest.
Completed text/spoken VM-OFF scopes remain closed, not repeated as a campaign.
Only a restrictive fresh-session idle connectivity STOP is included.

## Minimal scope and remaining limits

One powered idle admission, **one** confirmed persistent-mic Forward with direct
RIGHT/A and LEFT/B wheel observations, and one attempted active spoken STOP.
An idle keyboard /stop checks its distinct input before movement; it does not
prove active keyboard STOP. If keyboard is needed during motion, record it as a
fallback outcome and leave active spoken STOP incomplete. Automatic4s expiry is
retained but is not deliberately waited for or counted as an explicit spoken STOP.
No second START is permitted to separately test every stop mechanism.

Persistent `--interactive-mic` default keeps capture/ASR active in ACTIVE; worker
STOP goes through an independent priority mailbox to the50ms publisher owner.
Do not pass `--keyboard-stop-only`, `--mic`, `--vmoff-check` or offline MockSink.
PTT VM-OFF C3 did not listen while ACTIVE and provides no substitute proof.
ASR/segmentation latency and recognition are not guaranteed; spoken STOP is not a
physical emergency stop. Shared mailbox logs require transcript/ASR/request timing
and operator account of keys to distinguish origins; record uncertainty honestly.

Retain all gates: startup/app/ASR watchdogs, source-age/UDP/KEEP50, UART120/160/200/
queue20, Monitor startup440ms, PWM cap20%, Voice4s, explicit confirmation10s,
fault latches/no automatic restart. A fixed300s capture budget is not extended.
MOTOR-STARTUP-01/current physical startup response is still open: if one wheel
does not start/behaves incorrectly, cut motor power and end, do not tune or retry.

## Physical admission — before C0 and before manual VM ON

- No rider, no ground travel; secure model/fixture, both driven wheels raised
  and unloaded, caster/fixture stable, cables/hands/clothing clear of rotation.
- Independent motor power cutoff immediately accessible to operator/spotter;
  keep USB/logic supply when cutting motor VM. Do not rely on keyboard/Wi-Fi/ASR
  or a future timeout as the only means to remove energy.
- Use the existing reviewed battery/fuse/wiring/LM2596/decoupling/polarity/STBY
  arrangement and previously accepted bench limits. No source/wiring/protection
  change is approved by this proposal. If configuration changed or readiness is
  unknown, stop before power. Do not infer source health from software telemetry.
- Start VM physically disconnected. Check Bridge USB/ST-Link connected/free;
  close old ended clients/debuggers without resetting boards. No gain/VAD changes.

Save/read all commands while Home. One AP visit at most; keep A/B running until
power is disconnected and tail complete. Any ABORT/fault/twitch/wrong direction/
one-wheel failure/runaway/lost telemetry: **cut VM immediately**, request /stop if
possible, end PC/A/B, preserve first cause/raw and return Home. No clear/reset/
resume/retry/second confirmation. No trace/calibration/fault-injection campaign.

## C0 — Terminal C, VM OFF, after separate approval

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/terminal_c0.sh
```

Requires explicit approval record, current V3 clean hashes, unchanged identities,
empty pc parent/absent markers, expected Bridge stable by-path character device and
fuser no owner. USB is metadata-only, no serial open/remap; Hand path logged only.
Python/CLI files checked, ST-Link SN37FF71064E57343643E71443 configured without
live probe/reset/readback. Enter PREPARED with VM disconnected/Hand released.

## B — Terminal B, fresh actual VOICE ACK, VM still OFF

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/terminal_b.sh
```

Wait FRESH ACTUAL VOICE ACK PASS plus1s heartbeat update; keep B open. Console
opens once; post-ACK boot/panic/mode loss aborts. No manual resets/cold-boot loops.

## A — Terminal A, snapshot-only capture, VM still OFF

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/terminal_a.sh
```

Existing88+45 snapshots/HOTPLUG, diagnostic request RAM only, no halt/readback.
Wait5s fresh inhibited/settled idle samples. A allows at most one new START after
pc/forward/started marker; first fault, output invariant or telemetry failure aborts.

## C1 — Terminal C, current admission and idle connectivity STOP, VM OFF

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/terminal_c1.sh
```

C1 connects AP only if needed, checks profile/actual powersave off. Require actual
central STOPPED/VOICE/IDLE/active0/token empty/exit0, then PASS. Do not reuse old ACK.

## C2 — Terminal C, one manual VM ON and powered idle admission

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/terminal_c2_powered_idle.sh
```

Recheck physical fixture/cutoff conditions and fresh off-state gate. At prompt,
turn VM ON once manually, observe no twitch/motion, enter VM_ON. Script observes
at least3s live off/idle telemetry then reuses the unchanged5s admission. Requires
POWERED IDLE PASS. If failed, cut VM and end; do not continue or cycle power.

## C3 — Terminal C, persistent mic, one confirmed Forward and active STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/terminal_c3_persistent_voice.sh
```

1. Wait READY. While still idle, type **`/stop` once**; require device-confirmed
   STOP. This is explicitly the keyboard check; record it, do not call it spoken.
2. Say Forward once; inspect correct PENDING. Type exact `/confirm ID` within10s.
   Require actual ARM/START ACCEPTED/ACTIVE. No automatic or second confirmation.
3. Observe both wheels and say one **short natural Stop immediately after ACTIVE**.
   Require speech-supported device STOPPED/IDLE and both wheels stopping. Do not
   type /stop simultaneously if assessing speech origin; if safety needs it, use
   fallback and record that outcome. No intentional wait for4s cap.
4. If no confirmed STOP promptly (about2s after speaking), type **`/stop`** and cut
   VM if motion persists/response uncertain. Any wrong direction/one-wheel failure/
   fault calls for immediate physical cutoff, not waiting for this2s operator
   guideline. It is not a software deadline change or timing guarantee.
5. Once STOPPED and wheels stopped, **`/quit`**, require exit0. /quit/EOF cleanup
   STOP is separate from the active stop. No /resume/new movement/power retry.
6. Enter PASS at launcher review only for an actual accepted run/confirmed safe
   ending/no guard failure. It records preliminary observation, not speech PASS.
   Then record actual cause SPOKEN / KEYBOARD_FALLBACK / EXPIRY / CUTOFF / OTHER,
   followed by actual RIGHT/A and LEFT/B rotation/direction/stop and any keys/cutoff.

If calibration or ASR fails before START, cut VM/end; do not keep trying the mic.
If expiry/revoke happens first, record it as such even if a later Stop transcript
appears; do not credit that as active spoken STOP. Raw event log is
pc/forward/events.jsonl, stdout/stdin direct, no tee. Physical motion is an
operator observation supported by encoder/output telemetry, not just nonzero PWM.

## C4 — Terminal C, output-off tail and physical motor power disconnection

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/terminal_c4_disconnect.sh
```

Normal ending retains7s off telemetry (avoids including active samples in the
existing admission window). Require settled gate. **Physically disconnect VM**,
confirm both wheels stopped, enter VM_DISCONNECTED. Keep3s further telemetry.
After TAIL/DISCONNECTION RECORDED, close A via Ctrl+C, then B. Abnormal ending
cuts VM immediately; do not run this normal completion script to hide failure.

## C5 — Terminal C, Home after A/B ended, VM remains disconnected

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/terminal_c5_home.sh
```

## Offline review — Terminal C

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_voice_v3_20261216_01/offline_review.sh
```

Preserve raw interruption/ABORT/first fault and observation metadata. Review raw
hashes/495-style snapshot pairs, current actual identity pins, exactly one intended
Forward generation/targets/authorization/output/encoders, physical wheel account,
CONFIRM_RESULT/START/KEEP/STOP/TERMINAL, spoken transcript/ASR/send timestamps,
central stop_ms/proof expiry/4s cap. Distinguish idle keyboard, active spoken,
fallback keyboard, timeout/expiry and shutdown STOP. End must be output off,
settled, physical VM disconnected; missing observation/evidence remains incomplete.

The separate plan intentionally does not require demonstrating every powered STOP
mechanism in repeated trials. One good active spoken STOP can close only that
bounded raised-wheel observation; keyboard-active/expiry remain untested unless
they actually occur as fallback, and must not be relabeled. No active-speech latency
guarantee/statistical recognition/load/ground/full safety claim.

Complete approval/USB/B/A/C1–C5/review mocked-script verification is retained with
all device, mic, network, power actions and operator inputs simulated. Approval is
now recorded; hardware execution markers remain absent. Any pre-delivery mock
failure is kept separately; no hardware run was repeated. Execute this one approved
session only, then review its evidence before proposing any further powered test.
