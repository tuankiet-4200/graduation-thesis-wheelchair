# Hand eligibility diagnostic — checkpoint/build/preparation closeout

18December2026. **BUILT / NOT DEPLOYED / HARDWARE PENDING.**
Approved diagnostic-only local checkpoint:5b6f6d88536625b90e866f728d4ce334c7960685.
One Hand target configure/build in fresh `M10_TRIPLE_CLICK/hand_diag_build_20261218_01`;
no Bridge/STM32 build or actual serial/SWD/network/microphone access by Codex.

The checkpoint selectively contains only Hand app diagnostics, associated tests,
review and concise evidence. Existing unrelated dirty docs/host preparation remain
local.89-file reviewed source/test/evidence archive was read/restore verified;
originals, all historical ABORTs and accepted VOICE-to-HAND are retained. No push.

## Functional/configuration review

Only firmware diff from6293c410 is Hand app diagnostic capture. Ordinary deadman
input, Neutral/eligibility Boolean, click observer/thresholds, STOP/report publication,
mode coordinator/ACK credit reset, RF/common/protocol, central/F-01 and Voice V3
remain unchanged. The radio-health read was extracted once to a local for its log
snapshot; it is still the same required predicate, not a replacement grant.
Source decision-block comparisons and retained54 actual-Hand-loop normal/sanitizer
executions were verified by hashes; no broad software campaign repeated.

21 actually compiled repository C inputs match the checkpoint. Actual RF5/HandV2/
ICR_LITE flags and -fstack-usage verified. SDK config byte/SHA is identical to the
previous deployed Hand:4984759f116ecb468fae131874af2fefe795179fd368f794a77beb0fffc79aaf.
ESP-IDF5.4.1, Xtensa GCC14.2.0, esptool4.13.0; no C compiler error/warning. Existing
BT Kconfig visible-if warning remains explicitly recorded. Build version can carry
-dirty due to unrelated host/docs, while firmware inputs match the local commit.

App776816 bytes SHA f463b1d8c84b375e578729571a6225a25d3fa5d60c28329279b68e413475ee56.
1MiB app partition leaves271760B (~26%). Static DRAM16112data+23552BSS=39664B and
IRAM97250B vectors/text unchanged. Main stack config3584B; app_main static frame656B
(previous592), tc_step64B unchanged. Diagnostic formatting consumes execution time;
no measured high-water, WCET or identical physical latency is claimed. Logging is
reject-only after priority STOP/report, with no task/queue/retry/deadline changes.
All runtime guards remain. Functional timing constants are unchanged, not tuned.

[Deployment manifest](evidence/M10_TRIPLE_CLICK/hand_diag_build_20261218_01/deployment_manifest.json)
pins exact new Hand images/config/source and unchanged Bridge/STM32 identities,
plus previous Hand timing06c4…8dea37 rollback. The candidate manifest honestly reuses
retained board builds rather than claiming they were recompiled. A14-file target
ELF/BIN/MAP/config/build-log archive is locally restore verified; originals retained,
no remote-backup claim. Hand bootloader build hash changes with the build metadata;
partition image unchanged. No rejected initial Hand artifact is selected.

## Host decoder and assembled operator sequence

Same one-ROM/one-stub/one-write +three supported full-image read_flash workflow,
MAC38:18:2b:2e:e9:d4/by-path0:4 before write, full byte/SHA identity before app reset,
fixed600s worker/no retry. Bridge/STM32 are neither programmed nor freshly read back.
The new test gates on this deployment's actual PASS receipt before touching hardware.

RF-only launcher starts in HAND, accepts ONE manual Triple toVOICE,0START; no UDP,
Wi-Fi switching, microphone, held-source or F-01. Existing actual ACK correlation,
7s independent off/stationary admission and ≥7s sampled post-ACK settled proof stay.
Precise diagnostic decode saves current failed predicates/ages/mailbox/gesture/
debounce state. A missing snapshot is unresolved; all-pass-on-reject is flagged
inconsistent. Mailbox failure marks its other snapshot fields untrusted, and no
new observation is used to invent the previous failure's cause.

5 decoder tests PASS using retained native Hand-loop logs for both modes/predicates.
3 complete actual shell/Python operator mocks PASS: deployment+successful HAND→VOICE,
RF freshness reject and mailbox reject; correct decoded reports, preserved ABORTs,
zero network/Voice processes/START, one console open per port and normal closure
only for success. These are software mocks, not new hardware acceptance.

[Concise operator commands](M10_HAND_ELIGIBILITY_DIAGNOSTIC_RUNBOOK.md). Actual
Hand diagnostic deployment and HAND-to-VOICE outcome remain pending operator data.
Natural VOICE-to-HAND943ms stays accepted; its earlier failed tail, UDP STOP gap,
held/F-01, obstacle/IWDG/system/ground limitations retain their original scope.
