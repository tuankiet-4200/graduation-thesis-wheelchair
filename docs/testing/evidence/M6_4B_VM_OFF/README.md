# M6.4B original evidence archive

Reviewed 04/12/2026. [Acceptance report](../../M6_4B_DUAL_MOTOR_ENCODER_VM_OFF.md).
Classification: **M6.4B — CONDITIONAL HARDWARE PASS — VM-OFF Dual Motor Commands + Independent Simulated Quadrature Encoders.**

`archive.json` preserves every supplied original file: 26 directories (459 files)
plus one flash log = **460 files**: 218 logs, 182 RAM/capture binaries, 60 JSON
reports/ELF metadata. Text is UTF-8 with original control characters/newlines;
binary data is hexadecimal, not an ELF/build artifact. Each decoded entry is
byte-identical to its original, including ANSI escapes and carriage returns.
Original reports retain their `OBSERVATION ONLY` labels. No experimental data
was regenerated. All requested directories and flash log were available.

`manifest.json` records original absolute paths, byte lengths, per-file SHA256
and archive entry location, plus SHA256 of the complete archive:
`23be955f3480a54f07e1127f2161abe2cd22269b59e0db93df059f5b08032dcb`.
Paths/metadata provide provenance; checksums demonstrate retained-byte integrity,
not independent authentication of the experimental setup.

Run from repository root (offline only):

```sh
python3 docs/testing/evidence/M6_4B_VM_OFF/verify_archive.py
# Additionally compare all 460 original /tmp files while still available:
python3 docs/testing/evidence/M6_4B_VM_OFF/verify_archive.py --originals
```

Actual result: PASS, 460 originals; 148 successful RAM uploads, 68 RAM writes,
34 coherent frozen snapshots. The verifier checks all checksums and lengths,
152-byte ABI decoding versus JSON, successful CLI logs, requested capture ID and
separate even publish-sequence readback, ACK/direction mapping, independent net
count changes, session-local sample averages and final fields. It never invokes
CubeProgrammer or accesses hardware. No extracted executable or firmware stored.

Session groups:

| Archive runs (zero-based) | Scope |
|---|---|
| 0–1 | Initial boot/stationary, IDs1–2 |
| 2–5 | TIM3 B simulation, IDs1–4 |
| 6–24 | TIM2 A, held STOP, eight commands, post-command independent counts, final STOP; IDs1–22,25–30 |
| 25 | Failed connection incident, ELF metadata and one CLI log only |

The user confirms a power cycle between TIM3 and TIM2 sessions. Initial boot to
TIM3 continuity is not established; do not join those ID ranges. Within the last
session the user confirms no reset; IDs23/24 were not supplied. There is no claim
of a complete continuous trace or reconstructed captures for these IDs.

Incident log reports `Unable to get core ID` / `No STM32 target found` and probe
voltage **3.29V**, not zero. User reports forgetting STM32 power and restoring it
before successful testing. The failed attempt contains no RAM binary or valid
snapshot; that is an expected failed capture, not missing reconstructed evidence
or a demonstrated firmware failure. Its exact position among successful runs is
not established. The probe voltage alone does not establish the failure cause.

Flash log records verification and software reset of the VM-OFF ELF. ELF SHA256
comes from supplied identity, retained helper metadata and matching working ELF;
the flash log itself does not print the digest. Runtime HOTPLUG logs print a
connection reset-mode description; that text is not proof that each access reset
the MCU, nor proof of zero transient interruption.
