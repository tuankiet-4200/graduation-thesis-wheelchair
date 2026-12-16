# Approved operator campaign — Left then Right with bounded passive UDP capture

Fresh session `evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/`.
User authorizes ONE unloaded-wheel campaign, exactly two planned STARTs: Left then
Right, one manual confirmation each, central COMPLETED each, one persistent mic
process and independent pause/settled/manual-resume gate. Approval is recorded in
operator_powered_approval.json after offline preparation; **hardware NOT RUN by Codex**.
Prepared policy/identity snapshots may retain historical preparation labels; the
session approval record is authoritative for this exact scope.

Previous ABORTs and all Forward/Backward/spoken STOP closeouts remain unchanged.
No firmware/Voice/VAD edit, timeout change, rebuild, flash, reset, readback, commit
or push. No automatic movement/capture retry, recovery/resume after error, extra
movement or repeat of already accepted functional scopes. All device actions are
manual operator execution. Do not reuse a failed session or delete once markers.

## What capture adds and how it is gated

Actual capture is only interface **wlo1**, explicit host/kernel wall timestamps
(microsecond pcap), full snaplen (`-s0`), packet-buffer flush (`-U`), no promiscuous
mode (`-p`). Exact endpoint filter:

```text
udp and ((dst host 192.168.4.1 and dst port 8765) or (src host 192.168.4.1 and src port 8765))
```

C1 starts the background recorder AFTER the AP/interface/powersave checks and
BEFORE the existing connectivity STOP. It retains complete binary payloads in
`network/traffic.pcap`, TCPdump stderr/drop statistics, process/specification,
readiness/heartbeat/closed-file hashes and C1 bidirectional nonce proof. No UDP is
sent by the recorder. No network/interface setting or mode is changed by tcpdump.

Run C scripts as the normal user. C0 uses **sudo -v** for capture/cleanup credentials.
Only the bounded recorder chain and its stop signal use sudo. A fixed root timeout
executes tcpdump, which drops privileges with `-Z` to the normal operator so the
pcap is readable without sudo. C5 refreshes credentials only AFTER VM disconnection
and PC/A/B closure. Keep Terminal C open through cleanup; no fourth terminal needed.

Readiness verifies actual successful interface/filter open and readable output-file
creation. Some libpcap builds flush the global header at the first packet; C1 then
requires a valid full-snaplen Ethernet header AND both the actual fresh STOP request
and matching STOPPED/VOICE/IDLE/active0/empty-token reply in pcap. Permissions,
interface, filtering and actual packet/file writing are therefore checked before
VM can be enabled. A mere sudo password success is insufficient. Initial pcap
flush wait is file-only, at most1s; it never retransmits a UDP request.

Recorder opens in its own background process; no per-packet terminal output or
ptrace/proxy around the control owner. Each live telemetry/supervisor guard also
checks recorder heartbeat; recorder failure/staleness blocks movement and ABORTs.
The root timeout bounds capture to600s plus at most3s termination grace;20000
packets is an independent cap. The observer trips at64MiB file growth (supervised
trip, not a promise of byte-exact truncation). No recorder restart or extension.

Recorder deliberately continues after a campaign ABORT, so fail-closed STOP/CLOSE
and cleanup responses can still be retained. It does not renew motion or reopen a
client. Stop it with C5 after physically cutting VM and ending PC/A/B. Raw recorder
exit/drop status is preserved independently of functional movement evidence.

## Safety, expected wheels and time budgets

Secure a stable fixture, both driven wheels raised/unloaded, no rider/ground travel,
cables/hands/clothing clear, independent motor-power cutoff immediately accessible.
Retain reviewed source/fuse/wiring/protection. Unknown/changed physical setup blocks
power. Start VM **physically disconnected**, USB/logic retained as required.

Indoor V3854c032c/RF4/source/model/binary/tool/script hashes remain pinned. Explicit
confirmation10s,148ms PC feedback protection,150ms RPC timeout,300ms source-age
rules, heartbeat50ms, UART120/160/200/queue20, Monitor440ms, PWM160, Voice4s and90deg
turn/pivot rules are unchanged. Initial microphone calibration must pass unchanged.
No forced READY, new gain/VAD optimization or retry after calibration rejection.

