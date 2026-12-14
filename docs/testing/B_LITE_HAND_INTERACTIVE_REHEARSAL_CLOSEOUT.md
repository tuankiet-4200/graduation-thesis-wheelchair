# HAND interactive rehearsal checkpoint —14/12/2026

**Scoped unloaded, secured, wheels-raised HAND rehearsal supported by operator
observations and saved STM32 hardware evidence. Not full hardware acceptance.**
Local checkpoint commit and annotated `demo-hand-interactive-v1` tag authorized;
no push. This review changes documentation/evidence metadata only: no production
firmware, build, regression, hardware access, reset or flash by Codex.

[Offline evidence review](evidence/DEMO_HAND_INTERACTIVE/session_20261214_01/hardware_review.json),
[operator report](evidence/DEMO_HAND_INTERACTIVE/session_20261214_01/operator_report.json),
[final deployment manifest](evidence/B_LITE/M9_2_VOICE/interactive_demo_20261214_01/final_manifest.json),
[existing operator runbook](B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md).
Resolve the checkpoint with `git rev-parse 'demo-hand-interactive-v1^{commit}'`.

## Deployment and capture identity

Operator STM32-only deployment `deploy_final_interactive_stm32/flash_yjuv3z43`
records **FLASH/VERIFY/READBACK PASS**, exact36308-byte BIN SHA256
`20640400518ec36a87b76fa3944b1218dc963358ef16aba52cee612309640607`.
Deployment/captures pin final manifest SHA256
`10184aef72bd10e4f66e169f9d381fa167171dfdd9de0248f49cd02ca10ac8f9`.
Bridge806384-byte c8ba16ba…47872ba and Hand770784-byte de743027…e62761 retained.
Source config HAND30s per authorized intent, VOICE4s, PWM200permille/CCR160;
startup assist remains A RIGHT/VOICE FORWARD only. This HAND capture does not
validate its Voice efficacy. Original build manifest remains a historical
pre-deployment record; this addendum supplies the new hardware/deployment status.

- `final_interactive_once/capture__3swxymr`: original **CAPTURE COMPLETE;
  functional acceptance requires operator report**,1062 samples/2126 successful
  raw CLI calls. Host11:36:46.494–11:39:46.325 Asia/Bangkok (04:36:46–04:39:46UTC),
  ticks543161–724841. Readback exact, profile2/schema v3/88 words. Actual raw dump
  words were decoded offline and match every saved JSONL snapshot.
- Earlier `capture_jk0lxxm2`:19 samples,11:32:38–11:32:41 local,
  original **FAIL/INTERRUPTED:** unchanged. All samples idle/starts0/outputs off,
  no firmware fault. No operator termination-cause statement accompanies this
  specific capture: classify as interrupted idle capture, not firmware failure
  or a confirmed Ctrl+C event. One soft incident58−57, hard0; UART39 unchanged.
- `console/interactive_demo_ultijg_i.log`: central ACK `MODE_RESULT request=1
  outcome=10 selected=1 state=0 session=12a4d7cd81cea45d`. The earlier typed
  04:30:48UTC command has no matching ACK;04:34:43UTC command has accepted ACK.
  No inference of repeated physical resets from session churn/boot fragments.

## Motion and STOP evidence

Complete capture: **19 START generations**, FORWARD6, BACKWARD8, LEFT2, RIGHT3;
backend `changes=0` throughout: these are fresh sessions, not same-intent direct
changes. Each shows authorized direction/targets, both PI enables and actual
STBY/CCR outputs, measured encoder speed, then STOPPED reason3, revoked authority,
outputs/PI off and later disabled/settled state. No script/board restart was
needed according to the operator; monotonically increasing ticks/generations
within this capture support continuity. No reset count is exposed, so no stronger
claim about unsampled board state is made.

