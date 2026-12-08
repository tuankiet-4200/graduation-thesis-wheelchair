# M7.2D — Final Validation and Staged Checkpoint Review

08/12/2026 · **M7.2 — Conditional Hardware PASS (Closed-Loop PI Speed Control,
Single and Dual Motor,Unloaded Bench)**. M7.2 validation complete within this scope.
**Checkpoint pending commit**,stop at staged review. No startup reliability,loaded
tracking,ground-motion safety or production integration acceptance is implied.
M7.2C-C CLOSED with known intermittent startup limitation;gen9 is not resolved.

Branch `feature/demo-runtime`,starting/final HEAD
`a0a2ea8d4508c6de590d3f281aea9c7720b64a6f`. Entry:13 tracked modifications,
1815 visible untracked paths,index empty,2495 proposed include paths,668 ignored
original RAM BINs. A/B/C-A/C-B/C-C accepted changes remain uncommitted.

[Verification summary](evidence/M7_2D_FINAL_VALIDATION/verification.json) ·
[Reproduction/verifier](evidence/M7_2D_FINAL_VALIDATION/README.md) ·
[Build report](evidence/M7_2D_FINAL_VALIDATION/build_report.json) ·
[Host results](evidence/M7_2D_FINAL_VALIDATION/host_results.json) ·
[Evidence integrity](evidence/M7_2D_FINAL_VALIDATION/evidence_integrity.json) ·
[Current Git hygiene](M7_2_GIT_HYGIENE_AUDIT.md).

## Accepted configuration and unchanged scope

Kp4/Ki10 independently for RIGHT/LEFT,target magnitude30RPM,cap200permille,
configured PWM20kHz,max CCR160,encoder10ms,estimator window100ms,PI20ms,
runtime maximum gap50ms(core validation max100ms). RIGHT/A normalization and
electrical boundary sign−1;LEFT/B+1. Nominal1400CPR/43mm retained,not a new precision
calibration. No PI/gain/cap/GPIO/timer/production-runtime/communication/Grant-Epoch/
Command Manager/Safety FSM change. No M7.3/M7.4 implementation.

Six historical M7.2 implementation/hardware/runbook reports were reviewed and
recorded by SHA. Their phase-specific permissions/results are preserved as historical
statements;this final report consolidates later accepted evidence without rewriting
earlier measurements. New artifacts below are validation records,not hardware acquisition.

## Protected artifacts before any build

Before compiling,72 existing ELF/BIN files(62,747,952bytes) were copied byte-for-byte
to a protected baseline under the local validation directory. This is a superset
of available tested artifacts,not a claim that all72 were hardware-tested.
Working and protected copies are independently SHA-verified before/after builds.
[Manifest](evidence/M7_2D_FINAL_VALIDATION/protected_artifact_manifest.json) records
source/protected paths,bytes,SHA. No working hardware-tested executable overwritten.

| Exact required M7.2 artifact | SHA-256 |
|---|---|
|Powered ELF |`12a1b882f21ec2ad1dcd97ece66fda44ebeadce9382770685685bc2d8c9a6638` |
|Powered BIN |`708045088042119b048e63d4d9a8e565cbc18a883c4ef2d27b2aba44d954834e` |
|Logic ELF |`aedaa60a477ad53b802436915426f31a9916559357a0bb858b3e852e10383df9` |
|Logic BIN |`a47cfe75d0abce5f3741b9b2002606d94779f45757fbd68f4f9e39cb581e2503` |

Four recorded M6 tested ELF identities(M6.3A/M6.3C/M6.4B/M6.4C),four recorded M7.1
tested ELFs and M7.1 powered BIN all match available protected originals. Prior
manifests/reports remain unchanged.173 existing ELF/BIN/MAP/LIST files and3174
entry files outside five current status/Git documents are unchanged. IDE metadata
remains its original13935bytes,unstaged/unreverted.

## Complete host regression

Discovered30 suites via `tests/*/Makefile`. Actual commands force recompilation
without deleting directories:`make -B -C tests/<suite> test` then `sanitize`.
Exact commands,exit codes,compile/runtime sanitizer options,results and source logs
are retained. All30 normal and30 sanitizer targets exit0.