One fixed600s telemetry capture; one fixed180s C3 app budget for BOTH turns; require
210s capture remaining before app and110s before Right gate. These host evidence
budgets do not extend motor safety deadlines. Keep steps concise and defer long
notes until C6, after VM disconnect and A/B/recorder closure.

Directions refer to the vehicle from the rider position. Left: RIGHT/A forward
(+30RPM), LEFT/B reverse(−30RPM). Right: RIGHT/A reverse(−30RPM), LEFT/B forward
(+30RPM). Electrical/raw A polarity is normalized by existing firmware. Require
actual central COMPLETED and both physically stopped, never substitute STOP/LIMIT.
Unloaded wheel rotation/encoder90deg completion does not establish ground-turn angle.

**First abnormality means immediate cut/disconnect VM and end the campaign:**
wrong direction/one-wheel failure, missing COMPLETED, fault, uncertain feedback,
mic/capture failure, stale telemetry, ABORT or insufficient budget. Use `/stop` if
possible, Ctrl+C PC if needed, end A/B, then C5 recorder cleanup/Home. Do not resume
recovery, confirm an extra intent, retry or run C4 to fabricate normal completion.
If Left fails, Right is not attempted. Preserve raw first cause/actual exits.

## Complete copy-paste A/B/C execution order

Prepare/read every block while Home. Run one block at a time and check expected
output. Scripts set complete Voice cwd/demo.env/model/session/PYTHONPATH themselves.
Do not launch a separate tcpdump or invoke packet_capture start twice.

**C0 — Terminal C, Home Wi-Fi, VM physically disconnected.** Sudo may ask for the
operator's password. Hash/source/tool and metadata-only USB checks follow: Bridge
by-path usb0:2→ttyUSB1 free via fuser, distinct Hand usb0:4→ttyUSB0. No serial open/
ST-Link probe/reset/readback by C0. Enter PREPARED only after checking fixture,
cutoff, VM absent and unchanged firmware. Require SOURCE/USB PREFLIGHT PASS.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/terminal_c0.sh
```

**B — Terminal B, VM still disconnected.** One serial open/readiness5s/one mode
request; require FRESH ACTUAL VOICE ACK PASS and heartbeat. Leave B open.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/terminal_b.sh
```

**A — Terminal A, VM still disconnected.** Begin unchanged snapshot-only fixed
capture; wait at least6s fresh off/settled samples. Leave A running through C4.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/terminal_a.sh
```

**C1 — Terminal C, VM still disconnected.** The script performs fresh admission,
connects device AP once/checks actual powersave off, then starts passive capture.
Require **PASSIVE UDP CAPTURE READY on wlo1** before the single connectivity STOP.
The STOP must return actual STOPPED/VOICE/IDLE/active0/empty token/exit0. Enter PASS
at the existing review prompt, then require **PASSIVE CAPTURE VERIFIED** for both
full matching packets. If any step fails: end visit/cleanup, do not enable VM.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/terminal_c1.sh
```

**C2 — Terminal C, manual VM connection only at prompt.** Recorder/C1 proof and
fresh off gate are rechecked. Recheck fixture/no rider/raised wheels/cutoff. Connect
VM once manually; require no twitch/motion. Enter VM_ON. Script observes at least3s
live idle and existing admission; require POWERED IDLE PASS.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/terminal_c2_powered_idle.sh
```

**C3 — Terminal C, ONE persistent microphone for both turns.**

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/terminal_c3_turns.sh
```

Inside the app, not the shell:

1. Wait VOICE READY — Listening. Say **Turn left** once. Require TURN_LEFT/90deg
   pending, then type the displayed `/confirm ID` once within10s (normally1).
2. Observe RIGHT/A forward, LEFT/B reverse. Require actual central **COMPLETED**
   and both stopped. Generic ACTIVE text offers Stop, but this planned turn waits
   for completion; `/stop`/cutoff remains immediate safety fallback and ends scope.
3. After LEFT central COMPLETED, type **`/pause` once**. Expect confirmed idle STOP
   then **PAUSED**. The intermediate “STOP confirmed — Listening” is not permission
   for another command. Stay quiet; do not resume or say Right yet.
4. Wait **RIGHT GATE PASS**. Supervisor requires a fresh post-pause ACK snapshot,
   recorder heartbeat,7s off/current5s settled admission, exact first START and no
   fault/new error. Manual time estimates never substitute for this gate.
