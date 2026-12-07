# M7.1A evidence inventory and offline audit

Reviewed07/12/2026. [Hardware checkpoint](../../M7_1A_ENCODER_CALIBRATION_BENCH.md).
**M7.1A — Conditional Hardware PASS** is the scoped review conclusion combining
retained records and supplied physical observations; it is not a verifier output.

## Original files

All36 explicitly requested paths are present:34 evidence directories and the two
successful flash logs. Discovery also found **two failed flash logs**, retained.
Total **862 originals** from34 directories +4 flash logs:416 logs (412 diagnostic
CLI +4 flash),318 RAM/capture binaries,94 JSON reports/metadata,34 transaction
latency JSONL files. Binary uploads overlap named snapshots: there are **60 frozen
snapshots**, not318 independent snapshots. No required evidence is missing.

`archive.json` embeds text as original UTF-8 including ANSI escapes/CR and RAM
data as hex. `manifest.json` records SHA256, original absolute path, byte length
and archive location for every file, plus archive SHA256:
`549d260edef102cf0eeda8a9fd12f2b8ee5f9ca93495bf3f7ac6487399c7e660`.
Full directory index: `archive.json` → `runs[*].source_directory`; each original
file is located by `manifest.json` → `original_files[*].archive_location`.
Original observation-only labels and stationary flags remain unchanged. No raw
evidence, failed run, angle trace or experiment has been reconstructed. Checksums
establish byte integrity, not independent authentication of physical setup.

| Indexed group | Available records |
|---|---|
| VM-OFF |7 directories, IDs1–11/seq2–22, no count change;1000ms expiry and active STOP520ms of3000ms |
| Powered |27 directories, IDs1–49/seq2–98; boot, short pulses, A active STOP,8 angle/count trials, final STOP |
| Successful flash |vmoff JKRBQI, powered G0EIWT: expected profile filename, download verification and software reset |
| Failed flash |vmoff x0Uce5, powered Bb6RXU: `failed to erase memory`, retained diagnostic failures, not flash PASS |

The two profile sessions are evaluated separately. IDs cover their retained
capture sequences; these are discrete observations, not continuous pin/waveform
traces or proof of zero interruption during HOTPLUG. No incomplete helper folder
was found among the discovered evidence directories. The temporary motor A
nonrotation observation has no uniquely identified raw failed-run capture; it
remains an unresolved supplied observation, not a fabricated raw record.

## Curated observations versus original device records

`observations.json` is **curated metadata**, not an original measurement file.
It records the supplied approximate visual angles,1035°→990° correction,
excluded/discrepant trials, nominal1400 parameters and mounted-wheel sign mapping.
The request attachment path/hash identifies its source. Angles and physical
rotation/STOP/chassis sides cannot be independently verified from RAM snapshots.
No instrumented angle reference or video/angle trace is part of these directories.

`verification.json` contains this checkpoint's actual26-suite normal/sanitized
result lines/check sums, failed sandbox invocations followed by successful
unchanged retries,15-profile clean build hashes/sizes and correct-baseline image
comparisons. Manifest separately hashes both curated files. Test/build temporary
logs are referenced by path/hash, not mislabeled hardware evidence or ELF artifacts.

## Offline verification

```sh
python3 docs/testing/evidence/M7_1A_CALIBRATION/verify_archive.py
# Additionally require every original source file still available:
python3 docs/testing/evidence/M7_1A_CALIBRATION/verify_archive.py --originals
```

Actual result: **862 original files /60 coherent snapshots /258 uploads /154 RAM
writes verified**; correct tested ELF/profile/ABI, full208-byte JSON/binary match,
requested capture IDs/even sequence readbacks, command sequence/ACK/parameter
binding, active versus disabled compares, run timestamps/termination, final stable
counts and eight CPR arithmetic calculations agree. Host CLI elapsed31.80–68.40ms
per process is not a STOP processing-latency measurement. Run totals520/478ms are
not STOP response times either. Verifier never imports transport or contacts STM32.

Historical single-count differences are preserved: A short pulse after_submit88,
designated final capture87, next before88. They are separate samples, not a single
unchanging endpoint; cause is not established. B after_submit110→final121 shows
counts changed after logical expiry, supporting use of stationary end captures
instead of treating after_submit as completed calibration. No cause/timing beyond
the available records is inferred.
