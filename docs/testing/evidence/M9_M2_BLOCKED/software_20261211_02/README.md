# Final software evidence — M2 diagnostic D1

Diagnostic IMPLEMENTED / HOST TESTED / BUILT. No functional fix, no hardware access.
Root failure reason on MCU remains unknown. `analysis.json` separates hardware
facts from forced-host hypotheses. `verification.json` records actual commands,
exit codes, source/config hashes and final identities; all logs retained.
`phase_only_source.diff` compares current phase against archived ACK D1.
`documents/` holds final report/status snapshots; live project docs may evolve.

Integrity: `python3 -B verify.py` (offline, no build/device access).

Reproduce the focused HOST cases from archived source, without altering archive:

```sh
m2_repro=$(mktemp -d /tmp/m2-repro.XXXXXX)
cp -a source/. "$m2_repro/"
make -C "$m2_repro/tests/m2_blocked" DIAG=1 test sanitize
```

Run from this evidence directory, GCC with ASan/UBSan required. This executes
scheduled host events, not MCU timing. Baseline D1 source provenance and actual
run are in baseline_D1_reproduction.txt plus prior sealed ACK source archive.
Five cases include genuine deliberate faults; their PASS means expected fault
was detected, not hardware RX_BACKLOG fixed.

Full verifier source is archived under source/tools/verify_m9_m2_blocked.py.
It requires the repository, installed SDK, a NEW output path seeded with a copy
of baseline_preservation.json, and D1 build objects at the recorded build_work.
For long-term preservation, exact D1/final objects and extracted compared byte
sections are also archived in critical_objects/ and critical_sections/; no need
to retain /tmp for checking the recorded critical-body equality.

software_20261211_01 is a preliminary, never-flashed diagnostic build. It remains
preserved; use only software_m2_diag_d1_final firmware for any separately
approved future hardware task. Hardware inputs copied here are byte-for-byte
from sealed D1 evidence. No new hardware readings exist in this session.
