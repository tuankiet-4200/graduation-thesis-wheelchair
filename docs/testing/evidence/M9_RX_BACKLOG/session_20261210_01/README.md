# M9 RX investigation — evidence collected before software-only boundary

10/12/2026. This session contains the already-authorized baseline reads, two
STM32 builds/flashes and ESP32 resets/captures from the interrupted mixed
hardware/software phase. It is **not** a successful hardware closeout.
The final software-only candidate is in the separate `software_20261210_02/`.
No hardware operation is authorized by this archive or its helper scripts.

- `baseline_live/cut.txt`: old M9, before any code correction; first backlog
  episode10ms and cursor delta60 from the recorded clean cut.
- `diag01_build.*`: V2 diagnostic, slice8, no behavior correction. Flashed and
  verified before the software-only boundary (`diag01_flash.*`).
- `diag01_report.json/txt`: first physical backlog at tick238979, since238969;
  head68071/tail68064/parser23, ready/no active stream fault. At snapshot:
  HAL0,overflow0,backlog45,recoveries45,cancel cause45, no BUSY proof.
  Max entry gap49852 cycles at16MHz≈3.116ms (HAL quantized max4ms).
- `diag01_first.json` contains an early runtime-offset decode error. Its runtime
  fields alone are superseded by `diag01_first_runtime_corrected.json`, derived
  offline from the unchanged raw and ELF layout: timefault0/missed0/maxSafety5.
  Its UART/Grant/diagnostic sections are unaffected.
- `fix01_build.*`: V3 slice32 experiment. **It was flashed before the user
  switched to software-only**, see `fix01_flash.*`. At tick15986, no REPORT yet;
  TIMEBASE16+GUARD32, epoch0, output inhibited, no backlog/recovery. Existing raw
  `fix01_neutral_start.txt` records first Safety miss: tick9207 vs last9201,
 6ms, poll gap3ms/34015 cycles, debug_attached0. See
  `fix01_first_deadline_derived.json`. This remains an open timing limitation,
  not a clean neutral/RUN result or proof that32 alone caused the deadline miss.
- `old8_burst_repro.*`: expected host failure, high-water44/backlog1/recovery1.
  `fix32_host*` includes two corrected test assumptions (slice-specific closure
  setup and valid STOP/active-Grant cancellation), followed by normal/sanitizer
  PASS. `software_matrix01.*` is an early offline comparison, not new hardware.
- `serial/`: raw console bytes, per-line timestamps and metadata, including
  undecodable pre-reset streams. Do not reinterpret UART0 console corruption as
  a confirmed control-UART electrical defect. Hand reset reaches cal1/NEUTRAL.
  Hand capture ends with a recorded serial disconnect exception; Bridge closes
  through its stop marker at the software-only boundary. Captures are closed.
- `reproduction/`: exact operational helpers retained for provenance. They
  contain hardware actions and **must not be run in the software-only task**.
  The standalone probe is exploratory; final supported tests are in
  `tests/demo_runtime`, with results in the software-only evidence directory.

Live SWD snapshots are not atomic, on-wire packet traces or independent WCET
measurements. Earlier original M9 evidence remains separately sealed with2210
files. Preserve all these raw logs and both V2/V3 artifacts; final V4 has a
distinct identity and is not flashed in the software-only phase.
