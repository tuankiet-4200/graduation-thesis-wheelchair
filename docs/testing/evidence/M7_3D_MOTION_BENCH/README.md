# M7.3D verification archive

CODE/HOST/BUILD VERIFIED only,08/12/2026. No hardware access. Raw host/build logs
retain failed/intermediate attempts; `test_results.json` selects final PASS targets.
`build_report.json` compares all19 old BINs and records final2 new symbols/resources.
`build_attempts.json` discloses non-blocking Eclipse scanner exceptions separately
from compiler/linker0/0. No historical tested ELF is replaced by rebuilt debug ELF.

`preservation.json` covers entry files, approved pre-D copies, empty unchanged index
and IDE identity. `artifact_manifest.json` covers173 working original artifacts;
`protected_artifacts.json` records72 protected pre-build byte copies (temporary
backup paths may later disappear;original working artifacts/historical evidence
remain authoritative). New fixture hex is fake-HAL data, not hardware evidence.

Old BC manifests/reports are immutable historical records. Authorized D changes to
status/design/eight isolation checkers/profile configuration do not retroactively
match BC's live-source manifest; original bytes are under approved_pre_D. All8
accepted MotionControl files, old C/H,19 profile blocks and historical evidence
remain unchanged. No broad ignore/whitespace exception is introduced.

Run `python3 docs/testing/evidence/M7_3D_MOTION_BENCH/verify.py` offline. It hashes
files, checks recorded results and configuration identities; it does not run builds,
regression executables, hardware helpers, flash or Git mutations. Reproduction
scripts document actual commands, temporary paths and their limited lifetime.
