**21December execution update:** observation produced valid partial data then ABORTed on genuine epoch retirement. [Closeout and no-more-idle decision](M10_VOICE_DIAG_EPOCH_PARTIAL_CLOSEOUT_VI.md). Do not execute the observation command below again; observer subscription is spent for this boot.

# Observation bị chặn vì READY — host expectation defect

Review offline `voice_path_diag_stm32_observe_20261221_01`. Cả hai application
identity đã PASS; không nạp/đọc flash/reset lại. Original root/observation ABORT,
exit1 và toàn bộ27 inventory payload entries vẫn nguyên. Deployment riêng exit0,
STM39084 bytes/full SHA2bc85095…49dea; Bridge recovery816624/full SHAca8cc976…6cfe7.
`deployment/stm32/state.json` là progress record cũ trước readback; final
`result.json` PASS/readback và exit0 xác nhận kết quả, không sửa state lịch sử.

## Exact predicate

Frozen snapshot `tick=6541`, versionB2000003/88words/profile2, ack1:

| Field | Actual | Old predicate |
|---|---:|---|
| icr_state | **1 (ICR_READY)** | **==0: FAIL** |
| output_inhibited | 1 | true: PASS |
| authorized | 0 | zero: PASS |
| stby | 0 | zero: PASS |
| ccr1 | 0 | zero: PASS |
| ccr2 | 0 | zero: PASS |
| pi_enabled_mask | 0 | zero: PASS |
| drive_permit | 0 | zero: PASS |

Profile/init/fault gate PASS: initialized1, faults0, icr_fault0. command0,
intent0, targets/duties/speeds0, stationary_ms6432, starts/icr_starts0. Raw CLI
redecoded from the pinned ELF layout matches **all88 saved fields**. Independent
RAM diagnostic at tick6609 also reports modeHAND1/stateREADY1/fault0/starts0 and
same epoch. No ABI/address/enum decode defect identified.

Actual deployed `icr.h` enum: IDLE0, READY1, RUNNING2, FAULT3. In `icr_lite.c`, a
valid released/Neutral Hand report can set READY without motion authorization.
`icr_motion_hw.c` inhibits motion whenever unauthorized/faulted/not RUNNING.
The observed READY is a safe nonmoving state, not a fault or unsafe output.
It was wrong for a passive no-START diagnostic to require numericIDLE0 only.

`uart_errors=1`, `comm_soft=1`, `comm_resyncs=1` already existed before observation;
comm_hold0/comm_hard0 at snapshot. Do not erase/hide those counters or claim their
physical cause. No fault clearing is needed/authorized. Startup incident cause
cannot be determined from these cumulative counters alone.

Useful preliminary STM evidence:164STATUS attempts/starts/completions, HAL errors0,
TX duration max5ms, STATUS begin max42ms/complete max43ms, main max3ms, busy_age0.
These are boot-to-snapshot maxima, not ACTIVE or end-to-end communication acceptance.
Capture/OBS1 had **not started**: no window.json/pcap/observer records. No movement
stimulus occurred in the rejected preparation.

## Minimal host correction, safety preserved

Existing observer launcher now admits only nonmoving **IDLE0 or READY1**, both for
snapshot and actual STATUS. FAULT/RUNNING/unknown values remain rejected. Every
output/fault/START/session/freshness/counter guard remains; require explicit
output_inhibited1 and command0. Actual output enable never admitted just because
the state is READY. No firmware, authority, STOP, timer or communication deadline
changed. No reset/K0/automatic recovery or retry.

5 focused checks PASS: exact old failure reproduced using retained source+raw
fixture, corrected READY accepted, output/fault/RUNNING rejection, exact assembled
READY observation-only path with no deployment, retained identity corruption,
STATUS fault abort/cleanup. File-only `--check --observe-only` PASS.

## Một command observation-only — operator thực thi, VM rời

Giữ VM rời/cutoffOFF, Hand nhả/Neutral; đóng Voice/serial/SWD debugger. Không đổi
wiring/nguồn. Lệnh kiểm **file deployment/readback đã lưu**, không đọc flash chip:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u tools/run_voice_path_diag_once.py --observe-only --session docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_path_diag_observe_only_20261221_01
```

Sudo password nếu hỏi, Enter một lần xác nhận VM rời. Tự kiểm mạng/powersave,
snapshotRAM mới và capture/observer30s. Không deploy/reset/flash readback,
START/ARM/STOP/MODE/K0/mic. `WAIT30s`: giữ nguyên, không gõ/bấm. Expected
`[3/3] COMPLETE`; nếu ABORT không chạy lại hoặc xóa marker. Original aborted
session không được sửa thànhPASS. Safety mismatch vẫn phải dừng.

Sau capture review raw packets/counters, báo đúng boundary và ACTIVE-only gaps.
Idle/READY observer COMPLETE không giải quyết hoặc chứng minh đã hết intermittent
feedback silence. Chưa chạy hardware observation trong preparation này.
