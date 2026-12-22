# Hand ROM/uncompressed recovery — offline preparation only

Both failed attempts (22files) remain byte-identical with original ABORT/exit/markers.
No hardware IO/build/firmware change. Seven focused tests pass using the installed
SDK write_flash/read_flash over fakeROM, including real block retry loop check.
Initial mock failure in mock_tests_01 was a missing fake SDK method, not a device
failure. Later test revisions/logs retained; final receipt uses mock_tests_04.log.
Generated fake payloads are retained locally/ignored narrowly, actual sessions not.

Read ../../../M10_HAND_FINAL_ROM_RECOVERY_VI.md for the one operator-only command.
Do not run old19200compressed recovery or Bridge/STM continuation. Hardware recovery
still requires separate operator approval. Do not equate this preparation with
write/identity/functional hardware PASS.