| Generation | Direction | START ms | STOP ms | Commanded interval ms |
|---:|---|---:|---:|---:|
| 1 | FORWARD | 580211 | 581932 | 1721 |
| 2 | BACKWARD | 585658 | 587474 | 1816 |
| 3 | FORWARD | 599529 | 603360 | 3831 |
| 4 | BACKWARD | 618748 | 619254 | 506 |
| 5 | BACKWARD | 624671 | 625056 | 385 |
| 6 | FORWARD | 628592 | 631640 | 3048 |
| 7 | BACKWARD | 634373 | 635042 | 669 |
| 8 | BACKWARD | 637552 | 640234 | 2682 |
| 9 | TURN_RIGHT | 642711 | 642928 | 217 |
| 10 | BACKWARD | 649587 | 651288 | 1701 |
| 11 | TURN_RIGHT | 654155 | 655997 | 1842 |
| 12 | TURN_LEFT | 667291 | 669135 | 1844 |
| 13 | FORWARD | 680180 | 682250 | 2070 |
| 14 | BACKWARD | 685770 | 687865 | 2095 |
| 15 | TURN_RIGHT | 689788 | 690839 | 1051 |
| 16 | TURN_LEFT | 696665 | 697804 | 1139 |
| 17 | FORWARD | 700708 | 701914 | 1206 |
| 18 | FORWARD | 712716 | 715366 | 2650 |
| 19 | BACKWARD | 721620 | 723871 | 2251 |

Intervals are firmware START→STOP records, **not physical motion duration or
release-to-wheel-stop latency**. Range217–3831ms, all below4s. The50-count increase
in `icr_stops`64→114 is a protocol/local STOP counter, not50 motor starts/stops.
Only the19 backend motion sessions above have paired START/STOP timestamps.

Targets right/left RPM: F(+30,+30), B(−30,−30), L(+30,−30), R(−30,+30).
Sampled max absolute right/left speed30.252/30.000RPM; sampled duty maxima199/152
permille, CCR cap never exceeded. Both encoder speed channels have nonzero
progress in every session; raw first/last active values are retained per session
without treating counter wrap/coasting as an exact travel measurement. Generation9
has only one active snapshot; no start-to-end encoder delta is asserted there.
Generation16 at start+2ms still has STBY0/inhibited1 while permission is valid;
later permitted PI output is present. Permission alone is not claimed as motor
output. No proof of geometric90-degree completion or calibrated wheel speed.

All19 STOP records precede their saved beacon+160 deadline by14–115ms and saved
RX+200 deadline by172–198ms. None has timeout/completion/Monitor stop reason.
Seven STOP transitions share a poll interval with `comm_soft` increment; the saved
STOP times still precede those freshness deadlines. These observations support
source/authority withdrawal before central expiry, **not unique attribution of
every STOP to button release, Neutral, Bridge source loss or a physical network
cause**: no synchronized Hand input or raw UART packet trace is available.
Operator separately confirms dead-man release stops movement; preserve that
functional observation without inventing individual button timestamps.

## Authorization, communication and fault scope

Authorization transitions are indexed in the review JSON: each captured START
becomes authorized with a new generation/intent; all19 subsequently revoke/off.
READY/IDLE return and further fresh starts are visible; no automatic re-start
claim is inferred solely from intent/session numbers. Operator confirms deliberate
Neutral+press+gesture starts and repeated sessions without script/board restart.
Current usability rule is verified operationally: **Neutral → release dead-man →
wait stopped → fresh press in Neutral → next gesture**. Holding dead-man through
Neutral does not reauthorize. Initial authorization appears to require about2s
Neutral per operator; exact cause/latency remains **OPEN**. This capture lacks raw
button, gesture qualification/calibration and handshake timing to establish it.
Do not change dwell/debounce/freshness or claim a proved2s firmware requirement.

Complete capture counters: `comm_soft`113→154(+41), resync113→165(+52), hard0.
Seven incidents share a poll with ACTIVE→STOP; others occur with outputs already
off. The soft counter can advance when proof retained after a normal STOP later
expires, so41 does not mean41 active communication-loss STOPs. Communication
availability remains imperfect/unresolved; exact physical cause unproven.
`uart_errors=39` pre-existed this capture and stayed39; parse/overflow/recovery0.
All sampled `faults=0`, `icr_fault=0`, `first_valid=0`, Monitor reason/trip0,
comm_hard0. No new recorded hard/Monitor/encoder fault. Sampled restrictive output
gates pass; this does not certify unobserved transient behavior or full safety.

