# M10.3 focused host verification

No hardware, microphone, UDP, ST-Link, reset, firmware build or deployment.
`run_regressions.py --out <fresh-path>` copies host tests to a temporary workspace,
links read-only source inputs and compiles/runs **new native executables** there.
It never reuses historical cached executables or overwrites old campaign evidence.
The earlier local development build outputs are disposable host products, not
firmware deployment artifacts. Use a fresh receipt path, never an old session.

- Acquisition: executable fake I2C/register model drives the actual scheduled
  driver through address assignment, SPAD map, calibration and result path.
  Tests independent model/revision/ID/acquisition clocks, zero/no-range/invalid,
  NACK, absent front/rear/both, missing completion, init/range deadlines, ordinary
  recovery, bounded work, clock wrap/reversal and explicit off-state reinit.
  The model does not validate undocumented registers or actual laser performance.
- Owner: actual HAND V2/VOICE/ICR/B2/Motion/Monitor/PI sources with fake encoder/IO;
  both policies × both sources × four commands × seven obstacle/failure states,
  active restricted STOP, active degraded failure and fresh blocked recovery,
  pivots during near reports, freshness/global incidents and no automatic restart.
- Platform: actual UART owner, hardware adapter, scheduled driver and final PWM
  guard. HAL/I2C/register/encoder inputs are modeled; VM=0 andVM=1 are compile-time
  **host profiles only**. Forward/backward rejection/allowed escape, active obstacle
  revoke, output/PI off, unavailable warnings, recovery and guarded re-enumeration.
  Tests final RXNE deferral so a pending STOP cannot enter HAL's wait branch.
- SDK/preparation: four Python tests, fresh isolated .cproject/source copy and
  required explicit policy/threshold configuration, plus official-header host
  `gcc -fsyntax-only`. No target object/ELF is generated. Full target linking,
  interrupt behavior and physical timing remain unverified.

Normal and ASan/UBSan runs are distinct. Thresholds100/150mm, stale500ms and IO
mode in tests are **synthetic fixtures**, not accepted hardware parameters.
Existing SensorMeasurement, revised monitor, HAND V2/B2 and parser/CRC/safety
regressions are included. Historical M8 Rev2.2 test counts/results remain retained;
revised directional expectations intentionally have a different check count.
