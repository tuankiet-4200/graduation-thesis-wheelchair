# Spoken indoor V3 VM-OFF — scoped integration PASS

Actual operator session:
`evidence/B_LITE/hardware/m9_2_voice/spoken_indoor_v3_vmoff_20261216_01/`.
Review: `evidence/B_LITE/M9_2_VOICE/spoken_vmoff_closeout_20261216_01/verification.json`.
Classification: live microphone startup, Forward pending, speech-supported device
STOP while pending/idle, and one explicitly confirmed PTT spoken Forward through
central logical START/timer STOP **PASS in this VM-OFF scope**. No powered motion,
active spoken STOP or statistical recognition reliability acceptance.

## Integrity and identity

Retained RF4 Hand772608/Bridge811344/STM Option C38092 and saved identity receipts
match exact artifact hashes. PC854c032c/demo-voice-pc-indoor-v3 source hashes match;
checkpoint/firmware unchanged. USB preflight recorded expected by-path→ttyUSB1,
Hand separate ttyUSB0, fuser exit1/no owner, no remapping. No new readback/reset.
Fresh actual VOICE ACK matches raw console boundary; no post-ACK reset/panic found.
All1487 capture file hashes and1486 CLI exit0 logs verified, all495 raw88-word
snapshot/45-word companion pairs decoded exactly against JSON, matching tick/ACK/
schema. Source/command hashes and original offline inventory verified. No sample
violations or ABORT; no new hard/UART/parser/overflow counter increments.

## C2 STOP origins and pending cancellation

C2 persistent actual mic READY, keyboard_stop_only=false. No CONFIRM_RESULT and
no START in130 telemetry samples during the C2 process. The first “Fort.” is
unsupported/rejected, and a clipped-tail “forward.” is incomplete/rejected; both
remain genuine observations. One subsequent complete Forward produces pending1.

| STOP | Central STOPPED stamp | Evidence/classification |
|---|---:|---|
|1|8774858|Stop transcript sequence2, ASR completed16540.364824; UDP send16540.369202; speech-supported idle STOP before valid pending|
|2|8789540|pending1 precedes Stop sequence6; ASR completed16554.906491, send16554.906847; speech-supported pending cancellation, no confirm/START|
|3|8797998|Stop sequence7; ASR completed16563.277818, send16563.282940; speech-supported idle STOP|
|4|8807825|normal app exit boundary; no matching Stop transcript; shutdown/keyboard STOP, excluded from spoken acceptance|

All four return actual central STOPPED/VOICE/IDLE/active0/empty token. The first
three complete Stop transcripts arrive immediately after the priority STOP event
is serviced because the worker sends the mailbox **before** reporting recognition.
Their subsequent DISCARDED_STALE_AUDIO before_barrier records reflect the new STOP
boundary; they do not mean that safety STOP was discarded. Pending is retired by
the second STOP, not by confirmation or a new START. No keyboard cancel substitute
is needed to explain that cancellation.

The raw reason intentionally combines “speech/keyboard”; there is no separate
keystroke audit or per-origin serial. Therefore exact transcript/ASR/send timing
and operator report support speech origin for three events, but cannot formally
exclude simultaneous keyboard input. Fourth STOP has no speech support and is
classified separately. No claim of independently instrumented acoustic STOP latency.
Both workers exit0, first_exception/unhandled_timeout null, no FAIL_CLOSED.

## C3 one Forward START and independent timer STOP

PTT actual speech Forward, parsed FORWARD/continuous, pending1 explicitly confirmed
by operator. PC ARM/START/3 KEEP/STOP trace corresponds to one central run:

| Event | STM32 / PC evidence |
|---|---|
|ARM AUTHORIZED|8847372, RTT25.294ms|
|START ACCEPTED/ACTIVE|8847393, RTT25.256ms|
|Motion start|8847392|
|Only active snapshot|8847593; generation2/request2/command1/intent7|
|Targets/output|RIGHT/LEFT30000millirpm, authorized1/drive1/PI3/STBY1/CCR160,144|
|Motion stop / Bridge source2 STOP|8847596|
|RPC STOPPED/IDLE|8847602, RTT24.993ms|
|Saved accepted RX / proof|8847559 /8847533|
|Proof expiry|8847693 =8847533+160; RX age134/proof age160|

The close timestamps start_ms8847392/result8847393 describe different stage
observations, not inconsistent numbering; application request2/UART intent7 are
also different numbering domains. Central Motion interval204ms; PC STOP send is
200.134748ms after START send. STOP precedes proof expiry by97ms; STOPPED result
precedes expiry by91ms. Explicit timer STOP therefore independently precedes
freshness expiry. No claim of physical stopping delay, WCET or continuous waveform.

Exactly one new starts/icr_starts increment, generation1→2, Forward targets both
30RPM. Sampled STBY/PWM/PI really enabled logically, unlike the earlier text capture,
but VM was operator-confirmed physically absent, raw encoders remain0. This is not
wheel motion or Monitor startup efficacy acceptance. No FIRST_FAULT/Monitor fault.
PTT `--mic` explicitly does not listen during ACTIVE; C3 proves no active spoken STOP.

## Deltas and tail

icr_stops8→15 (+7) = C1 idle UDP STOP1 + C2 three speech-supported STOPs/one
shutdown STOP4 + C3 active Bridge ICR_STOP and restrictive Voice STOP RPC2.
All five idle RPC STOPs leave the prior motion stop timestamp unchanged; C3 records
Bridge source2/stop_at8847596 then RPC STOPPED8847602. The later proof-expiry path
does not increment stops. Do not count seven motion trials.

comm_resyncs+1: fresh ARM/OPEN source clears inherited hold before START.
comm_soft+1: saved proof expires8847693 **after** explicit STOP retired authority;
session2b→2c advances once at STOP, not another active revocation. refreshes+4
comes from the Bridge autonomous UART publisher, not the count of PC KEEP requests.
comm_hard/UART/parser/overflow deltas0. No transport tuning/diagnostic campaign
is justified by these already-explained counters.

Row355 tick8847901 is inhibited IDLE, zero targets/authority/PI/STBY/CCR and settled.
140 final settled/off samples span43068ms, ending8890969/stationary43366ms; no
restart. Raw status stays `FAIL/INTERRUPTED: KeyboardInterrupt: `. operator_finished
precedes last sample and console end; operator confirms planned Ctrl+C after tail.
Record intentional closure separately, not spontaneous runtime FAIL, and never
rewrite original evidence. VM-OFF acceptance is closed; no repeated test required.

## Progression

No blocking software/evidence defect prevents proposing one unloaded powered
rehearsal. STOP-origin instrumentation is a stated limitation, not a reason to
repeat VM-OFF. Physical wheel response/MOTOR-STARTUP-01 and active spoken STOP
are still unverified in current integrated scope. Source inspection confirms the
persistent runtime continues listening in ACTIVE by default; `--keyboard-stop-only`
would disable it and must not be used for that objective. Six focused existing fake
owner tests plus default ACTIVE enabled/mailbox-stop check PASS; no microphone,
inference or hardware used by Codex. V3/RF4 unchanged.

Proposed [single powered rehearsal](B_LITE_VOICE_POWERED_V3_REHEARSAL_RUNBOOK.md)
uses persistent mic, one confirm/START, immediate short spoken STOP, keyboard and
physical cutoff fallback, settled output-off/disconnection. Approval is still
required separately. No rider/ground operation or full safety acceptance follows.