5. Only now type **`/resume` once**. Wait VOICE READY — Listening (a resume display,
   not a second capture/calibration). Say **Turn right** once; verify TURN_RIGHT/
   90deg pending and confirm the current displayed ID once (normally2).
6. Observe RIGHT/A reverse, LEFT/B forward. Require actual central COMPLETED/both
   stopped. Then **`/quit`**, no third command/confirmation.
7. Require app exit0 and second off/settled gate/exactly2 STARTs. Enter short PASS
   only if both physical directions/endings were correct and no abnormality.
   Require TWO TURN SESSION FINISHED; immediately run C4. No long notes here.

**C4 — Terminal C, normal completion only.** Retains7s off tail/current gate. At
Settled output-off PASS, **physically disconnect motor VM now**, verify both wheels
stopped, enter VM_DISCONNECTED. Keep3s post-cut telemetry and require
TAIL/DISCONNECTION RECORDED. Acknowledgement time is not an instrumented cutoff.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/terminal_c4_disconnect.sh
```

Now **Ctrl+C Terminal A, then Ctrl+C Terminal B**. Retain raw capture interruption
status and the separate operator_finished marker. Recorder remains running until C5.

**C5 — Terminal C, VM already disconnected; PC/A/B ended.** Refresh sudo credentials
if prompted, stop/flush recorder once, retain exit/hash/drop statistics, return Home.
Require **PASSIVE CAPTURE CLOSED** with closed=true/reason=null/kernel_drops0 and
Home connection success. Actual exit0 or handled130 is retained without rewriting.
No new UDP traffic is sent by cleanup. Home is attempted even if cleanup reports
an error; keep VM OFF and retain any error instead of relabeling completion.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/terminal_c5_home.sh
```

If recorder cleanup is unconfirmed, do not restart it or hash a changing file.
Keep VM OFF; retain logs and hard600s+3s bound. End metadata can be read without
hardware/network access:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
cat docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/network/end.json
```

If closed remains false/missing, report this limitation for review; no additional
powered action. Offline review refuses a pcap that may still change.

**C6 — Terminal C, after normal disconnection/A+B closure/recorder closure.** Record
actual per-wheel directions/COMPLETED/fallback and anomalies. No invented times.
After an abort use an honest separate operator note instead of bypassing gates.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/terminal_c6_observations.sh
```

**Offline review — Terminal C, recorder closed.** Decode full packet payloads and
correlate PC traces/central reports/snapshots, then hash original raw artifacts.
Outputs are exclusive: run once, do not delete/recreate evidence to force PASS.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/offline_review.sh
```

`packet_records.jsonl` retains every decoded packet/payload/index/timestamp;
`packet_review.json` joins session/request traces, all asynchronous feedback,
host-visible advancing gaps and central report/snapshot ticks. Raw pcap is primary.
Host packet visibility is not application recv, exact health_received, guaranteed
radio delivery or absolute PC/Bridge/STM clock synchronization. Duplicate START-id
observations remain separate; no first-response deduplication or packet-loss rate
inferred from missing per-KEEP ACKs. Kernel-drop/truncation/recorder errors remain
explicit limitations, not hidden by a functional verdict.

If both turns have sufficient actual central COMPLETED, exactly2 authorized STARTs,
correct targets/output/encoder/physical observations and safe settled ending, close
those **supported functional scopes** without another diagnostic campaign. Preserve
any independent late recorder/procedural status accurately. No physical ground-angle,
statistical reliability or full powered-safety claim. Review actual evidence before
any further powered action; no additional trial automatically follows success.

## Offline preparation receipts

25 focused fake-only tests passed:15 retained V3 owner/observer/Segmenter cases,
10 pcap/capture permission/heartbeat/filter/nonce/cleanup cases. Full actual script
sequence mocked through C0/B/A/C1 capture-before-STOP/proof/C2/C3 one mic/two turns/
C4 disconnect/A+B closure/C5 capture cleanup/Home/C6/offline correlation. Sudo,
timeout/tcpdump, serial, ST-Link, mic/UDP, Wi-Fi, tty and physical actions are mocked;
sockets forbidden. No live packet recording by Codex.
[Final mock receipt](evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/mock_dry_run_release.json).
