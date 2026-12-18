# Session07 serial-open closeout and focused simplification

18December2026. Offline review only; original ABORT unchanged.

Session07 RX/P0/C0 passed. Official B aborted2026-12-17T18:51:37.754883Z because its
all-startup accumulator contained earlier bad bytes. No console TX record exists;
no official VOICE request, PC or SWD capture was started. It is not a firmware PASS
or firmware failure verdict. All32 session files are preserved by the small inventory
in evidence/M10_RF5/simple_console_20261218/session07_preserved.json.

## Evidence and bounded conclusion

Hand8325 bytes/26 non-text bytes, all corruption in the first returned chunk. Its
old CONTROL_INPUT uptime130678ms prefix is followed by POWERON_RESET, ROM/app boot
and new uptime; calibrated Neutral later appears at4173/4673ms. Bridge4805 bytes,
zero non-text bytes, POWERON_RESET and readable SoftAP/application logs. Both boot
headers were received approximately21ms after the first Hand chunk. The capture
ended after4.884s; it does NOT itself prove the newly required clean window.

Both pyserial and actual kernel settings were115200/8N1/no flow, exclusive ownership;
DTR_requested=false/RTS_requested=false. Kernel HUPCL was on. Installed pyserial3.5
POSIX opens the descriptor, configures it, applies DTR then RTS and flushes pending
input. Preassigned false states do not prove absence of driver/open electrical
transients. POWERON_RESET does not uniquely distinguish supply/EN/USB line behavior;
no electrical trace exists. Evidence is consistent with serial-open lifecycle/startup,
not a demonstrated firmware defect or deliberate helper reset. Do not run a new
reset/power/diagnostic campaign to assign a cause without need.

The host defect is accumulation of every initial bad byte as a permanent veto even
after readable calibrated startup. Separate RX qualification/reopen also cannot
prove the next open is clean. Seven previous campaigns and their independent scopes
remain historical; no ABORT/FAIL/markers or timestamps are rewritten.

## Minimal correction

- One open per port per independent phase; no diagnostic/reopen prerequisite.
- Keep all returned/queued startup bytes, including noise. A tiny installed3.5
  Serial subclass suppresses only its implicit input flush. No input reset, flash
  or explicit board reset API is called. DTR/RTS false before open; clear HUPCL on
  that descriptor. This is not a guarantee of no electrical edge in the adapter.
- Only first5s may contain initial corruption/POWERON boot records; non-POWERON
  reset reason, panic/brownout/fault always fail. Require5 clean seconds and≥3
  Neutral/cal1/OK records spanning≥1s, latest≤1s old, maximum30s to request VOICE.
- Lock initialization before sending VOICE; require actual central IDLE/VOICE ACK
  within existing5s. Subsequently reject any corruption/reset/calibration loss,
  Hand stream stale>2s; existing central≤1s freshness and all output/authority/
  transport/motion guards stay intact. Bridge can be silent while idle; actual
  requested ACK provides fresh Bridge/central response, not cached boot text.
- Small one-terminal launcher reuses existing preflight/identity/C1/PC/capture code,
  performs non-interactive stages and saves actual child exits. Physical actions
  and movement confirmation remain manual. No firmware or Voice runtime change.
- Triple/held-source/resume zero-START phase closes independently. F-01 uses its
  own admission/capture and one manually confirmed START; no fake Triple marker.
  Historical session06 pending and negative-click scopes are reused, not repeated.

Nine focused tests PASS, including actual session07 replay (its missing clean tail
is explicitly synthetic test input), late corruption/reset/calibration loss/stale
rejection, mocked DTR/RTS/no-flush/HUPCL open, independent phase prerequisites and
unchanged safety/F-01 logic. Exact one-terminal mock for both independent phases
PASS; each opened exactly two ports once, Triple0/F-011 confirmation, normal closures,
F-01 actual exit2 retained and re-invocation blocked before hardware. Evidence is
in simple_console_20261218/focused_tests.json and mock_02/. mock_01 is retained;
mock_02 also verifies final not-planned review classification and calibration guard.
No real serial/SWD/network/UDP/microphone/build/flash/reset/commit/push executed.

[Short operator runbook](M10_RF5_SIMPLE_VM_OFF_RUNBOOK.md). RF5, F-01 firmware source,
Voice indoor V3, prior deployed readbacks/archives/checkpoints and all previous
functional closeouts remain unchanged. Hardware results for this helper and the
remaining Triple/held/F-01 cases are still pending. Sensor acquisition and IWDG/
whole-system/ground verification gaps remain separate.
