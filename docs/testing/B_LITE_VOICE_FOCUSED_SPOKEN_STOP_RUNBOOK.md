# Focused powered Forward → spoken STOP — proposal for review, NOT approved

Keep motor VM physically disconnected pending review and separate approval.
New session: `evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/`.
No approval file exists. C0 is locked until a separate explicit powered approval
is recorded for this exact session. Previous powered approval was one trial and
does not authorize a new trial. Do not reuse old ABORT/ACK/preflight/capture.

Previous trial remains ABORT: first physical Forward observed, central LIMIT at
4s because Stop was not spoken; second manually confirmed Forward violated
one-START scope and correctly triggered the capture guard. C4 then correctly
refused normal completion because client result PASS was absent. No software
defect has been demonstrated; do not modify firmware/runtime/VAD/deadlines.

**Exactly ONE Forward → ONE manual confirmation → immediately say STOP at ACTIVE
→ quit. There is no second movement, even after LIMIT.** The one-START capture
guard is byte-identical apart from the session path, not weakened. It is sampled
and cannot prevent the central from briefly accepting a prohibited second manual
confirmation; operator adherence is essential. If it aborts, preserve that verdict.

V3 commit854c032c and RF4 artifacts/receipts/source hashes pinned unchanged. Same
persistent mic remains listening ACTIVE, no --keyboard-stop-only/PTT/timer mode.
Central4s cap, Monitor440ms, UART120/160/200/queue20, heartbeat50, source-age and
all confirmation/fault/fail-closed limits retained. No new target build/flash/reset/
readback/rollback, VAD optimization or general diagnostic campaign. The prior
software/VM-OFF acceptance is not repeated; C1 STOP is fresh connectivity only.

Initial/pre-C0 VM must be physically absent. Secured fixture, raised unloaded
wheels/no rider/cutoff ready remain mandatory. C0/B/A/C1 with VM OFF; C2 manual
VM ON/powered idle; C3 one spoken Forward then immediate Stop; C4 settled/off tail
and physical VM disconnect; close A/B; C5 Home; offline review. Full commands below
must be prepared before switching Wi-Fi; capture budget300s, no extension/retry.

No actual hardware execution by Codex. Full fresh-session USB/source/B/A/C1–C5/
review mock sequence and guards are verified before delivery. Review each result,
do not run all blocks as one batch. All previous evidence/checkpoints preserved.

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
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/terminal_c0.sh
```

Requires explicit approval record, current V3 clean hashes, unchanged identities,
empty pc parent/absent markers, expected Bridge stable by-path character device and
fuser no owner. USB is metadata-only, no serial open/remap; Hand path logged only.
Python/CLI files checked, ST-Link SN37FF71064E57343643E71443 configured without
live probe/reset/readback. Enter PREPARED with VM disconnected/Hand released.

## B — Terminal B, fresh actual VOICE ACK, VM still OFF

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/terminal_b.sh
```

Wait FRESH ACTUAL VOICE ACK PASS plus1s heartbeat update; keep B open. Console
opens once; post-ACK boot/panic/mode loss aborts. No manual resets/cold-boot loops.

## A — Terminal A, snapshot-only capture, VM still OFF

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/terminal_a.sh
```

Existing88+45 snapshots/HOTPLUG, diagnostic request RAM only, no halt/readback.
Wait5s fresh inhibited/settled idle samples. A allows at most one new START after
pc/forward/started marker; first fault, output invariant or telemetry failure aborts.

## C1 — Terminal C, current admission and idle connectivity STOP, VM OFF

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/terminal_c1.sh
```

C1 connects AP only if needed, checks profile/actual powersave off. Require actual
central STOPPED/VOICE/IDLE/active0/token empty/exit0, then PASS. Do not reuse old ACK.

## C2 — Terminal C, one manual VM ON and powered idle admission

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/terminal_c2_powered_idle.sh
```

Recheck physical fixture/cutoff conditions and fresh off-state gate. At prompt,
turn VM ON once manually, observe no twitch/motion, enter VM_ON. Script observes
at least3s live off/idle telemetry then reuses the unchanged5s admission. Requires
POWERED IDLE PASS. If failed, cut VM and end; do not continue or cycle power.

## C3 — Terminal C, persistent mic, one confirmed Forward and active STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/terminal_c3_persistent_voice.sh
```

1. Wait READY; pause briefly. Say **Forward exactly once**, require correct PENDING.
2. Type the exact **`/confirm ID` once** within10s. For this new app it is expected
   to be /confirm1; always follow the actual displayed ID, never pretype.
3. **The next utterance after ACCEPTED/ACTIVE must be a short natural Stop. Say it
   immediately.** Observe both wheels; do not wait to watch a long run. A second
   observer can watch the wheels/cutoff while the speaker concentrates on STOP.
4. Require device STOPPED/IDLE and both wheels stopped. Do not press /stop at the
   same instant if assessing speech origin; if safety requires a key/cutoff, use it
   and classify the actual fallback. No intentional wait for4s cap.
5. If no confirmed STOP promptly (about2s after speaking), use **`/stop`** and cut
   VM for continued motion/uncertainty. Any abnormality/wrong direction/one-wheel
   failure calls for immediate cutoff, not waiting2s. This is an operator guideline,
   not a change to a software deadline.
6. **After any STOP, LIMIT, REVOKED, FAULT or app error: never speak Forward again,
   never `/confirm 2`, never `/resume`.** Finish /quit and end this rehearsal.
   If LIMIT/expiry happens before spoken STOP, that is incomplete spoken STOP,
   not permission for another attempt. Disconnect VM and preserve evidence.
7. Normal spoken STOP ending: /quit, require exit0, then PASS only for actual
   accepted run/confirmed safe ending/no guard failure. Record SPOKEN and actual
   wheel/direction/stop/key observations. Any fallback/expiry/cutoff must retain its
   actual label; do not relabel as speech. No separate idle keyboard exercise is
   needed in this focused attempt; keyboard remains available as safety fallback.

If calibration or ASR fails before START, cut VM/end; do not keep trying the mic.
If expiry/revoke happens first, record it as such even if a later Stop transcript
appears; do not credit that as active spoken STOP. Raw event log is
pc/forward/events.jsonl, stdout/stdin direct, no tee. Physical motion is an
operator observation supported by encoder/output telemetry, not just nonzero PWM.

## C4 — Terminal C, output-off tail and physical motor power disconnection

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/terminal_c4_disconnect.sh
```

Normal ending retains7s off telemetry (avoids including active samples in the
existing admission window). Require settled gate. **Physically disconnect VM**,
confirm both wheels stopped, enter VM_DISCONNECTED. Keep3s further telemetry.
After TAIL/DISCONNECTION RECORDED, close A via Ctrl+C, then B. Abnormal ending
cuts VM immediately; do not run this normal completion script to hide failure.

## C5 — Terminal C, Home after A/B ended, VM remains disconnected

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/terminal_c5_home.sh
```

## Offline review — Terminal C

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_spoken_stop_v3_20261216_01/offline_review.sh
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
