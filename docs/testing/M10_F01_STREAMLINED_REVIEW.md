# F-01 — reviewed simplified continuation

18December2026. File-only software work. No hardware execution, firmware/runtime
change, build/flash/reset/readback or repeated functional trials. Host source/tests checkpoint7cf2afed is local only. This supersedes
older F-01 preparation commands; only fresh session08 is current.

## Retained failures and demonstrated defects

Session06: wrong host expectation18RPM; actual/source-reviewed target is30RPM.
[Exact raw/source reconstruction](M10_F01_TARGET_GUARD_REVIEW.md) preserves359 files,
99 paired samples/299 CLI and the original ABORT/exit/absent ending.

Session07: `/confirm 1` entered into a redundant Enter-only gate.321 original files
unchanged;87 paired raw samples/263 CLI exit0 decoded, all sampled output inhibited,
zero new START/generation/recovery. Actual starting starts counter1 belongs to
session06; it is not a new START in07. fault.once absent and Forward PC never
launched. Raw ABORT09:27:29.738892Z remains `Operator gate response mismatch: `.
[Session07 machine review](evidence/M10_SYSTEM/f01_streamlined_20261218_01/session07_review.json).

The full launcher review found a separate host lookback defect: Run.settle had
already required7s of post-boundary samples, then called Session.admit, whose
seconds+1 window could include the preceding ACTIVE/pre-recovery phase. The
retained old method rejects a deterministic active→fault fixture; the corrected
method proves ONLY post-boundary samples. It still requires7s in host AND central
clock, current delivered telemetry, paired schema/ACK, matching mode/fault,
stationary≥200ms, all output-off fields, gaps≤1000ms and stable hard/start/generation
counters. Any actual abnormal post-boundary row still aborts. No earlier ABORT is
retroactively changed and no hardware manifestation of this lookback bug is claimed.

## Entire executable path audit

| Path | Actual source/evidence check | Disposition |
|---|---|---|
| Identity/setup | Seven retained full-image files against reviewed candidates; Hand diagnostic, BridgeRF5, STM32F-01 OBSTACLE0.62 V3 source files unchanged | Keep pins/USB ownership/by-path. VM/deployment authorization explicit |
| Console admission | One-open57600→115200 initialization; bounded startup/clean readiness, Hand calibration/Neutral, actual central ACK | Unchanged guards; ordinary boot/RX stays in raw files |
| Idle/connectivity |7s stationary output-off, existing NetworkManager disable-format correction, runtime powersave off, direct VOICE STOP | Keep necessary admission. Home profile automatically read before Wi-Fi switch; no free-text profile dependency |
| Text pending | Actual V3 --text Forward creates pending intent; ARM/START happens only on explicit confirmation. Runtime cancels unexpected input and expires pending after10s | Remove pre-START Enter. Host filters invalid input without forwarding; one `/confirm 1` only after visible cue; no extension/automatic confirmation |
| Input handling | EOF is distinct from Enter; queued lines could be accidental old authorization | Drop pre-cue lines, require a new response. Correct harmless typos within original35s or PC10s/launcher20s; EOF/timeout remains fail closed. No command/K0 resend |
| Active/fault | RF5 motion_defaults30RPM, matched .043m wheels, Monitor440ms/period20ms; observed Forward+30000/+30000; fault origin8/stage4/reason1 | Exact30RPM target guard retained. Validate one START/generation, cap160, source/mode and first-cause440–460ms. Wrong fault/UNCERTAIN is ABORT, not expected exit2 |
| Recovery HAND | Deployed F-01 recovery-only MODE HAND requires actual off/stationary and returns HAND/FAULT | One explicit Enter; new epoch/ACK and7s fault/output-off. No movement authorization |
| Held K0 | Deployed b2_recover→icr_recover is transactional, cannot recover without source release/current proof | Physical K0 once, Enter attests the operation; automatic held/recovery counter checks. Electrical K0 edge not independently logged; retain this limitation |
| Released K0 | icr.h SAMPLE40ms/BEACON120ms; diagnostics have_rx alone not proof; b2_recover checks fresh/stationary again at actual K0 | Fresh local released/Neutral + VALID-only command0/current session, RX/sample40ms/beacon120ms with wrap. Explicit K0, exactly1 recovery, first cause retained |
| Fresh authorization | V3 ARM grants an idle Voice session, not motion; STOP retires it, CLOSE cleanup restrictive | One Enter explicitly authorizes VOICE→ARM-only→STOP. No second START, no implicit resume/retry |
| Ending | Raw child exit codes, ABORT-first policy, owned PC interruption/STOP, bounded cleanup and Home return | Preserve real failures/missing receipts; no invented successful ending |

Shared Session/capture/console/udp-stop/fault guards are AST-identical to the
pre-simplification30RPM version. Existing real IO methods unchanged; only a read-only
Home-profile lookup was added. Legacy audio sessions still require Whisper assets;
only explicitly non-audio independent scopes skip the unused binary/model. No PC
Voice, RF5 firmware, timeout, PWM, PI, VAD, protocol or motion-limit change.

## Verification and scope

34 focused host checks passed. Tests include exact retained session06 replay,
old lookback failure, corrected7s proof, actual post-boundary abnormalities,
invalid/queued input, unchanged deadline, EOF, recovery proof ages/wrap, source
pins/audio isolation and read-only Home discovery. No new native/firmware build.
Final mocks run the exact generated shells using real elapsed time for central
ticks and a realistic transfer delay. Corrected input shares the same polling path
as real operation, not the old immediate-prompt shortcut.

All10 final cases PASS, including the focused stale-proof/wrong-fault branches.
Final results are indexed at
`evidence/M10_SYSTEM/f01_streamlined_20261218_01/`. They cover normal input,
typo/premature input, delayed-but-fresh telemetry, EOF, pending expiry, wrong fault,
stale release proof, held-K0 recovery and cleanup failure. Each checked rerun is
blocked before mock IO. No completed hardware scope was repeated.

Prototype mock_normal is retained separately: it predates the final setup prompt/
Home discovery change and is not the final pinned launcher qualification.
Software/mock PASS does not establish physical Monitor/K0 recovery. Operator-only
session08 is unexecuted; use the [seven-step runbook](M10_INDEPENDENT_VM_OFF_OPERATOR_RUNBOOK.md).
