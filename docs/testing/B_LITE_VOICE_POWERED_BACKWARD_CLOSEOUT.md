# Powered Backward and active spoken STOP — scoped closeout

Original `evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01/`
remains **ABORT/FAIL**, initiated by Left microphone startup rejection. Do not clear
ABORT, delete once markers, reuse this campaign or relabel it PASS. Independently,
Backward and active spoken STOP functional evidence is sufficient for the secured,
unloaded raised-wheel bench; do not repeat Backward merely because Left failed.

[Reproducible read-only correlation](evidence/B_LITE/M9_2_VOICE/powered_backward_closeout_20261216_01/review.py),
[derived verification](evidence/B_LITE/M9_2_VOICE/powered_backward_closeout_20261216_01/verification.json),
[original file hashes](evidence/B_LITE/M9_2_VOICE/powered_backward_closeout_20261216_01/original_artifact_hashes.json).
Derived outputs are exclusive; original raw files are untouched.

## Raw identity and Backward

Verified all964 files in operator inventory, all905 capture hashes and904 CLI
exit0 commands. Decoded all301 raw88-word snapshots and45-word companions and
compared every field/tick/ACK to JSONL. All62 PC hashes, indoor V3854c032c clean
worktree, preparation pins, RF4 artifacts and retained identity receipts match.
No new live firmware readback. No sample violations or new hard/UART/parser/overflow.

Actual `backwards.` → BACKWARD/continuous pending1 → manual confirmation → ARM
AUTHORIZED (RTT19.339ms) → START ACCEPTED/report13162235 (RTT23.109ms).
Motion start13162234, stop13164609: **2375ms**. Exactly one generation5→6,
starts5→6/icr_starts5→6, command2/intent3. Seven ACTIVE samples have normalized
RIGHT/A−30000 and LEFT/B−30000 millirpm, authority/drive/STBY1/PI mask3. Sampled
CCR1 127–149 and CCR2 78–120 stay below160. Raw encoder changes to first settled
sample: A+1288, B−1367, consistent with existing A sign normalization and Backward.
Operator reports Backward successful and motors stopped on active STOP. No separate
per-wheel observation form was completed before abort; do not invent one, a speed
calibration or a physical stop timestamp from PWM/counts alone.

ASR sequence5 `Stop.` started20888.280188808 after accepted START20888.049360132;
ASR completed20890.376678827. STOP request47 sent20890.378472591 /
09:51:48.903865Z; actual STOPPED/VOICE/IDLE/active0/token empty report13164616,
RTT30.201ms. Clip metadata is complete=false/end_reason=clipped_tail. Retained
V3 intentionally accepts parsed restrictive STOP from incomplete clips; movement
completeness criteria are not bypassed. Worker publishes priority STOP before
owner logs transcript; the later pre-boundary discard prevents replay. No LIMIT,
worker exception or unhandled timeout preceded this active STOP. Shared mailbox
enum does not audit individual keystrokes: speech attribution is supported by
ASR/code/operator correlation, not a stronger nonexistent input-origin field.

Later `/quit` idle STOP is separate at09:51:55.797475Z/report13171570, about6.894s
after active STOP send. It cannot explain the earlier Motion stop. Last accepted
proof13164535/RX13164581 expires13164695. Motion STOP precedes expiry by86ms,
STOPPED report by79ms; central4s deadline13166234 is1625ms later than STOP.
Thus neither proof expiry nor RUN_LIMIT initiated this stop.

87 consecutive output-off samples13164641–13191392 span26.751s.85 settled IDLE
samples13165277–13191392 span26.115s, all authority/intent/command/output/targets/
STBY/CCR/PI off. Existing7s tail/fresh5s admission passed at tick13178988,
operator PASS09:52:04.439273Z; Backward PC exit0/no guard error. Initial READY had
79 warmup frames,118 startup frames, one reacquisition/discarded19calibration frames,
noise floor0.003907199879, selected threshold0.009767999697; no claim of general
startup reliability from this one successful acquisition.

## Exact Left startup failure

Left log has only STARTUP, FAIL_CLOSED and WORKER_DIAGNOSTICS. No READY, ASR
transcript, pending confirmation, ARM or START. `first_exception`:

- component: `capture`; exception: `AudioError`.
- message: `VAD calibration too noisy; lower input gain/quieter room; no READY`.
- exception monotonic20917.042485887; startup phase FAILED.
- warmup50, startup70/120, calibration20/20, reacquisitions0, discarded0.
- calibration DC range257.671875PCM <262.144; maximum absolute calibration DC218.275
  <327.68; saturated samples0. Warmup max absolute DC2331.759375 was discarded.
- noise floor0.008772369034750559; required threshold0.021930922586876397;
  unchanged rejection threshold0.020/base0.008. Required exceeds permitted cap.
- calibration maximum RMS503.5257646768032PCM; peak criterion was not the initiating
  rejection. selected_threshold0.008 is the uncommitted default after failure,
  not an admitted operating threshold/READY.
- startup deadline20917.825196548; failure before deadline,70<120frames. No exhausted
  startup budget, no ASR timeout: unhandled_timeout=null, inference=null,
  asr_timeout_serial0. Both workers exit0 through cleanup; application actual exit2.

The bounded calibration noise-floor criterion rejected this measured startup.
This does **not** establish where the energy came from: ambient speech/noise,
gain/capture behavior, mechanical/electrical source are not isolated by aggregate
statistics. Do not assume a quieter room, blame firmware, extend startup, lower
protection or undertake general VAD optimization. Existing fail-closed response
worked; no specific runtime/firmware defect is established by this evidence.

No Left or Right START occurred: every new active sample is command2/generation6,
aggregate starts+1 only. Right directory absent. Subsequent invocations correctly
stop at original ABORT rather than bypassing it. The Left started marker denotes
PC launch intent, not central movement.

## Counters and overall ending

| Counter | Delta | Attribution |
|---|---:|---|
| starts/icr_starts | +1/+1 | Backward only |
| icr_stops | +4 | C1 idle1 + active Backward Voice close/Bridge STOP2 (row214) + quit idle1 (row237) |
| comm_resyncs | +1 | Single fresh Backward ARM |
| comm_soft | +1 | Post-stop expiry13164695, cause1/beacon_age160/RX_age114 |
| comm_hard/UART/parser/overflow | 0 | No new incident |

Left startup failure happens before device transport and contributes no movement
or STOP. A status preserves `ABORT latched`, with original C/left reason
`StopSession: PC actual exit=2` at09:52:15.665274Z. It is neither planned Ctrl+C
nor capture-budget expiry. Final normal disconnection artifacts are absent;
current operator instruction keeps VM disconnected, but no exact physical cutoff
time can be inferred. Home Wi-Fi return and offline inventory are recorded.

Scope excludes statistical recognition/startup/STOP latency guarantees, loaded/
ground motion, physical90deg turn accuracy and full safety acceptance. Existing
Forward/Backward supported functional observations and all raw ABORTs/checkpoints
remain separate. Only Left/Right remain; [fresh persistent-mic proposal](B_LITE_VOICE_PERSISTENT_TURNS_RUNBOOK.md)
requires separate powered operator approval, VM disconnected until then.
