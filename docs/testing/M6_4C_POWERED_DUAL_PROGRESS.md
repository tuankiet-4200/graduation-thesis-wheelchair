> **Checkpoint07/12/2026:** M6.4C đã đóng với **Conditional Hardware PASS**;
> [báo cáo/evidence hiện hành](M6_4C_DUAL_MOTOR_ENCODER_POWERED.md).
> Nội dung04/12 bên dưới giữ nguyên làm lịch sử. Hai thư mục early boot/idle và
> flash log được review04/12 hiện không còn; không tái tạo originals từ giá trị
> đã ghi. Latest phase real B đã nối TIM3; M7.1 là mốc kế hoạch tiếp theo.

# M6.4C — Powered Dual Motor + Real Encoders: IN PROGRESS

04/12/2026 · baseline M6.4B `fc871e9711a0fcc9b247953cded885fa5541fed0`.
[Roadmap](../architecture/IMPLEMENTATION_ROADMAP.md),
[BOM/source gate](../hardware/CURRENT_HARDWARE_BOM.md),
[runbook](M6_4_HARDWARE_RUNBOOK.md). Đây là ghi nhận tiến độ, **không phải completed
M6.4C checkpoint**. Powered motion M6.4C chưa thực hiện.

## Kết quả hiện có và cấu hình

Profile `M6_Dual_Motor_Encoder_Powered_Bench`: profile_id2, allow_vm1,
ABI0x00060401; ELF SHA256
`2791af7fed88714e27b207b6a8d0458063c0caf56b37493b19be437f269e2a90`.
Artifact powered đã có từ M6.4A; sự tồn tại profile không chứng minh powered test.

| Kiểm tra đã thực hiện thủ công | Trạng thái/phạm vi |
|---|---|
| Powered profile inspection | PASS theo cập nhật và helper metadata |
| Flash/verification | PASS, original flash log có download verification/software reset |
| Safe boot | PASS với **VM physically disconnected**, disabled/running0/compares0 |
| Stationary | PASS với **VM physically disconnected**, A/B count0, valid1, lỗi/fault0 |
| Static điện | PASS theo ghi nhận: PD2/PD12/PD13≈0V, encoder supply≈3.3V |
| LM2596 | Output≈5V không tải; chưa loaded/dual-load verification |
| B winding | 12.1Ω−leads0.4Ω=11.7Ω, không suy ra dòng nguồn cho phép |
| B encoder | VCC3.28V, C1/C2 static LOW0.01V; Logic Analyzer hai kênh LOW |

Motor A/B nối lần lượt TB6612 channels A/B; encoder A nối TIM2 PA0/PA1. Encoder B
chỉ nối Logic Analyzer CH1/CH2 qua series1kΩ, **chưa nối TIM3 PA6/PA7**. Hộp số
làm bánh B khó quay tay. GreatPower2S1P2000mAh, LM2596≈5V, công tắc ngắt đã lắp.
VM disconnected trong các lượt boot/stationary này; không đồng nhất thành powered idle.

## Evidence tồn tại và đã đọc offline

Ngày04/12 đã kiểm tra thực tế cả ba đường dẫn dưới: không thiếu. Hai thư mục
chứa14 và12 file gốc, cộng flash log là27 file. Chỉ đọc file đã lưu, không kết
nối ST-LINK hoặc chạy helper hardware. Evidence M6.4C vẫn ở `/tmp`, chưa archive
vào repo trong checkpoint tài liệu này; cần lưu bền đầy đủ khi tạo checkpoint M6.4C.

| Evidence gốc | SHA256 của file được đối chiếu |
|---|---|
| `/tmp/m64-powered-user-flash.AM91x4.log` | `5813e531ca4d4e08ba9709e17d14c7227a49ba84a479611267b79abe8e89b020` |
| `/tmp/m64_powered_boot_4aa73a3u/boot.json` | `a51a7c4686fcfa7caf3d5e08346a1af6c03bd0c48643dee529ea67dced429389` |
| `/tmp/m64_powered_capture_6eyhbbpl/capture.json` | `4cdf0b6ff07b76dd3a0d8286cff7addb57fb39aa010d900809869cb0fd4084cd` |

152-byte binary khớp JSON từng trường, requested snapshot ID và separate even
publish-sequence readback khớp trong cả hai captures. Metadata khớp ELF hash ở
trên. Flash log không tự in ELF SHA256. Giữ nhãn OBSERVATION ONLY trong JSON gốc.

| Frozen field | Boot | Stationary |
|---|---:|---:|
| snapshot_id /publish_seq | 1/2 | 2/4 |
| profile_id /allow_vm /version | 2/1/0x60401 | 2/1/0x60401 |
| state /reason | 0/2 (DISABLED/STOPPED) | 0/2 |
| enabled /running /compare_a /compare_b | 0/0/0/0 | 0/0/0/0 |
| raw/position A và B | 0/0 mỗi encoder | 0/0 mỗi encoder |
| samples mỗi encoder | 1222 | 1407 |
| loop tick_ms | 12224 | 14078 |
| encoder sample tick_ms mỗi bên | 12220 | 14070 |
| gap_ms /valid mỗi bên | 10/1 | 10/1 |
| encoder errors/faults và motor/global faults | 0 | 0 |

Δ185 samples/1850ms tương ứng trung bình10ms, không đo từng interval/jitter.
valid1 chỉ continuity/arithmetic initialization; không chứng minh real B signal
vì B chưa nối STM32. Live status không atomic; endpoint snapshot không chứng minh
PWM waveform, pulse timing hoặc zero transient interruption bởi SWD HOTPLUG.

## Remaining blockers và bước tiếp theo

1. Xác minh B HIGH level, dynamic quadrature, topology/pulls và compatibility
   trước nối TIM3; static LOW không đủ và series1kΩ không chứng minh level shifting.
2. Đánh giá source current capability/protection, module LM2596/TB6612, dây,
   ngắt nguồn và tải hai motor theo source gate hiện có; switch đã lắp không
   chứng minh quá dòng được bảo vệ. Giữ battery caveats và deviation M6.3C.
3. Khi điều kiện điện/nguồn đạt, thực hiện riêng powered idle, A-only, B-only,
   đồng thời/tổ hợp chiều, independent real counts, STOP và final verification;
   đo actual PWM/pulse duration và ghi các mục chưa đo.
4. Lưu original evidence/manifest, đánh giá acceptance thực tế và tạo checkpoint
   M6.4C trước M7.1. Không tăng20%/100ms hoặc bỏ STOP/timeout/no-restart.

Chưa kiểm powered idle, single-channel powered motion, dual motion, real B TIM3
integration, final powered verification. Calibration/CPR/topology, active-motion
STOP và dynamic power vẫn mở. Không có firmware/build/flash/reset/hardware
operation mới trong lần cập nhật tài liệu này; M7 chưa bắt đầu.
