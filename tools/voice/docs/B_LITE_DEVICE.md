**15December PC runtime update:** clean human console + exclusive JSON evidence,
noise-safe pending policy, consistent worker health and explicit no-network
MockSink microphone mode are installed. Current RF4 firmware retained unchanged:
Hand772608/Bridge811344/STM Option C38092. See [current microphone instructions](MIC_RUNTIME.md).
Historical commands/identities below do not authorize another deployment.

**Current14/12/2026 update:** Bridge806384-byte UDPv2 image c8ba16ba…47872ba was
operator-deployed/full-readback PASS; the older NOT FLASHED/current-c3a0 statements
below are historical. HAND responsiveness candidate37524/9d837730…4434d5 remains
unflashed; VOICE protocol/4s/turn90 are compatible through source/focused host tests.
Laptop-only software work completed with114 PC tests/48 production-C platform
cases/16 native sanitizer executions/2 app-process loopback cases PASS. Process
PCM/ASR are scripted; actual microphone NOT RUN by operator choice. No firmware
change or physical acceptance follows. Pending invalid/ambiguous speech now retires
an older pending movement; fresh confirmation and no automatic START remain.
[Current closeout](../../../../graduation-thesis-wheelchair/docs/testing/B_LITE_VOICE_LAPTOP_CLOSEOUT.md),
[laptop mic + Fake UDPv2](../../../../graduation-thesis-wheelchair/docs/testing/B_LITE_VOICE_LAPTOP_RUNBOOK.md),
[physical runbook](../../../../graduation-thesis-wheelchair/docs/testing/B_LITE_VOICE_PHYSICAL_INTEGRATION_RUNBOOK.md).

# B-Lite device adapter — M9.2,14 December2026

**14/12/2026 Voice session UDPv2 implemented/host-tested; one Bridge build PASS, not flashed.**
Old PC end-to-end proof RPC is replaced by ARM500ms, single confirmed START with
actual central ACCEPTED, PC50ms generation-stamped heartbeat/source300ms and a
bounded Bridge50ms publisher. Cooperative relative clock ratio<=1.01/5s epoch,
no age renewal at arrival; STOP/expiry/reset/revoke retires nonce/cache. STM32/
Hand remain exact, central UART120/160/200/Monitor/4s unchanged. Nominal460/610ms
needs service/drift assumptions; conservative482/632 Bridge-ms under20ms/1% model,
not measured physical STOP. New device_session.py is installed in this repo.
33 actual STM32 platform integration tests,32 native sanitizer/normal executions,
68 PC regressions PASS. New Bridge806384-byte SHA c8ba16ba…47872ba, NOT DEPLOYED;
current board still has earlier failed c3a0 proof-chain candidate. New PC requires
new Bridge; no silent v1 device fallback. MOCK_ONLY v1/ASR/parser unchanged.
No hardware/flash/commit/push. Main repo owns voice_session_20261214_01 manifest,
B_LITE_M9_2_VOICE_SESSION_CLOSEOUT and SESSION_RETEST_RUNBOOK. Motor A startup OPEN.
Older pending-proposal/current-deployment notes below are historical.

Current device API: `UDPClient.open()` sends ARMv2; `start()` is one actual
START RPC after Session confirmation. `pump_keep(publish=True)`/UDPSink.service
are the nonblocking active loop; `keep()` is an alias, not synchronous heartbeat
ACK. `service(publish=False)` omits source packets for explicit VM-disconnected
loss gate while still reading central feedback. `--pulse-keeps 18` ends after18
source sends, no requirement for18 CONTINUING replies. v2 replies include epoch,
elapsed observation age and central report tick; client discards duplicates/
rollback/expired feedback and never substitutes STATUS for ACCEPTED. Source
clock is relative monotonic0..5000ms anchored at ARM receipt; nonce only authorizes
one START and then identifies that active stream. Raw timestamps/counters cannot
wrap into a new session. No auto ARM/START/reconnect or hardware control on import.


