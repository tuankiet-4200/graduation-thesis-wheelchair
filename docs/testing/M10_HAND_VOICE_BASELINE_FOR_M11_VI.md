# Baseline HAND/VOICE trước M11

22/12/2026, checkpoint local theo yêu cầu operator. Không push/hardware.

- Hand recalibration candidate783168/SHA3e8efccb… đã deployed/full byte-SHA256
  readback accepted trong session03. ClassicReset/ROM115200→19200 recovery đã được
  operator chạy; hai session connect-fail01/02 giữ ABORT/no-write.
- Raw `vmoff_i2hx6nxf` có SUCCESS STORED32.8/11.1; `vmoff_orr8qq14` có NVS RESTORED
  cùng reference và actual Hand mode RESULT outcome1/known1/actual1. Các observer
  ABORT (ST-Link unavailable, not-stationary/output-off, cross-phase reset/counter)
  **giữ nguyên**, không đổi thành whole-session PASS.
- **Operator xác nhận mới nhất** recalibration/NVS persistence thành công,
  restored `refP=4.3`, `refR=-1.9`, về HAND `outcome=1 known=1 actual=1`.
  File đã cung cấp tại thời điểm review vẫn chứa reference32.8/11.1; chưa có raw
  line4.3/−1.9 trong retained dataset được chỉ định. Ghi latest values là operator
  observation, không sửa raw hay giả timestamp/instrumented full scope.
- `voice_normal_YMRL6R`:7START accepted,2STOPPED/2COMPLETED/3RUN_LIMIT,
  2MODE_WAIT refusals/noSTART,2fresh recoveries, no ACTIVE UNCERTAIN, exit0.
  [Review đã giữ](M10_VOICE_YMRL6R_CLOSEOUT_VI.md). Physical smooth movement theo
  operator; không có ground-angle hoặc motor fault acceptance bổ sung.
- HAND assembled four-direction/deadman và stationary Triple Click scopes trước
  giữ nguyên. F-01 hardware incomplete, independent watchdog deferred, obstacle
  STM32_OBSTACLE=0, intermittent VOICE feedback silence/batching/startup limitations
  **chưa giải quyết**. Không gọi reliability hoặc whole-system safety đã đạt.

Milestone checkpoint giữ actual implementation và scoped functional results, đủ
chuyển sang M11 theo quyết định operator; không làm lại campaign cũ để kiếm verdict
sạch. Existing manual-confirm PC/Android mock là baseline lịch sử, sẽ được M11 thay
bằng auto-execution có listening admission, giữ central ARM/START/STOP/freshness.
Loại manual confirmation là thay đổi yêu cầu assignment, cần supervisor chấp nhận.

Source/tests/tooling/docs/metadata được selectively commit; bulky raw/artifacts/
rollback và previous payload75files giữ nguyên và hash-indexed local archive có
restore verification theo EVIDENCE_RETENTION.md. Không commit generated build trees,
downloaded models/SDK, firmware BIN/ELF/archives hoặc hàng nghìn raw captures.
Clone Git cần copy matching local archive để restore payload; không claim remote
backup. Preservation branches/tags/worktrees không thay đổi.
