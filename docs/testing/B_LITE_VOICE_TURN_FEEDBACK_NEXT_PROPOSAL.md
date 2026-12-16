# Remaining Left/Right after feedback silence — targeted proposal only

No hardware authorized by this document. VM remains physically disconnected.
Previous `powered_turns_persistent_v3_20261216_01` approval is consumed; ABORT stays.
[Evidence and limitations](B_LITE_VOICE_TURN_FEEDBACK_SILENCE_REVIEW.md).

There is no demonstrated production defect to correct. The148ms PC feedback guard
correctly fails closed when no admitted advancing observation arrives. Newer central
STATUS reached Bridge while PC's last admitted report remained older; individual
UDP forwarding, host packet arrival and silent filters are unobserved. Changing
148/150/300ms, proof120/160/200/queue20 or motion/Monitor limits would hide uncertainty.

The shortest justified physical completion method is ONE fresh two-turn campaign
with the existing RF4/V3/single-mic workflow and ONE passive host UDP recorder.
Proposed identifier `powered_turns_feedback_once_20261216_01`; **not prepared,
approved or executed**. Do not reuse previous failed directory or clear ABORT.
Before seeking execution approval, prepare/hash-pin fresh A/B/C scripts and mock
any recorder orchestration; unchanged runtime/firmware/checkpoints remain frozen.

1. Prepare all terminals, fresh source/USB preflight, actual VOICE ACK, off-state
   admission and STOP connectivity while VM disconnected. Retain source/model/
   artifact hashes and prior verified deployment identities; no redundant readback.
2. Start bounded passive packet recording BEFORE connectivity STOP on existing
   interface wlo1, filtered only to host192.168.4.1 and UDP port8765. This captures
   the initial RTT and active exchange in one artifact. `/usr/bin/tcpdump` is
   present (filesystem availability checked only); operator must verify required
   capture permissions/readiness while VM OFF. No packet capture was run by Codex.
   Recorder failure blocks power/movement; no blind trial without its evidence.
3. Retain fixed600s host capture/180s app budget and all gates/limits; no live
   extension. Record to file without per-packet terminal printing, keep capture
   start/end metadata and packet-drop statistics. No ptrace/strace on active owner,
   socket proxies, packet injection, extra firmware diagnostics or per-packet UART
   logging. Passive recording does not change the protocol, guarantee delivery or
   override existing health/load guards.
4. Operator secures fixture/raises unloaded wheels/no rider/cutoff ready. After
   powered idle PASS, one persistent mic READY, spoken Left, one manual confirmation,
   actual central COMPLETED and explicit observation of both wheels/directions.
   Then /pause, existing independent7s off/current5s settled gate, RIGHT GATE PASS,
   manual /resume, fresh Right speech/confirmation, actual central COMPLETED.
   Exactly two planned STARTs maximum; no Forward/Backward/extra STOP exercise.
5. Finish /quit/off settling/physical VM disconnection/post-cut tail, close A then B,
   return Home, physical observations and offline correlation. On ANY unexpected
   behavior, cut/disconnect VM immediately, preserve ABORT/raw and end without
   retry/extra confirmation/resume. If Left fails, Right is not attempted.
6. Correlate packet directions/endpoint/session/request/token/epoch/report progression
   and PC send/event clock pairs offline. Separate repeated START-id observations
   from first-reply trace timestamps. Pcap records host-interface visibility, not
   application recv() or guaranteed radio delivery; acknowledge that boundary.
   Timely matching advancing packets at host plus silence narrows PC receive/
   processing/filter handling. Their absence narrows Bridge-send/network delivery,
   without declaring a specific radio cause. If another failure occurs, stop and
   review this one artifact before proposing a targeted change; no diagnostic loop.

Forward/Backward/spoken STOP functional closeouts remain unchanged. Left/Right
still need actual central COMPLETED, encoder/output correlation and operator
physical observation. Raised wheels do not prove90deg ground-turn accuracy,
statistical recognition/communication reliability or full powered safety.