| Suite | Normal /sanitizer exit | Printed checks normal /san | Python cases normal /san |
|---|---|---|---|
|ap_coexist |0 /0 |2,468 /2,468 |0 /0 |
|bridge |0 /0 |69,255 /69,255 |0 /0 |
|bridge_isolation |0 /0 |841,480 /841,480 |0 /0 |
|calibration_bench |0 /0 |7,378 /7,378 |18 /0 |
|control |0 /0 |22,132 /22,132 |0 /0 |
|demo_runtime |0 /0 |141,687 /141,687 |0 /0 |
|dual_motor_encoder |0 /0 |6,106 /6,106 |10 /0 |
|encoder_count |0 /0 |60,559 /60,559 |0 /0 |
|encoder_speed |0 /0 |24,540 /24,540 |8 /0 |
|espnow |0 /0 |2,210 /2,210 |0 /0 |
|gesture |0 /0 |6,155 /6,155 |0 /0 |
|grant_link |0 /0 |129,883 /129,883 |0 /0 |
|hand |0 /0 |1,878 /1,878 |0 /0 |
|m6_motor |0 /0 |805 /805 |0 /0 |
|motor_encoder |0 /0 |1,635 /1,635 |18 /0 |
|mpu6050 |0 /0 |197,210 /197,210 |0 /0 |
|observation_rf |0 /0 |254 /254 |0 /0 |
|pi_bench |0 /0 |38,930 /38,930 |16 /0 |
|pi_speed |0 /0 |1,956,944 /1,956,944 |0 /0 |
|powered_speed |0 /0 |5,198 /5,198 |15 /0 |
|prefault |0 /0 |99 /245 |0 /0 |
|protocol |0 /0 |1,745,709 /1,745,709 |0 /0 |
|runtime |0 /0 |52,513 /52,513 |0 /0 |
|rx_commit |0 /0 |9,746 /9,746 |0 /0 |
|rx_trace |0 /0 |5,169 /5,169 |1 /1 |
|slicing |0 /0 |3,372 /3,372 |0 /0 |
|stm32_app |0 /0 |150,304 /150,304 |0 /0 |
|uart_profile |0 /0 |48 /48 |0 /0 |
|usart2 |0 /0 |56,080 /56,080 |0 /0 |
|voice_udp |0 /0 |6,753 /6,753 |11 /0 |


Explicitly printed check totals: **5,546,500 normal /5,546,646 sanitizer**,sum
11,093,146 execution-reported checks. These are not unique source assertions or
coverage percentage. Python pipelines report97 normal cases and one sanitizer-
target Python case;Python assertions/interpreter are not claimed ASan-instrumented.
Harness scenario/case descriptions remain in exact logs where no uniform total exists.

Accepted PI:20 cases/1,956,944checks per target,100000 deterministic stress steps.
PI runtime VM0:21611/fakeVM1:17319checks per normal/sanitized target;16 offline
helper/decoder tests normal target. All30 sanitizer compile logs contain ASan+
UBSan;PI core/bench additionally float-cast-overflow. Existing per-suite leak options
were retained,not weakened;bench leak detection remains its accepted configuration.

Three initial environment failures retained:AP sanitizer LSan/ptrace restriction,
Voice UDP localhost permission(normal),Voice sanitizer LSan/ptrace restriction.
Same `make -B` targets passed outside sandbox with unchanged assertions/sanitizers.
No accepted source or tests were altered to obtain PASS. Initial and retry logs
have separate manifest entries.

## All19 STM32 builds and loadable comparison

Isolated source/workspace/output copy preserves working artifacts and IDE settings.
Actual toolchain:STM32CubeIDE2.2.0,GNU ARM14.3.1,STM32F4 HAL1.8.5. The recorded
headless command imports the isolated project and selects all19 `-cleanBuild`
profiles. Batch exit0;each actual build section reports0errors/0warnings.

