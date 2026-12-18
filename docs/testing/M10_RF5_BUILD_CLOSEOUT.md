# M10 RF5 synchronized candidate — build closeout

17December2026 · **BUILT / NOT DEPLOYED / PENDING HARDWARE VERIFICATION**.
No flash, reset, readback or actual hardware execution. VM stays disconnected.
No Voice V3/VAD/Whisper/PI/transport timing change. No direction trials repeated.

## Checkpoints and concrete review correction

F-01 remains independently recoverable at eee3941dc2a6054b10a1feced100c3376dcbcc0c.
Triple Click checkpoint: **6a2ac153321c699207802cdc02bcae3203993537**.
Hand-only recovery compatibility correction: **15e72f781694528d7d95ac03d8ff646de6bb00b1**,
current local develop HEAD. Both are local commits; no tags/branches deleted or push.

Review found a real composition defect: a Triple Click refused/UNKNOWN in FAULT
made Hand suppress all ordinary reports, including released-Neutral proof needed
by F-01/K0. An actual Hand-loop host reproducer failed at `central.source_released`.
The correction keeps movement invalid while UNKNOWN but permits genuinely fresh
released-Neutral reports. A new press is still invalid until explicit reconciliation;
no permissive authority, deadline, fault-clear or mode gate was added.

The failed reproduction and first builds are retained in M10_RF5. Original Hand
build_20261217_01 is **NOT deployment eligible**. Final Hand was built after the
correction. Six targeted normal/sanitized flows PASS (normal, lost ACK, fault→manual
HAND→released proof→K0→same-ID QUERY), all zero START;24 ordinary actual Hand-loop
regressions PASS. Earlier44×242 unit,62 app-loop,32 Voice, RF4 lease,5 PC and30
M10.1 results were hash-verified and retained, not needlessly repeated.

## Exact candidate artifacts

[Candidate manifest](evidence/M10_RF5/build_20261217_02/candidate_manifest.json)
contains full source maps, actual compile commands/configuration hashes, all ELF/
BIN/MAP/boot/partition/SDK artifacts, toolchain versions and rollback pins.

| Application | Bytes | SHA256 |
|---|---:|---|
| Hand RF5 |775152|14c539cdf42470a90496082415f8bdb4c13a45ccb0337eab391f8017dc2c7d31|
| Bridge RF5 |813728|a66b641312f996d4a735352828a28c003242304c665d61fcb60bf1e8523c488c|
| STM32 F-01, obstacle disabled |38628|d839cf560dbeee142273c2a742f16621cd583b6a7859db2708b6c2de538b627a|

Build_02 contains final Hand/STM32. The Bridge artifact is reused from build_01,
compiled at6a2ac153. All21 actually compiled repository C inputs and every shared
header/config match15e72f78. Comparing the entire Bridge source-copy inventory to
current firmware finds exactly one difference: **unused ESP32 Hand app_icr.c**.
It is absent from Bridge's compile database. This is verified input equivalence,
not a claim that Bridge was rebuilt at15e72f78. Hand21 and STM3246 compiled C inputs
also match their recorded source checkpoint. No cached executable is called a new
build. Three boards were newly compiled; Hand alone needed a second concrete-fix build.

Both ESP builds use installed ESP-IDF5.4.1 / Xtensa GCC14.2.0, retained deployed
SDK configs, ICR_LITE/HAND V2/RF5 opt-in and diagnostic -fstack-usage. No existing
SDK setting changed. One known SDK BT Kconfig `visible if` warning each; no C
compiler error/warning. STM32 uses CubeIDE2.2.0 / ARM GCC14.3.1;0 errors/0 warnings.
All builds ran sequentially with one compiler job. Builders never expose device APIs.

## Actual configuration, compatibility and protection review

Both ESP compile databases explicitly contain HAND_MODE_TRIPLE_CLICK=1,
HAND_RF_TWO_STAGE=1, ICR_HAND_INTERACTIVE_V2=1 and ICR_LITE=1. Hand/Bridge RF is5,
46 bytes, CRC and paired peer/channel6 unchanged. UART remains wire3/46-byte raw/
49-byte frame; UDP remains v2/8765. Frozen62-file Voice indoor V3 is unchanged.
See [RF5 contract](../protocols/B_LITE_HAND_RF5.md). Do not mix RF4 and RF5 ESP apps.
STM32 receives existing absolute MODE/result, not a new RF5 opcode.

All actual STM32 C/assembly commands explicitly include STM32_OBSTACLE=0,
ICR_HAND_INTERACTIVE_V2=1, ICR_LITE=1, B2_HAND_DEMO_MS=30000, B2_ALLOW_VM=1 and
existing runtime/motion profile. No obstacle modules are in compile commands;
ELF symbols contain no obstacle/vl53/om/I2C-init acquisition path. DEMO_DEGRADED is
not enabled. This **provides no obstacle protection**; M10.3 remains a separate
software checkpoint with physical sensors unavailable. The image uses powered
profile2; VM is physically disconnected during the proposed logical verification.

