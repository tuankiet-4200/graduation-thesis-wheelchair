# Hand-only recovery preparation — OFFLINE PASS, not hardware PASS

Original ABORT inventory covers all12files; source adapter before changes retained.
No historical file was changed. Actual original Hand ROM/stub/write used38400;
readback was not reached. Exact completed byte prefix/physical cause is unknown.

One new Hand19200 ROM/stub/appwrite/fullread operation, then independent Bridge38400
and STM32 deployment using retained Hand full identity. SDK supported write_flash
and read_flash, no custom chunks, whole erase, firmware rebuild or automatic retry.
25s/1200s are bootloader transfer limits only. Seven mock methods PASS;
`mock_tests_01.log`6methods and `mock_tests_02.log`7methods are retained.
Generated mock payloads retained locally/ignored narrowly, real evidence not ignored.

Current operator commands/approval boundary: ../../../M10_HAND_FINAL_RECOVERY_VI.md
See verification.json for exact file hashes and failed attempt scope.
Old deploy_once.sh checksum is intentionally frozen to original source and must not
be reused for recovery. New helper/source adapter pinned in verification.json.