| Profile | text /data /GNU bss bytes | Errors /warnings | Loadable baseline | PI isolation |
|---|---|---|---|---|
|Debug |67480 / 1048 / 10376 |0 /0 |MATCH |No PI bench/core symbols |
|Release |35516 / 16 / 10232 |0 /0 |MATCH |No PI bench/core symbols |
|Profile_O0 |67480 / 1048 / 10376 |0 /0 |MATCH |No PI bench/core symbols |
|Profile_Os |35516 / 16 / 10232 |0 /0 |MATCH |No PI bench/core symbols |
|Demo_Comm |29708 / 16 / 9368 |0 /0 |MATCH |No PI bench/core symbols |
|Profile_Os_Trace_ON |41316 / 1048 / 14912 |0 /0 |MATCH |No PI bench/core symbols |
|Profile_Os_Trace_OFF |38388 / 1048 / 10376 |0 /0 |MATCH |No PI bench/core symbols |
|M6_Motor_Bench |6032 / 12 / 1708 |0 /0 |MATCH |No PI bench/core symbols |
|M6_Encoder_Bench |6720 / 12 / 1928 |0 /0 |MATCH |No PI bench/core symbols |
|M6_Motor_Encoder_Bench |7492 / 12 / 2048 |0 /0 |MATCH |No PI bench/core symbols |
|M6_Motor_Encoder_Powered_Bench |7492 / 12 / 2048 |0 /0 |MATCH |No PI bench/core symbols |
|M6_Dual_Motor_Encoder_Bench |8340 / 12 / 2336 |0 /0 |MATCH |No PI bench/core symbols |
|M6_Dual_Motor_Encoder_Powered_Bench |8340 / 12 / 2336 |0 /0 |MATCH |No PI bench/core symbols |
|M7_Encoder_Calibration_Bench |8908 / 12 / 2520 |0 /0 |MATCH |No PI bench/core symbols |
|M7_Encoder_Calibration_Powered_Bench |8904 / 12 / 2520 |0 /0 |MATCH |No PI bench/core symbols |
|M7_Encoder_Speed_Observation_Bench |9848 / 12 / 6856 |0 /0 |MATCH |No PI bench/core symbols |
|M7_Dual_Wheel_Speed_Powered_Bench |12072 / 12 / 41312 |0 /0 |MATCH |No PI bench/core symbols |
|M72_PI_Logic_Bench |13848 / 12 / 48896 |0 /0 |MATCH |Isolated PI bench |
|M72_PI_Powered_Bench |14080 / 12 / 48896 |0 /0 |MATCH |Isolated PI bench |


All17 pre-existing BIN images exactly match accepted M7.2A/B clean baselines.
Both rebuilt M7.2 BINs exactly match **hardware-tested** loadable hashes. No
production/old profile contains `pi_speed_*`,`pi_bench_*`,`pi_driver_*` or `g_m72_*`
symbols;both new profiles contain only their intended bench linkage. Original17
configuration/source isolation checks PASS,production images unchanged.

Rebuilt ELF bytes differ from exact working tested ELFs because debug/source/
workspace identity varies. They are not relabeled hardware-tested or copied over
working originals. Loadable image byte equality is separately established. Source,
flags and accepted configuration remain unchanged. New bench text13848/14080,
data12,GNU bss48896 includes heap/stack reserve;this is not measured peak stack/WCET.

Non-blocking tooling observation:while finishing,the copied workspace background
language-settings scanner logged `Unhandled option` exceptions. The launcher
ultimately exited0 and all compiler/build sections remained0/0. Exact workspace
log retained;original `language.settings.xml` was not fixed/modified. This is not
reported as a firmware compiler error or hidden behind a changed configuration.

## Evidence archive integrity

Established verifiers rerun offline with actual source copies where available;
no archived command executed,no `--write-report` used on historical records.

| Archive | Supported verification result |
|---|---|
|M7.1 final |1474 originals,85snapshots,12 accepted trials;archive+available original comparison PASS |
|M7.1A |862 embedded originals,60snapshots,258uploads/154writes,2success/2failed flash logs;archive/SHA/arithmetic PASS |
|M7.1C-A stationary |9originals,two coherent frames PASS |
|M7.2A |Core hashes/isolation/current20-case regression PASS;58 historical target log hashes matched55 exact source logs |
|M7.2B |Accepted bench/core source hashes,65 saved logs,profile isolation/helper regression PASS |
|M7.2C-A |7 unique traces,522records,470 PI updates;originals/binary-JSON/publication/artifact PASS |
|M7.2C-B |7 unique traces,1054records,865 PI updates;partial100ms trial retained,all originals/metrics PASS |
|M7.2C-C |8 unique traces,754records,1052 PI updates(1037accepted/15blocked);gen9 FAIL andgen12 discrepancy retained |

M7.2 hardware-stage totals:22 unique trials/2330records/2387active-wheel PI updates,
121 coherent frozen frames. Carryover and duplicate trace acquisitions are not
counted as new trials. All2361 C-A/B/C originals(including two auxiliary analysis
scripts) match preserved bytes/source manifests;auxiliaries remain provenance,
not replacements for independent verification.

Historical limitation:**all862 M7.1A /tmp duplicate source files are unavailable**.
The attempted optional `--originals` comparison failed on the first missing path;
no originals were fabricated/restored. Supported archive-only verifier passes all
862 embedded payloads/hash/manifests/arithmetic. This is not archive byte loss by
M7.2D and not a claimed direct-source PASS. Exact failure/output/missing-path list
is retained. Other listed current source comparisons PASS.

A historical final/retry log may not share the initial candidate filename. Exact
hash search recovered reviewed PI/AP/Voice retry outputs outside the old workdir;
all58 A target references now match55 copied logs with source provenance. No
historical verification JSON hash was silently rewritten.