| Function | Hardware evidence at this checkpoint |
|---|---|
| Neutral+press then actual directional gesture starts | Operator confirmed; four-direction START/targets/output/encoder evidence |
| Independent dead-man release stops | Operator confirmed; saved STOP/off/settle supports scoped function, no physical latency measurement |
| Successive sessions without script/board restart | Operator confirmed;19 fresh generations in one continuous capture |
| All four directions | F6/B8/L2/R3 recorded, within unloaded raised-wheel scope |
| Release/re-press required after Neutral | Observed usability limitation; existing reauthorization retained |
| Neutral alone while holding dead-man causes STOP | Not independently isolated/timestamped in this rehearsal |
| 30s sustained HAND / expiry / fresh authorization after expiry | NOT hardware-verified; longest3831ms, host-tested only |
|90-degree physical turn accuracy/completion | NOT verified; all STOPPED, no completed-target evidence |
| Deliberate active loss/reset/no-auto-restart campaign | NOT completed by incidental soft events |
| Initial~2s Neutral delay cause | OPEN; observation only |
| VOICE real microphone / new startup-assist efficacy | Not exercised/accepted by this HAND capture |
| Ground/standalone/full B2/full powered safety | Deferred/NOT ACCEPTED |

## Local checkpoint and rollback

Checkpoint includes existing M9.2 source/tests/configuration dependency changes
since M9.1 plus final frozen configuration and this scoped hardware closeout.
No source was edited for this review; existing software tests/builds are referenced,
not repeated. Separate Voice repository is not a second Git commit: its exact
local source/config/test/docs snapshot is preserved in the checkpoint archive.
The tag identifies the main repository plus hash-linked external snapshot, not a
clean/committed Voice checkout. Whisper/model remain external local dependencies.

Raw capture, readbacks, failed trials, final firmware and rollback candidates
stay at original paths. See
[archive inventory](evidence/DEMO_HAND_INTERACTIVE/session_20261214_01/archive_inventory.json)
and [restore verification](evidence/DEMO_HAND_INTERACTIVE/session_20261214_01/archive_verification.json).
The local archive `archives/demo_hand_interactive_20261214/demo_hand_interactive_payload.tar.gz` is36340466 bytes, SHA256
`f61b37b6df3821b0974a2e76b20763a0d7fbf4b216556a853fe58fde7c2effd4`,14187 members/22 selected artifacts; full disposable
restore/hash verification PASS. The ignored local archive must accompany a Git clone; Git/tag alone does not
contain binaries/raw payload or the external Voice dependency tree. No remote
backup or push is claimed. Prior M9.1/B1/M9 archive retention remains unchanged.

For source rollback without changing the current workspace, create a separate
checkout: `git worktree add --detach /tmp/demo-hand-interactive-v1 demo-hand-interactive-v1`.
Copy the matching local archive alongside that checkout and run its offline
`verify_archive.py --restore .` to restore missing payload without overwriting
conflicts. `voice_repository/` contains the external Voice snapshot for manual
recovery into a separate checkout, not an automatic write into the live sibling.

For STM32 recovery, the currently rehearsed36308-byte final image is identified
above and by its immutable final manifest. The separately preserved startup-assist
rollback is35820 bytes SHA256
`c5613f369e35fb80fd481a7de689a11c4172be856605dc480f9a5e384ddf2cca`, manifest
`startup_assist_20261214_01/final_manifest.json`. That candidate remains hardware-
unverified and uses HAND4/VOICE4 with old timeout-latch behavior: STOP before4s.
Its exact manual STM32-only command and manifest choice for capture are in the
existing runbook fallback section. Any physical rollback is operator-led with
VM physically disconnected and identity/flash/full-readback verification; no
rollback flash or reauthorization bypass is performed by this checkpoint task.
