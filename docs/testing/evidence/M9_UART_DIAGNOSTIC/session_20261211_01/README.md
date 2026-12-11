# M9 UART diagnostic — 11/12/2026

V5 unchanged. **Observed steady-state REPORT link works; boot/console-correlated
FE remains electrically unproven. No ACK/ARM/RUN or timing acceptance.**
[Full report](../../../M9_UART_LINK_DIAGNOSTIC.md).

- `preparation.json`, `configuration_sources*`, `stm32_*register*`,
  `powered_identity_registers*`, `powered_readback.bin`: expected source/configs,
  safe live BRR/clock/GPIO/control registers and exact accepted V5 identity.
- `serial/`: raw/text/metadata/UTC logs,115200 probe/controlled/powered captures;
  live MAC/digest prefixes, invalid POSE and corrected Neutral, RF/REPORT progress.
- `console_probe_attempt01/`: preserved first raw captures and host metadata
  serialization error. Host-only correction; no firmware edit.
- `operator_controlled_restart.json`: approved power-cycle group, completion,
  explicit correction that STM32 logic power was missing and subsequent power-up.
- `controlled_window_start*`, `controlled_swd_1000*`: failed reads before logic
  power; preserve as failed attempts, not a firmware/debug-auth finding.
- `initial_runtime*`, `powered_window*`, `steady_window*`, `pre_close_runtime*`,
  `final_after_close*`, `comparison.json`, `timeline.csv`: first/current cumulative
  counters separated from deltas, startup vs steady vs closing observations.
- `controlled_serial_analysis.json`, `precontrol_assessment.json`, `summary.json`:
  qualified findings/limitations;41/42 steady classifier records Neutral,1DWELL.
- `host_termios_decode.json`, `pyserial_*`: actual host8N1 settings and installed
  open implementation; no proof of DTR/RTS/HUPCL electrical reset mechanism.
- `preserve_*`, `preservation.json`, `git_status_*`: old archives/source/artifact
  integrity; no staged files. No firmware/source/config modification.
- `actual_commands.json`, `reproduction/`: exact host helpers. They access devices;
  **do not replay without separate hardware authorization**. No firmware builds/flashes.

All captures closed. Raw timestamps UTC10/12 23:xx correspond to11/12 morning
Asia/Bangkok. HAL time and host time are different clock domains. DWT conversions
use nominal16MHz. Sparse HOTPLUG reads are non-atomic, no halt/reset/write;
USART SR/DR avoided. Only this verifier is offline:

```sh
python3 docs/testing/evidence/M9_UART_DIAGNOSTIC/session_20261211_01/verify.py
```

Manifest seals all session files except itself; historical evidence unchanged.
