# HAND final deployment preparation

Preparation only; no physical USB/serial/SWD/flash/reset/movement. Existing app
artifacts and firmware commits unchanged. `verification.json` records exact helper,
manifest, devices/UID provenance and final10mock methods PASS. Wrong STM offset
formatting was caught offline (first mock run), corrected in host wrapper only.
Subsequent fresh mock namespaces preserve prior failed/passed test receipts.

Helper reuses m10_rf5_deploy Hardware USB/ROM38400/write_flash/CubeProgrammer and
m10_rf5_fresh_identity supported read_flash; same proven recovery CFG10s tool
transfer timeout/retry1, no control deadline change. Only application regions are
written; no whole erase/boot/NVS writes. Scalar MCU UID additionally matched to
retained verified cli_00 receipt before STM programming; no new HW identification
was performed for this preparation. STM full image length39316 and canonical
0x08000000 preserved. Fresh session marker +first abnormality halts remaining
boards and disables automatic retry/rollback. Explicit rollback can select only
the affected board. All mock session pins/results label mock_only; CLI cannot
reuse fake readbacks to authorize real RX/SWD access.

Optional listen is a plain bounded HandRX recorder (same console opener), not an
acceptance campaign. It sends no application UART bytes and does not open Bridge.
It preserves partial/nontext startup and actual intentional Ctrl+C exit130; no
source or firmware guard is weakened. Optional idle uses the existing frozen RAM
snapshot layout/version/profile2, only snapshot-request RAM write, no ARM/START/K0/
reset/fullreadback. Checks actual output flags/PWM/PI, encoder stationary200ms and
zeroSTART; RFmarker alone is not a physical stationary proof. Operator physical
VM-OFF/standing-wheels checks remain required. No auto gesture/test advancement.

Command and numbered operator procedure are in M10_HAND_FINAL_HW_RUNBOOK_VI.md.
Wait for separate deployment approval; no hardware session directory was created.
No push/firmware build, and no claim of hardware functionality from mocks.