Queue20ms, genuine proof120ms, central source160ms, UART RX200ms, Voice source300ms,
publisher50ms, Voice4s/HAND30s, Monitor startup440ms and CCR160 cap are retained.
Replay/retired IDs, UNKNOWN→manual QUERY, STOP priority, central admission and
F-01 physical off/stationary/released/K0 restrictions remain. Operator software
keeps the current20ms service guard and all authority/START/output/counter gates.

Safe-boot review: current initialization inhibits PD2/STBY/CCR and driver/PI before
motion admission; new boot/session requires fresh source/authorization, not replay.
Compile/link checks are not physical safe-boot, GPIO pulldown or reset acceptance.
The CPU-hang question remains separately open below.

## Flash, RAM and stack/runtime limits

[Usage review](evidence/M10_RF5/build_20261217_02/usage_review.json) retains section
reports and actual compiler .su records. ESP generic `size data` includes mapped
flash constants; it must not be reported as all SRAM.

| Target | Static data+BSS | IRAM vectors+text | App flash / reservation |
|---|---:|---:|---|
| Hand |16112+23552=39664 bytes DRAM|97250 bytes|775152 /1048576 bytes;273424 free|
| Bridge |16144+34336=50480 bytes DRAM|99890 bytes|813728 /1048576 bytes;234848 free|
| STM32 |12+9976=9988 bytes RAM|N/A|38628-byte BIN;512KiB linker flash. Heap/stack minimum reservation1536 bytes in128KiB RAM; no CCM allocation|

Hand app_main560B; Bridge app_main432B; vbl_receive176B + vudp_decode640B local
frames. Both existing ESP main task stacks remain3584 bytes; trace exporter keeps
its existing4096-byte task/canary. STM32 main32B, icr_stm32_step168B,
icr_motion_hw_recovery_stationary8B and b2_recovery_stationary776B (private-copy
proof), motion_step56B. The1024-byte linker minimum stack reservation is **not a
hard MSP allocation**; RAM remains available above static data/heap. Do not turn
these individual frames into a certified call-chain bound. SDK library maximum
frames may be in unrelated tasks; .su existence does not prove a symbol is linked.

No full dynamic call-chain/HWM/IRQ nesting or target WCET measurement was executed.
Proof evaluation has bounded copies/finite checks, gesture observation is constant
work and no extra periodic publisher/owner was added. Mode log bursts and radio/
USB scheduling remain unmeasured against the existing20ms service requirement.
Future VM-OFF telemetry guards abort on a service maximum>20ms; no deadline increase
is proposed. No static capacity failure was found; hardware timing acceptance is pending.

## Operator preparation, rollback and remaining scope

[Consolidated operator runbook](M10_RF5_VM_OFF_OPERATOR_RUNBOOK.md) supplies all A/B/C
commands after future separately approved deployment. One persistent mic process,
zero START button/mode phase, then an independent bounded capture for the declared
one-START Monitor/F-01 phase; no board restart or redundant readback between them.
Fresh ARM-only/STOP after recovery verifies new authorization without a second START.
Corrected M10.1 FirstAbnormality is used directly. No passive packet recorder is
needed for this focused session; do not invent a recorder PASS. Existing recorder
helper/provenance rules stay pinned for future campaigns that actually capture UDP.

Exact assembled scripts are exercised with a hash-pinned mock-only physical-IO
backend. Normal full flow, missing/busy USB, no ACK, excess START, first ASR timeout,
no retry, raw expected exit2 and A/B/PC cleanup are covered; pure guard tests add
schema/PWM/unauthorized output/service-gap/stale delivery checks. This is software
verification, not microphone, device or physical acceptance. The final real session
is fresh and has no hardware execution/once/admission/deployment/PASS markers.

Rollback is a **separate operator-approved deployment**, never automatic: retain
RF4 Hand772608/f5dfbd47…, Bridge811344/d17b2971… and STM3238092/1bfef681…;
use their original manifests/boot/partition/full-identity restore procedure in
[RF4 checkpoint](DEMO_HAND_RF4_CHECKPOINT.md). Restore a matched ESP pair, not a
mixed protocol. Restore STM32 only if that approved rollback scope requires it.
The old STM32 retains F-01's known Voice-fault recovery limitation; do not advertise
corrected recovery after rolling it back. Keep VM off, verify newly deployed exact
identities, then fresh mode/source admission. No flash/restore command was run here.

[CPU-hang disposition](M10_WATCHDOG_DISPOSITION.md) is mandatory for full R-09 fault/
watchdog closure; independent STM32 watchdog remains unimplemented in this candidate.
Remaining system arbitration/loss, sensors, power/mechanics/ground/reference measures
and report/release gates remain in the M10 roadmap. No powered direction repeat is
required solely to improve historical campaign verdicts.
