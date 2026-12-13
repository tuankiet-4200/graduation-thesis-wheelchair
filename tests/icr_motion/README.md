# B2 focused host verification

`make -C tests/icr_motion test platform sanitize platform_sanitize`

Pure supervisor tests use actual ICR/Motion/Odometry/PI/Monitor and fake output I/O.
Platform tests use the actual UART owner, B2 HAL glue, dual driver, encoder count,
normalization and speed estimator with fake HAL/registers, in both VM profiles.
No real device, powered feedback or physical safety acceptance is inferred.

Same-direction refresh keeps request/start/PI/monitor generation. Direction change
inhibits synchronously at decode, then follows existing stationary200ms/re-arm
contract. Existing max4s/90-degree pivot completion is terminal, not auto-renewed.
PI4/10, cap200permille, monitor440ms/no boost are preserved.

`python3 tests/icr_motion/test_hardware_tool.py` verifies decode/stop conditions
without executing subprocesses. `python3 tools/verify_b2.py --host` records focused
normal/sanitized regressions and builds only host executables. Old M7 profile-count
checkers remain historical; `tools/check_b2.py` compares every original configuration
to the B1 checkpoint while allowing precisely the2 new B2 profiles.

Target builds: `python3 tools/verify_b2.py --build vmoff` (or powered/communication).
Each invocation uses an isolated fresh CubeIDE workspace/artifact directory and
preserves failed attempts. No flash or device operations in these verification tools.