Gen9 remains startup FAIL with faults0,not successful stall detection. Gen11/12
retry success does not establish a root cause or reliability resolution. Gen12
B672 at4078564 trace tail versusB670 at4165110 capture remains an unexplained−2
count change across86,546ms unrecorded gap. Both originals remain unchanged.

## Final limitations and ground-motion gate

Retain all these limitations with the conditional milestone classification:

1. Intermittent A startup failure,unequal startup timing and no proven root cause.
2. Limited unloaded duty headroom near cap;Kp4/Ki10 are not globally optimized.
3. No independently measured actual RPM,mechanical stop time or precise STOP latency.
4. No verified dynamic current,fast supply transient/thermal/BMS/protection margins.
5. No loaded/ground validation or demonstrated straight-line trajectory accuracy.
6. PI bench is not integrated into production motion control.
7. No bounded startup/no-motion detection implemented for gen9;faults0 is a coverage gap.
8. No hardware-independent emergency-stop validation beyond existing physical motor
   power cut;SWD/host STOP is not such a validation.
9. Gen12 late−2 Bcounts unresolved;live status/noncontinuous observations retain
   snapshot/timing limits. Configured PWM is not measured waveform verification.

Before powered ground motion:adequately mitigate startup failure,provide bounded
no-motion/persistent-mismatch detection,global shutdown if one commanded wheel
fails,explicit recovery/rearm and further source/load assessment. These remain
pending future work,not new M7.3/M7.4 features implemented here. Supplier-advertised
battery protections are not a discharge-current/path adequacy claim;retain M6.3C
deviation/source gate. No hardware or motor operation authorized by this report.

## Reproducible ignore policy and controlled checkpoint

M7.2D explicitly authorizes a narrow policy:two new archive-local `.gitignore`
files contain **668 exact anchored manifest paths**,338C-B+330C-C. No wildcard/global
BIN unignore,no force-add needed. `git check-ignore --no-index` proves none of668
remain ignored;four negative controls(generic firmware ELF/BIN,test fixture BIN,
unrelated archive BIN) remain ignored. Existing global/STM32/C-A ignore files
unchanged;old proposal files preserved as historical records.

Final [include list](evidence/M7_2D_FINAL_VALIDATION/checkpoint_include_paths.txt)
and [exclusions](evidence/M7_2D_FINAL_VALIDATION/checkpoint_exclude_paths.txt) refresh
the 2495 approved C-C paths for legitimate D report/log/policy additions. Accepted
A/B source/test/configuration changes are included; D adds no firmware changes.
IDE, general builds, caches, temporary acquisitions and unrelated paths are excluded.
Only explicit NUL-safe allowlisted paths are staged after validation;no `git add .`
or`git add -A`. Original exact ELF/BINs remain protected outside source staging.

Initial cached whitespace check exited 2: 1434 blank-at-eol/EOF warnings in 1083
immutable, SHA-manifested evidence files; none in source/tests/authored docs.
Original bytes must be preserved. `docs/testing/evidence/.gitattributes` therefore
sets only `whitespace=-blank-at-eol,-blank-at-eof` for those exact 1083 paths plus the byte-exact diagnostic output (1084 total);
other whitespace checks and all non-evidence paths retain their normal policy.
No wildcard, global Git setting or EOL conversion change. Original hashes,
initial diagnostics and exact policy are preserved in
[whitespace_policy.json](evidence/M7_2D_FINAL_VALIDATION/whitespace_policy.json).
Both mandatory cached/working checks then PASS with this scoped policy. This is
an evidence-format exception, not evidence trimming or a firmware/test change.

[Staged review](evidence/M7_2D_FINAL_VALIDATION/staged_review.json) records actual
count,blob bytes,evidence size impact and allowlist equality. Independent index
blob/worktree comparison,cached/working whitespace checks and cached status/stat/
name-status review are required before stopping. `.settings/language.settings.xml`
remains excluded,unchanged and unstaged. Excluded files are not deleted.

Documentation target check: all new D links exist. Five unresolved relative links
in the historical Task01 section of SYSTEM_ARCHITECTURE already exist at HEAD
(REVIEW_CHANGELOG, PROTOCOL_DESIGN and INTEGRATION_TEST_PLAN). They are recorded
as pre-existing documentation debt and left unchanged; no D verification link is
missing. This does not change archive/build/regression acceptance.

No commit/push. Proposed message only:

```text
M7.2 closed-loop PI speed control conditional hardware pass
```

No hardware interaction,new flash,motor command,gain/cap modification,production
runtime change or historical evidence loss. Stop at staged-checkpoint review;
do not begin M7.3.
