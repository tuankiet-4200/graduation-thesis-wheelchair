# Natural Triple VOICE-to-HAND acceptance and host settling correction

18December2026. Offline review; no firmware/build/flash/readback/reset/hardware action.
Preserve the complete `hardware/m10_rf5/hand_timing_20261218_01/` deployment/trial
(291 files). Original ABORT and capture FAIL/INTERRUPTED remain unchanged.

## Supported functional result

Hand timing app776240 SHA06c4e9c390f7a43a979cf3afaae9760d28046f6c4c45482343e8f2d8e18dea37
is now actually deployed: MAC matched, all three full image readbacks byte/SHA PASS,
worker exit0 and application reset completed in the approved deployment. Bridge
RF5 and STM32 F-01 identities are retained; Voice V3 unchanged.

Actual edge records show presses192/187/167ms, gaps148/229ms, third qualified release
n=3 COMPLETE, total943ms. REQUEST gesture1/attempt1/query0 follows; central outcome10/
selected1/state0 epoch9ada91a572687051, matching Bridge submitted1 and Hand CONFIRMED/
known1/actual1/epoch same. **SCOPED HARDWARE FUNCTIONAL PASS: natural VOICE-to-HAND
mode switch with zero START.** No minimum1s was imposed. This scope is independent
of the later host ABORT; do not repeat this Triple solely to obtain a clean campaign.

77 snapshots/232 CLI receipts hash/decode/companion ACK PASS; full raw serial
reconstruction and source/script pins verified against preserved helper preimages.
All samples zero START/generation/output and no new hard/UART/parser/overflow fault.
Counter deltas: starts/icr_starts/generation0, icr_stops+5, comm_soft0, comm_resyncs+1,
comm_hard/UART/parser/overflow0. STOP steps align with admission and released button/
mode transition; two increments share one sampled interval, so do not claim separate
sample timestamps for each STOP. Resync increment appears at tick15633866, the sample
after HAND mode at15633549, with comm_soft unchanged; it is consistent with fresh
HAND source admission and is not evidence of a new proof-expiry incident.

## Exact settling failure

| Evidence | Value |
|---|---|
| Central HAND ACK host receipt UTC |2026-12-17T19:51:51.443677Z |
| ACK host monotonic |67737.355154353s |
| First post-ACK snapshot request |ACK+0.019790274s |
| Post-ACK samples at abort |22 |
| Central first/last post-ACK ticks |15633549 →15640337 |
| Central settled proof span |6788ms |
| Last snapshot receipt |ACK+6.858174225s |
| Original ABORT UTC |2026-12-17T19:51:58.473156Z |
| Host ACK-to-ABORT |7.029479s |
| Last sample approximate age at abort |0.171305s, fresh under existing1s guard |

The caller waited for seven **host** seconds after ACK, then invoked a one-shot
assertion requiring seven **sampled central** seconds. The next complete snapshot
had not yet arrived. No safety or firmware failure is demonstrated: the 6788ms
proof was valid but incomplete. Do not round it up or claim the historical seven-
second settling gate passed. Host timestamps compare on PC; central tick differences
compare on STM32. No clock synchronization or physical disconnection timestamp is
inferred. A/B actual exits-2 followed supervisor cancellation and remain preserved.

## Minimal host correction

`SettlingPending` distinguishes accumulating duration from genuine failure.
`triple_gate_ready()` checks current freshness, correlation, output/fault/counters,
mode and sample gaps BEFORE reporting duration pending. It still requires ≥7 host
seconds AND ≥7000ms of post-ACK central samples requested after the ACK. The caller
polls only this typed pending condition within the same original40s toggle deadline;
it does not retry a click, issue a command, reset a budget, or catch other safety
failures. Pending emits one concise WAIT cue rather than aborting. Genuine START,
output, fault, stale/gapped telemetry, wrong mode/correlation and durable ABORT remain
fatal. Existing STM32, PC transport/STOP/deadlines and all motion firmware unchanged.

Seven focused regression tests PASS, including exact old-code reproduction using
retained raw rows, pending6788ms then a labelled synthetic330ms next sample to prove
7118ms (not invented historical evidence), unchanged40s expiry and genuine fault
rejection. Actual one-terminal remaining-direction scripts mocked PASS: initial HAND
admission ACK, ONE physical Triple to VOICE, no serial VOICE setup command, no START/
microphone/flash/readback, normal closure and repeat blocked. No broad/native/firmware
campaign repeated. Evidence: `evidence/M10_TRIPLE_CLICK/settle_voice_20261218_01/`.

## Remaining scope

[Single-terminal HAND-to-VOICE runbook](M10_HAND_TO_VOICE_RUNBOOK.md). It reuses all
verified deployment files, admits HAND with a fresh actual console ACK, then tests
only the remaining physical Triple to VOICE and its complete settled tail. No new
deployment preparation/markers or fake prior acceptance markers are generated.
Held-source/F-01/system/obstacle/IWDG/ground scopes remain separate and unchanged.
