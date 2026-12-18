# Natural Triple Click Hand-only build and operator preparation

18December2026. Local source checkpoint6293c410d3f7c0208b3c1bdd29bd5ef328fa6f90.
**Hand target build PASS / NOT DEPLOYED / HARDWARE PENDING.** No push or hardware
execution. Selective checkpoint includes only reviewed three firmware files,
associated tests/review/summary evidence; unrelated dirty status/handover preserved.
125-file source/native-evidence archive restore verified, originals retained.

One actual Hand build only, isolated fresh namespace
`evidence/M10_TRIPLE_CLICK/hand_build_20261218_01/`, existing serial builder/jobs1.
No Bridge or STM32 compilation. Actual21 repository C inputs match checkpoint;
configuration SHA4984759f116ecb468fae131874af2fefe795179fd368f794a77beb0fffc79aaf
is identical to deployed Hand. Real compile flags retain RF5/HandV2/ICR_LITE and
-fstack-usage. ESP-IDF5.4.1 / Xtensa GCC14.2.0 / esptool4.13.0. App version metadata is `demo-hand-rf4-observed-v2-11-g6293c410-dirty` because
unrelated host/docs changes remain in this worktree; the21 compiled repository C
inputs and reviewed firmware headers match the committed source, not an unrecorded
firmware overlay. No C warnings/errors;
known unchanged Bluetooth Kconfig visible-if warning retained, not hidden.

Application776240 bytes SHA06c4e9c390f7a43a979cf3afaae9760d28046f6c4c45482343e8f2d8e18dea37.
1MiB app partition leaves272336 bytes (~26%). Static DRAM data16112+BSS23552=39664B;
IRAM vectors1027+text96223 (~97250B). Main stack3584B unchanged; local static frames
app_main592B,tc_step64B. These are not complete call-chain/high-water/WCET proof.
Edge-only UART logs occur after STOP/report submission; physical responsiveness
still requires the short VM-OFF check. GPIO/safe boot/deadman/Monitor/authority
protocol/deadlines unchanged. Bridge/STM32/V3 artifacts remain retained identities.

[Deployment manifest](evidence/M10_TRIPLE_CLICK/hand_build_20261218_01/deployment_manifest.json)
pins source/config/images/offsets, retained boards and prior RF5 Hand rollback images.
[Candidate manifest](evidence/M10_TRIPLE_CLICK/hand_build_20261218_01/candidate_manifest.json)
reuses Bridge/STM32 entries honestly as retained builds. New Hand bootloader differs
with build version; partition image unchanged. All3 Hand images are reviewed for
byte-preserving esptool parameters; no other board needs deployment.14-file candidate
ELF/BIN/MAP/config/build-log archive is locally restore verified; no remote backup claim.

Operator helper reuses supported esptool write_flash +three whole-image read_flash
operations in one ROM/stub connection. MAC/by-path/exclusive ownership precede write;
all bytes/SHA verified before final app reset; bounded worker, no automatic retry.
New isolated launcher reuses current console initialization, SWD guards, C1 powersave/
STOP and correlated ACK/7s post-ACK settling, without microphone, held-source or F-01.
Only host parser extension is saving new CLICK lines beside existing mode records;
raw bytes/timestamps were already preserved. No Voice runtime/firmware change for
operator preparation. Fresh hardware markers remain unconsumed.

Focused mocks: normal deployment/full readback +exact one-terminal two-toggle closure,
wrong MAC, write failure, short/corrupt readback, busy USB, timing rejection and missing
ACK:8 supported cases PASS (mock_normal_04 final normal integration, mock_02 five failure cases;
mock_gates_03 two isolated units). Normal uses exactly one ROM connect/write,three reads,one app reset; isolated
opens each console once, no microphone/manual movement confirmation/START. Repeated
flash invocation rejected without another device action. Prior34 native normal+
sanitizer results reused by hashes; no broad regression campaign repeated.

Intermediate mocked closure hit stdin buffering in parent/child; final attestation
now read once in parent and passed explicitly. A final gate unit initially included
a preceding case's rejection; corrected by separate test directories. Original mock
failures/source are retained. Neither issue required firmware, protocol or timing
changes. [Operator runbook](M10_HAND_TIMING_DEPLOY_RUNBOOK.md) gives three commands.
Deployment and actual switching remain unverified until operator evidence is reviewed.