**14December KEEP correction implemented/host-tested; updated Bridge built once,
NOT FLASHED.** Active B_LITE_DEVICE CLI uses one nonblocking event loop:
`UDPSink.service()` → `UDPClient.pump_keep()`, KEEP50ms independent of ACK,
max4 outstanding/150ms timeout. Received proof only, conservative120ms age from
originating RPC send; no STATUS restamp, forged proof, catch-up or START replay.
Late/duplicate/reordered ACKs cannot roll proof back or restore terminal authority.
STOP cancels pending before send. Existing synchronous keep/heartbeat remain for
single-flight callers/explicit silence terminal query; do not mix with pending pipeline.

`--pulse-keeps 18` keeps explicit10s confirmation and sends priority STOP
immediately after18 KEEP sends (~0.9s), without waiting for ACK18. Bounded request
trace stays in RAM and prints at ending. Parser/ASR/mic behavior is unchanged.
Use only with the updated Bridge proof-history candidate after separate hardware/
deployment approval. Main repo owns final manifest and the complete three-terminal
runbook:
`docs/testing/B_LITE_M9_2_VOICE_KEEP_RETEST_RUNBOOK.md`.
`docs/testing/evidence/B_LITE/M9_2_VOICE/keep_correction_20261214_01/final_manifest.json`.
VM-OFF acceptance retained; do not repeat the old first-hardware checks below.
Motor A startup separate/untuned. No hardware/flash/commit/push in this task.

Host tests:16 PC+real-C virtual-network tests,6 legacy contract,68 existing PC
regressions PASS. Representative113ms delayed ACK completes18 KEEP→STOP; same
fixture synchronous control revokes. Beyond proof budget or uplink request reorder
fails closed. This does not uniquely locate physical network latency or accept
powered motion/physical STOP/microphone/full B2.

Earlier13December integration notes follow; old next-hardware instructions and
manifest selection are historical.

The existing English whisper.cpp1.8.2/tiny.en, five-command grammar,10s
confirmation and STOP bypass are reused. ASR/audio/model/parser were not rebuilt.
Select `--device-profile B_LITE_DEVICE` explicitly with `--udp 192.168.4.1:8765`. Default remains MOCK_ONLY.

Device ACKs come from matching STM32 UART RESULT, not UDP receipt. Modes are
selected only by the operator through Bridge USB, then decided centrally.
KEEP50ms is scheduled from send time; mock100ms is unchanged. Echoed central proof
is never replaced with cached newer STATUS. COMPLETED/LIMIT/REVOKED/FAULT are
terminal and cannot replay/start a new intent. Forward/backward remain capped4s;
longer continuous operation has not been accepted. Turns reuse90-degree backend.

For the first hardware check, physically disconnect VM and use the main repo's
`docs/testing/B_LITE_M9_2_VOICE_VM_OFF_RUNBOOK.md`. Its `--vmoff-check stop` sends
STOP200ms after START send; `--vmoff-check loss` omits KEEP and queries once250ms
later, expecting REVOKED (CLI exit2). Both still require real explicit confirmation;
neither is a physical cutoff or fake firmware grant. `/stop` remains immediate.
Microphone is not listening during ACTIVE in this one-utterance CLI.

Software tests/builds are distinct from flash/hardware verification. Main repo
manifest `docs/testing/evidence/B_LITE/M9_2_VOICE/software_20261213_02/final_manifest.json`
records both repositories, exact firmware and unchanged Hand. No board accessed,
firmware flashed, motor command, commit, tag or push during implementation.

Reproduce focused PC verification, after building the main repo host seam:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
make -j1 -C tests/icr_lite build/voice_host_server
cd /home/kietnt/Projects/graduation-thesis-voice
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tools/voice:tools/voice/tests \
M92_HOST_SERVER=/home/kietnt/Projects/graduation-thesis-wheelchair/tests/icr_lite/build/voice_host_server \
python3 -B -m unittest test_device test_core test_udp -v
```

Only loopback sockets and production C core/backend with simulated encoder/output
IO are exercised. No ASR/model benchmark or physical motion proof. Existing72-test
mock baseline remains historical, separately from focused current results.
