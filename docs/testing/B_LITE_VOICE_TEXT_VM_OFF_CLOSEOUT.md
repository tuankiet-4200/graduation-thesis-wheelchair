# Voice text VM-OFF — scoped logical START/STOP PASS

Actual operator session:
`evidence/B_LITE/hardware/m9_2_voice/text_vmoff_20261216_01/`.
Focused offline review:
`evidence/B_LITE/M9_2_VOICE/text_vmoff_closeout_20261216_01/verification.json`.

**CLOSED: one logical text→PC UDP→Bridge UART→STM32 Forward START/STOP, VM-OFF.**
No microphone, acoustic STOP, physical motor/encoder response, powered or general
communication reliability acceptance follows. VM physical disconnection and return
to Home Wi-Fi are operator-confirmed, not independently measured electrical/network facts.
No new hardware execution, diagnostic campaign, firmware/build/flash/reset/readback.

## Identity, raw integrity and admission

Retained RF4 Hand772608/f5dfbd47…, Bridge811344/d17b2971…, STM Option C38092/
1bfef681… and manifest6316f535…4025 match saved artifact/deployment receipt hashes.
No redundant live identity read. PC baseline3cf6a8de plus approved indoor calibration
patch is pinned by actual source hashes; checkpoint is not falsely claimed clean.

Original session files inventoried without alteration. All866 capture files match
saved hashes; all865 CLI commands exit0/log hashes verified. Re-decoded every raw
88-word snapshot and45-word companion:288 pairs match JSON exactly, paired tick/
schema/ACK valid, ACK167–454 contiguous. No sample violations; tick gaps≤1s.
Fresh actual MODE_RESULT outcome10/selected4/state0, session b1da07b50a031a29,
matches console raw ACK boundary. No post-ACK boot/reset/panic in retained console.

Current5s output-off admission preceded both clients. UDP idle STOP actual central
STOPPED/VOICE/IDLE/active0/token empty, RTT26.281199ms, result stamp3421494.
Both PC clients exit0 with no guard_error; no ABORT. Operator reports typing
`/confirm 1`; pending1 and the following ARM/START trace corroborate the explicit
confirmation path. Exact stdin keystrokes are not separately recorded.

## One intended Forward and STOP before expiry

| Event | Central timestamp / evidence |
|---|---:|
|ARM AUTHORIZED|3463138; PC RTT30.182450ms|
|START ACCEPTED/ACTIVE|3463166; PC RTT18.838041ms|
|Motion Forward generation starts|3463174|
|Only sampled active row, index176|3463176|
|Bridge publisher CONTINUING reports|3463192,3463235,3463276,3463317|
|Last accepted UART RX / genuine proof|3463331 /3463317|
|Bridge ICR_STOP and Motion stop_ms|3463368|
|Central RPC STOPPED/IDLE result|3463374; PC RTT26.408159ms|
|Retained proof expires|3463477 =3463317+160|
|Last-RX expiry would be|3463531 =3463331+200|

PC requests are ARM1, START2, KEEP3/4/5, STOP6; all correctly correlated with the
same PC session. Three PC KEEP requests return CONTINUING. The fourth CONTINUING
report is associated with request2 and the initial autonomous Bridge UART publisher
refresh, not an extra PC KEEP or START. Central accepted count+6 is consistent with
ARM+START+4 publisher refreshes; backend refreshes+4.

Motion stop precedes genuine proof expiry by109ms and RX expiry by163ms. Actual
central STOPPED result also precedes proof expiry by103ms. Consequently this STOP
is independently evidenced before freshness expiry; it is not merely a STOPPED
ACK after an expiry. PC STOP send is200.399314ms after START send. STM32 Motion
start→stop interval is194ms. These are separate clock/semantic intervals, not a
physical stopping-latency measurement or WCET bound.

Exactly one starts/icr_starts increment, request1/generation1, ICR intent3 and
Forward command1/MOTION_FORWARD2. Active sample has authorized1, drive_permit1,
PI mask3, targets RIGHT/LEFT30000 millirpm. PC active ID2, UART intent3 and backend
request1 belong to different numbering domains; they are not mismatched commands.
No direction changes/extra generation/restart, hard or Monitor fault observed.

The one active sample is only2ms after Motion start. STBY/CCR/duty are0 in that
sample and all288 samples; this does not establish their continuous waveform or
whether an output transition occurred between samples. Logical PI enable is
observed (pi_enables+2 represents two PI instances), not motor energization.
Raw encoder counters remain0; no physical-motion claim is supported or needed.

## Counter attribution

| Delta | Supported explanation |
|---|---|
|starts+1 /icr_starts+1|single intended Forward|
|icr_stops+1 at idle C1|ICR_V_STOP→icr_stop_local; no active source to reset|
|icr_stops+2 around active STOP|Bridge reset of active source queues ICR_STOP (sourceBRIDGE2, latched3463368), then restrictive ICR_V_STOP produces STOPPED3463374; both increment stops|
|comm_resyncs+1|fresh ARM/OPEN source clears inherited comm_hold before START, source-order attribution supported by AUTHORIZED and accepted counters|
|comm_soft+1|saved proof expires3463477 after authority/session already retired by STOP|

`comm_soft` uses cause1/source-proof expiry; saved ages are RX146ms/proof160ms.
The soft path itself does not increment `stops`. Session advances once29→2a on
STOP, matches STOPPED and final snapshots, and does not retire again at expiry.
Do not interpret three stop-counter increments as three motion sessions or assign
the later idle proof-expiry event as the initiating active STOP cause.

Counter transitions are bounded by sampled rows: idle stop5→6 at row41; active
stop6→8 and soft6→7 are both seen in row177. Exact packet timing/order attribution
uses retained stop provenance, result stamps and deployed source (`vbl_reset`,
`vbl_take`, `icr_voice_receive`, `icr_stop_local`, `comm_interrupt`), not an invented
per-packet UART trace. UART/parser/overflow/comm_hard deltas0; no new communication
redesign or generic baseline is justified by this scoped capture.

## Final tail and intentional closure

After STOP: row177 STOPPING/stationary110ms; row178 tick3463793 returns IDLE/
stationary410ms. Rows178–287 are110 settled/off samples spanning33592ms, ending
tick3497385/stationary34007ms. All authority/intent/command/targets/drive permit/
PI/STBY/CCR/duty off, no fault/FIRST_FAULT, no restart.

operator_finished saved07:12:04.144325UTC after fresh tail admission. Last sample
07:12:10.546055 precedes console_ended07:12:12.872876/ACKtrue. Operator confirms
Ctrl+C A then B according to runbook. Raw capture remains exactly
`FAIL/INTERRUPTED: KeyboardInterrupt: `, not edited to PASS. Classify this separately
as intentional operator closure after completion; no ABORT/spontaneous runtime
failure is evidenced. Initial zero-incident HAND failures and all older interrupted
sessions remain unchanged.

Next: [one offline MockSink microphone runtime verification and spoken VM-OFF plan](B_LITE_VOICE_INDOOR_MIC_VERIFY_RUNBOOK.md).
Keep the current software-tested indoor VAD unchanged. No new recording campaign,
optimization, powered operation or automatic hardware action is authorized here.
