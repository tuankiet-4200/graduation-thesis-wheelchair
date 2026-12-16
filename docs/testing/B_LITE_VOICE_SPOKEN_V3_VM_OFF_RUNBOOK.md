# One spoken Voice v3 VM-OFF session — prepared, not executed

PC checkpoint854c032c/demo-voice-pc-indoor-v3, source hashes pinned. Current VAD
retained unchanged. New session:
`evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/`.
Text-only Forward START/STOP acceptance remains closed; **no text Forward retest**.
UDP Stop below is a fresh-session restrictive connectivity check, not a new campaign.

VM physically disconnected throughout; Hand released/Neutral; no rider. Operator
alone runs these commands. No firmware/build/flash/reset/readback/HAND test. No
powered approval, microphone/motor acceptance or automatic motion reauthorization.
Read and save all A/B/C commands before a Wi-Fi switch; one AP visit at most.

**Order: C0 → B → A → C1 → C2 → C3 → C4 → close A then B → C5 → offline review.**
Capture A remains fixed300s; prepare commands first. No timeout extension/retry.
Every C script sets its own cwd/env/PYTHONPATH/demo.env/session. No Internet needed
on the SoftAP; C0 permits Home or an existing AP connection.

## C0 — Terminal C, USB/source preflight before any serial open

Connect Bridge USB and ST-Link first; close old ended console/debug/Voice clients.
Do not reset/reprogram boards. C0 checks committed v3/clean Voice worktree/source
hashes, RF4 artifacts/identity receipts and local Python/CLI files. It only stats/
resolves the expected Bridge by-path and runs read-only fuser ownership query;
requires the Bridge character device to exist and be unused. Optional Hand path
is logged to avoid mixing ports; no Hand access/retest. No serial port is opened,
no remapping, no ST-Link connection/reset/readback during C0.

Expected Bridge: `/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0`.
Expected Hand: `/dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0` (not used).
The actual ttyUSB number is recorded, not used as a replacement for the stable path.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/terminal_c0.sh
```

Enter PREPARED only when VM is physically absent/Hand released/firmware unchanged.
Require SOURCE/USB PREFLIGHT PASS. Missing/busy USB or any mismatch consumes the
preflight attempt, records failure/ABORT and stops before hardware communication.
Do not delete markers or retry. No incomplete setup is treated as firmware failure.

## B — Terminal B, open once/fresh actual VOICE ACK

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/terminal_b.sh
```

Wait FRESH ACTUAL VOICE ACK PASS, then1s for heartbeat; keep B open. Existing
readiness5s, one mode voice request/ACK deadline5s, startup/ELF checks retained.
Pre-ACK fragments stored separately; post-ACK reset/panic/mode loss aborts.

## A — Terminal A, current snapshot-only telemetry

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/terminal_a.sh
```

Existing HOTPLUG88+45 snapshot/companion capture; writes only diagnostic request
RAM, no halt/reset/flash reads. Retained profile2 with physical VM absent. Wait
at least5s current inhibited/settled samples; keep A/B through C1–C4.

## C1 — Terminal C, fresh admission/AP/connectivity STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/terminal_c1.sh
```

C1 uses current5s admission, switches only if not already on AP, verifies powersave
profile/actual off, sends restrictive UDP Stop. Require actual STOPPED/VOICE/IDLE/
active0/empty token and exit0, then type PASS. Never reuse the old text-session ACK.

## C2 — Terminal C, LIVE pending → short spoken STOP, then idle spoken device STOP

**NO `/confirm` in C2. No movement is authorized by this step.** Do not repeat the
three LOCAL confirmations from the offline run. Any unexpected START fails the
existing A/client guards; do not intentionally trigger it to test those guards.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/terminal_c2_mic_idle.sh
```

This uses actual UDP/device profile (no offline MockSink). Keep current gain/device/
position; no tuning. Allow READY in ordinary background without speech. Say
**Forward** once → require correct PENDING → say one **short natural Stop**.
Require device-confirmed STOP and pending cancellation without confirmation/START.
Then pause and say ordinary **Stop** while idle → require a second actual central
STOPPED/IDLE/active0/token empty. Finish **`/quit`**, require exit0. At launcher
review prompt type PASS only if all criteria hold, including no START.

Keyboard /stop, /cancel or shutdown STOP cannot substitute for these spoken STOP
checks. If recognition/startup/STOP fails, end and preserve this one attempt; do not
retry or continue to C3. Only restrictive shutdown is permitted on failure.
Human display/stdin remains direct; full evidence is pc/mic_idle/events.jsonl.
The old offline launcher90s budget is not reused; total A300s capture guard remains.

## C3 — Terminal C, ONE spoken Forward/explicit confirm/existing timer STOP

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/terminal_c3_spoken_forward.sh
```

Fresh5s admission and C1/C2 PASS are required. Existing PTT path: Enter to start
recording, say Forward once, Enter to finish. Check transcript and parsed FORWARD,
then type exact `/confirm ID` within10s. Incorrect/expired pending means cancel/end,
not another recording. No auto-confirm/replay/renewal.

Require actual ARM AUTHORIZED, START ACCEPTED/ACTIVE then existing200ms timer STOP
STOPPED/IDLE/active0/token empty and exit0. After STOPPED, allow at least2s while
A/B keep running before reviewing PASS, then C4. Source/heartbeat/UART120/160/200/
queue20, Monitor440ms, PWM/PI/Voice4s bounds unchanged. Do not wait for spoken ASR
STOP while active with VM absent. Any fault keeps its first cause; no clear/reset.
Timer200ms is a send schedule, not guaranteed physical STOP latency.

## C4 — Terminal C, further5s settled/off tail

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/terminal_c4_tail.sh
```

After Fresh settled output-off tail, Ctrl+C A then Ctrl+C B. On any earlier ABORT,
do not run C4 to mark complete; stop PC/A/B, preserve all evidence and go Home.

## C5 — Terminal C, return Home after A/B closed (also abort cleanup)

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/terminal_c5_home.sh
```

## Offline file review — Terminal C, Home, VM still disconnected

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash docs/testing/evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/offline_review.sh
```

Retain raw actual exits/ABORT/FAIL-INTERRUPTED, distinguish intentional operator
closure. File inventory is not automatic acceptance. Correlate live microphone
startup/transcripts/pending ID, short spoken STOP cancellation without CONFIRM/
START, idle spoken device STOP versus /quit cleanup STOP, then one PTT Forward
with explicit confirmation/actual ACCEPTED, central START/STOP/proof/counters and
settled inhibited tail. Do not infer active acoustic STOP or physical motion.

Full C0/B/A/C1–C5/review dry-run PASS in temporary fixtures: serial/ST-Link/Voice
clients/Wi-Fi/USB metadata/terminal interactions mocked; socket creation denied.
Missing/busy USB, missing pc parent, all3 per-kind once guards, closed telemetry
and unexpected mic-idle START tested. Synthetic logs are explicitly MOCK ONLY,
not new hardware results. Real directory/marker state remains fresh before run.
