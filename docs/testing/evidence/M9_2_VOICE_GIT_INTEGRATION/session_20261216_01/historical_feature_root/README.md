**16December Voice PC offline functionality validated with real microphone.**
PC runtime/11 exact phrases/five intents frozen at local demo-voice-pc-offline-v1.
[Closure, exact dependency identities and safe restoration](docs/testing/VOICE_PC_OFFLINE_CHECKPOINT.md).
Latest exit2 is operator Ctrl+C, not spontaneous worker failure; prior7m36 run
exit0 included one idle ASR timeout recovery. No physical motor or bounded
acoustic STOP acceptance. Next separate VM-OFF integration uses current RF4.
Earlier microphone-pending/deadline/fallback notes below retain historical scope.

**14/12/2026 — persistent interactive microphone software validated, hardware microphone check pending.**

Run the actual installed app from this repository, not /tmp. Audio capture and
whisper inference run separately from the single UDPv2 heartbeat owner; movement
still requires a fresh `/confirm ID` and actual STM32 ACCEPTED. Spoken Stop and
keyboard `/stop` have priority. `/pause` sends STOP before changing to HAND;
`/resume` permits new speech after VOICE mode ACK, without replay or automatic START.
Bridge UDPv2 and its timestamp/clock/source-age contract are unchanged. New final
STM32 candidate retains Voice4s and permits HAND30s per authorized intent only.
The source cap is not extended by KEEP or same-intent direction changes.

Persistent offline dependencies: whisper.cpp v1.8.2 CPU Release at
`/home/kietnt/Projects/voice-whisper-deps/whisper.cpp`; tiny.en checksum
`921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f`.
Load paths with `source tools/voice/demo.env`. Main repository owns the complete
Terminal A/B/C deployment/demo/fallback instructions:
[B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md](../graduation-thesis-wheelchair/docs/testing/B_LITE_FINAL_INTERACTIVE_DEMO_RUNBOOK.md).
No downloads needed on wheelchair-b-lite. Real microphone recognition must be
checked with VM physically disconnected before confirming any motion. A synthetic
Forward fixture was misrecognized/rejected; synthetic Stop was recognized. This is
not human microphone acceptance. `--keyboard-stop-only` keeps real speech while
idle and uses keyboard STOP during motion; HAND remains the primary fallback.

# Graduation Thesis — STM32F407 Wheelchair Model

## Project

Thiết kế mô hình xe lăn điều khiển bằng cử chỉ tay và
giọng nói trên STM32F407, tích hợp giám sát và xử lý lỗi.

## Hardware

- STM32F407: Central controller
- ESP32 #1: Hand gesture transmitter
- ESP32 #2: ESP-NOW receiver / UART bridge
- GA12-N20 encoder motors: Planned, not yet integrated

## Firmware

- firmware/stm32_controller
- firmware/esp32_hand
- firmware/esp32_bridge

## Current Status

See PROJECT_STATUS.md.

## Development Tools

- Ubuntu Linux
- STM32CubeIDE
- ESP-IDF
- VS Code + Codex
- Git
