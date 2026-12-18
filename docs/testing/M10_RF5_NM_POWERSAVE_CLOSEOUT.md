# RF5 C1 powersave representation mismatch — session05 and session06

17December2026 · **HOST-ONLY CORRECTION / OFFLINE VERIFIED / NO HARDWARE EXECUTION.**

## Confirmed failure

The actual saved session05 C1 script line36 is:

```bash
test "$M10_C1_ACTUAL" = 2
```

The previous assignment queried nmcli then took the first space-separated token.
`network/c1_console.log` records `Profile powersave: disable`; `c1_failure.json`
records stage profile_powersave, exit1, line36 at16:34:47.105151 UTC. The first
ABORT at16:34:47.105478, actor C1/network, is preserved. This is a **demonstrated
host representation defect**, not evidence of firmware or radio failure.

The installed `/usr/share/man/man5/nm-settings-nmcli.5.gz` and the
[NetworkManager reference](https://networkmanager.dev/docs/api/latest/settings-802-11-wireless.html)
both define disable as enum2, enable3, ignore1 and default0. Thus the actual
symbolic disabled value was incorrectly rejected. Earlier mocks returned only
`2 (disable)`, whose first token2 passed and hid this format coverage gap.

[Original review](evidence/M10_RF5/nm_powersave_20261217_06/actual_review.json),
[immutable session05 inventory](evidence/M10_RF5/nm_powersave_20261217_06/session05_inventory.json)
and [RX05 inventory](evidence/M10_RF5/nm_powersave_20261217_06/diagnostic05_inventory.json)
preserve all files, source/script preimages and raw ABORT.121 CLI receipts/40
snapshot-companion pairs match hashes and raw decoding, with no new START,
generation, STOP or communication/error counter delta. Actual VOICE ACK/calibrated
Neutral/B UI functioned. C1 stopped **before actual iw runtime validation and
before the connectivity UDP client**; neither check is retroactively passed.

## Session01 comparison

Its retained C1 used the same numeric comparison/first-token extraction, and its
ERR trap wrote the generic operator ABORT reason. Symbolic disable reproduces a
failure through that path. It is therefore a **possible shared cause**, but no
session01 profile value, C1 receipt or network output exists to establish it.
Explicit operator abort or another shell/postcondition error remain alternatives.
The original verdict and uncertainty are unchanged; do not relabel its cause as
proved or rewrite any historical outcome.

## Minimal fix, unchanged policy

The new pure `m10_rf5_nm_powersave.py` parser accepts known numeric, symbolic and
consistent annotated enum forms (`2`, `disable`, `2 (disable)`, `disable (2)`).
Unknown/reserved/multivalue or contradictory forms fail closed. Only parsed2 is
accepted; default/ignore/enable are rejected even if runtime might currently be off.

C1 logs the **full original nmcli scalar**, with no lossy cut; validates its
meaning; then executes the unchanged actual `iw … get power_save` check requiring
exact `Power save: off`. No profile or runtime setting is changed automatically,
and profile success cannot bypass runtime off or UDP STOP. First-cause receipts,
exit propagation, admission, interfaces, timeouts and all control guards remain.

`m10_rf5_operator.py`, console presentation/status and Voice V3 are unchanged.
No firmware, protocol, transport timing, model, VAD, motion or fault change/build.
The session assembler pins the new validation helper into session06.

## Focused regression evidence

[Five tests](evidence/M10_RF5/nm_powersave_20261217_06/parser_tests.json) PASS:
disabled formats; all four enum states; unknown/contradictory/multivalue rejection;
exact observed disable CLI regression; AST-extracted shell template comparison
showing admission and the entire runtime-off/UDP path unchanged.

[Three actual assembled mocks](evidence/M10_RF5/nm_powersave_20261217_06/mock_01/scope.json)
PASS with symbolic output: normal full P0/C0/B/A/C1/C2/A fault/C3/C4/C5, disabled
profile/runtime on rejected at actual_powersave, enable profile rejected at
profile_powersave. Negative paths create no UDP/PC marker; normal C1 raw log
contains `Profile powersave: disable`, semantic PASS, runtime off and UDP STOP PASS.
Raw expected Monitor exit2, one manual confirmation and planned A/B closure remain
checked. No unrelated suites or actual hardware were run.

## Operator continuation

Use only [fresh session06](M10_RF5_VM_OFF_RESUME_RUNBOOK.md). Reuse all7 actual
deployed identity files and prior diagnostic PASS as historical evidence. RX05's
existing180s freshness is already expired; one fresh30s RX-only window in RX06 is
required under the unchanged gate. Do not retimestamp/reopen consumed RX05, relax
the age limit or perform another investigation/build/readback. If RX06 fails stop.

Then P0 → C0 → B → A → C1 → C2 → A fault → C3 → C4 → C5. Exactly zero ordinary
STARTs and one manually confirmed logical Monitor/F-01 START; full Triple Click,
pending cancellation, held-deadman, restricted/valid K0, fresh ARM/STOP and settled
gates retained. Keep VM physically disconnected. No commit or push.
