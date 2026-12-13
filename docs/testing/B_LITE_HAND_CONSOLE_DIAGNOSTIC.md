# B-Lite Hand console — one bounded operator capture

**POSE blocker resolved offline:** the40-row capture has reference26.8/−136.6° but
current near-level+Z pose; derived relative roll~135° exceeds60°. Displayed0.0/0.0
is invalidation fallback. Follow the [one Hand recalibration procedure](B_LITE_HAND_POSE_RESOLUTION.md)
before any new capture; do not repeat unchanged Neutral or modify validation.
Firmware/manifest remain unchanged. The reader below verifies the new reference.

PREPARED/HOST-TESTED ONLY. No firmware/configuration/manifest changes, target build,
reset, flash or board access by Codex. VM physically disconnected. This captures
existing logs to distinguish input calibration/Neutral/button qualification; no
UART/ORE/bootstrap campaign or new measurement wiring.

## Identity, baud and non-reset limitation

Current comm_recovery manifest retains Hand770720bytes/SHA b04278a54e45….
Its exact SDK config has UART0/default console, **115200baud**, INFO logging,
8N1. The57600 baud in flash evidence was the ROM/esptool rate, not console rate.
The recorded host by-path port below was MAC-verified as **38:18:2b:2e:e9:d4**
in `flash_xd5hjzyn/hand_0.txt`. The helper verifies those saved hashes/configs;
it never runs read_mac, queries the ROM or opens other ports. OS port metadata at
capture is recorded; this is not a new live MAC authentication after USB swaps.

The reader opens a receive-only FD, makes no serial writes, sends **no DTR/RTS
write ioctl**, uses no break/reset command, disables flow control and HUPCL, and
does not restore HUPCL on close. It does not flush/drop input. Modem-state reads
before/after configuration are recorded if the driver supports them.

**A new USB-serial open/last-close cannot be guaranteed physically glitch-free by
software:** the Linux/USB driver may change lines independently. If absolutely
zero physical DTR/RTS edges is required, keep an already-open console and use its
existing logging facility; do not open a new one with this command. A boot banner
in this capture makes same-boot continuation unverified and stops the reader—no
automatic retry/reset. A buffered boot banner is treated conservatively too.
Do not kill/close/reopen a console holding the port; the helper stops on a detected
existing reader. These limits must not be reported as a proven reset-free waveform.

## Exact operator command

Keep glove still at calibrated Neutral, Dead-man/K0 released, VM OFF. No tilt/K0,
reset, USB power operation or other capture in parallel. Prepare the command, then:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B tools/capture_b_lite_hand.py \
  --port /dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0 \
  --seconds 20 --button-check \
  --session docs/testing/evidence/B_LITE/hardware/comm_recovery_retest
```

| Time from WAIT cue | Fixed action |
|---|---|
| 0–10s | WAIT: hold Neutral, Dead-man released; no K0 |
| 10s | Only on **PRESS DEAD-MAN NOW**, press/hold at Neutral; otherwise keep released |
| 11s | On **RELEASE DEAD-MAN NOW**, release; remain Neutral |
| Until DONE~20s | Remain Neutral/released; no further action |

Release after at most1s even if the release cue is delayed. A missed host cue window
skips the press; it never asks the operator to rush or repeat it.

The optional press is gated by at least two recent stable log samples over≥400ms:
cal1/need_neutral0/NEUTRAL/mapVERIFIED, diag_ok1/raw1/db1/q1/intent0/why5 and recent
main-owner diagnostic age. These are existing local diagnostics, not proof of STM32
motion authorization. The operator must keep Neutral throughout; no direction is
requested. Invalidity/pose loss during the press prompts immediate release.
No button cue when calibration/qualification is absent. No new attempt on failure.

Only cues/DONE are printed; no long console dump. Unique output:
`comm_recovery_retest/hand_console_<UTC>_<random>/`, containing `raw.bin`,
`received.jsonl` (host timestamps/byte chunks), `summary.json` (parsed fields/cues),
`identity.json` and SHA256 `manifest.json`. Failures preserve partial evidence.
No gestures/boot diagnostics means inconclusive; do not automatically retry or reset.

## Existing format and interpretation

Format from the current Hand IMU logger (values here are placeholders):

```text
CONTROL_INPUT pitch_rel=<deg> roll_rel=<deg> state=<label> reason=<label> cal=<0/1> need_neutral=<0/1> map=<...> ... btn[ok/raw/db/why/q/intent/age]=<ok>/<raw>/<db>/<why>/<q>/<intent>/<ms>
```

| Observed field | Meaning / distinction |
|---|---|
| cal0, CAL_TIMEOUT/CAL_REQUIRED or other calibration rejection | Calibration not usable; waiting longer is not an automatic retry. Do not reset/recalibrate during this capture |
| cal1, need_neutral1 or AMBIGUOUS/INVALID | Neutral/input validity prerequisite unmet; use reason and relative pitch/roll. Configured Neutral is±6° on both axes/dwell120ms |
| raw1 / raw0 | GPIO27 HIGH released / LOW pressed. Raw0 during instructed release needs correlation with actual action; it alone does not prove a wiring defect |
| db0/1/2 | MB_NEED_RELEASE / MB_RELEASED / MB_HELD. Stable HIGH normally qualifies after20ms; INVALID/context loss can reset debounce |
| q1, why5, intent0 | Hand has qualified released Neutral and awaits a fresh press |
| raw0→db2, why6, intent>0 at Neutral | Qualified press/intent observed; no directional command or START is requested |
| release→intent0, then raw1/db1/q1 | Intent revoked and release/Neutral qualification returned |
| ok0 or large age | Main-owner button diagnostic unavailable/stale; do not treat zero values as GPIO measurements |

Why enum:0WAIT_LINK,1FAULT,2INPUT_INVALID,3NEED_RELEASE,4NEED_NEUTRAL,
5WAIT_PRESS,6WAIT_DIRECTION,7ACTIVE,8RF_HOLD. Report these values only; no unrelated
RF investigation is authorized by this capture.

Wire bits are **not printed directly**. VALID1 requires ready/calibrated valid
gesture and acquisition age≤40ms; acquisition age is not the `btn age` field.
ENABLE2 requires active intent, connected context and a fresh valid sample at publish.
NOT_RELEASED4 is asserted if raw LOW **or** debounce state!=MB_RELEASED. The helper
derives that last expression only at diagnostic time and leaves VALID/ENABLE wire
values null; it does not invent packet flags. Log spacing500ms (state changes≥200ms)
cannot measure20ms debounce or certify exact wire timing. Returning raw+summary
resolves the next READY decision; capture completion is not B2/hardware acceptance.
