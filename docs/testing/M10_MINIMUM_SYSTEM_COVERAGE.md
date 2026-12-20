# M10 — coverage tối thiểu trước tích hợp vật lý

20/12 latest: [powered Forward actuation observed, control INCOMPLETE](M10_VOICE_POWERED_FEEDBACK_SILENCE_REVIEW_VI.md).
One START/three KEEP/148ms feedback-silence guard; no active speech STOP before
interruption. Underlying path unlocalized;4-thread ASR did not overlap. Microphone
VM-OFF PASS remains. Hand2–5 on hold; one passive-capture-assisted completion
proposal only, no broad repeat or deadline change.

20/12 latest: [4-thread live mic VM-OFF scoped PASS](M10_VOICE_MIC_HARDWARE_CLOSEOUT_VI.md);
bốn pending/spoken STOP cancellations, no START/timeout in PC evidence. Powered
profile remains pending one proposed raised-wheel Forward/STOP, not a repeated
mic-only/4direction campaign. Supplementary HAND idle UDP STOP ACK28.14ms is
operator-reported separately; intermittent XSTOP cause remains open.

20/12 latest: operator reports ground HAND4 directions and both stationary Triple
transitions work; PC actual VOICE/STOPPED/IDLE ACK reported. Classify as functional
operator observation, not new instrumented reliability/STOP/loss/ground-angle PASS.
VOICE movement recognition remains unreliable. [Checkpoint](M10_PHYSICAL_PROTOTYPE_CHECKPOINT_VI.md).

20/12 latest: assembled Forward attempt **ABORT before action**; central received
Bridge-source STOP, not a violated central age threshold. Operator had connected
VM but cutoff was OFF. [Review](M10_ASSEMBLED_HAND_IDLE_ABORT_REVIEW_VI.md).
No START/output; Bridge producer unlocalized, no new hardware attempt prepared.
Prior input recovery/bench/held-source scopes remain closed independently.

20/12: [fresh released Hand input recovered](M10_HAND_INPUT_RECOVERY_CLOSEOUT_VI.md),
zero START/output. Calibration inferred from VALID source gate, not readable cal1
log; USB cycle started without prior accepted source, so no loss/return verdict.
[One assembled raised-wheel Forward/release proposal](M10_ASSEMBLED_HAND_FORWARD_RELEASE_VI.md)
is prepared/mock-only, pending VCC/STBY/VM readings review. Direct2S motor supply
and fixture/cutoff confirmed; no ground admission or repeated bench campaign.

19/12/2026 · F-01 hardware verification hoãn/chưa verified; một RX observation đã
[review và đóng](M10_RX_ONLY_ONCE_CLOSEOUT.md), không chạy lại. Tất cả session F-01
giữ nguyên; không thêm hardware approval. Chỉ stationary switching nằm trong
scope hiện tại; các hàng active-transition trong matrix cũ là lịch sử, không phải
một campaign bắt buộc mới. HW luôn có giới hạn identity/fixture, không là reliability PASS.

| Chức năng | Phân loại và bằng chứng tái dùng | Thiếu hụt thực sự / xử lý ngắn nhất |
|---|---|---|
| HAND 4 hướng/deadman STOP | **HW verified, scoped**: [M9.1](M9_1_HAND_BENCH_CHECKPOINT.md), [RF4](B_LITE_HAND_RF4_WORKSTREAM_CLOSEOUT.md). Hình học và encoder bench; không ground acceptance | Không lặp bốn hướng bench; một Forward/release trên mô hình mới sau review VCC/STBY/VM, rồi review evidence trước bước khác |
| VOICE 4 hướng + active spoken STOP | **HW verified, scoped RF4/V3**: [Forward/STOP](B_LITE_VOICE_POWERED_SPOKEN_STOP_CLOSEOUT.md), [Backward](B_LITE_VOICE_POWERED_BACKWARD_CLOSEOUT.md), [turns](B_LITE_VOICE_POWERED_TURNS_CLOSEOUT.md). Raw campaigns vẫn ABORT | Chưa phải loaded/ground hoặc RF5 reliability verdict; tái dùng chức năng, không nạp lại firmware |
| PC4-thread microphone pending/STOP | **HW functional PASS VM-OFF**: [XUj0uO review](M10_VOICE_MIC_HARDWARE_CLOSEOUT_VI.md),4 pending/4speech-STOP ACK, no ASR timeout | No microphone-only repeat. One powered Forward/STOP proposal pending approval; not statistical recognition/physical STOP acceptance |
| Stationary HAND↔VOICE/ACK | **HW verified, scoped RF5**: [Triple](M10_STATIONARY_TRIPLE_CLICK_CLOSEOUT.md). ACK thực và post-ACK gate có scope riêng | Demo stationary trên mô hình là ngữ cảnh lắp ráp mới, không chạy lại isolated bench |
| Held-source/no automatic START khi về HAND | **HW verified**: [Held-source04](M10_HELD_SOURCE_HARDWARE_CLOSEOUT.md),0START/output,7s held/released | Đóng scope này; không lặp. Fresh movement sau chuyển mode vẫn phải theo release/Neutral/press hoặc voice confirm |
| Pending VOICE khi đổi mode | **Partially HW verified + SW**: /pause/pending cancel ở RF5 session06; /pause/settled/resume ở turns. Core authority/epoch software tests | Dùng /pause trước đổi mode, /resume sau ACK/settled; chưa có tự hủy pending qua mode subscription. Đây là giới hạn phối hợp, không cần redesign |
| M10-XSTOP-ACK-01 | **Partially verified**: mode-independent STOP SW verified; old idle HAND timeout retained. Supplementary operator-reported successful HAND STOPPED/IDLE RTT28.14ms; earlier jCOraw also has HAND ACKs | Successful idle transactions supplement evidence; do not repeat solely for clean verdict. Original intermittent timeout cause remains unlocalized, active cross-source/reliability not accepted. [Findings](M10_XSTOP_OFFLINE_FINDINGS.md) |
| ESP-NOW loss/return | **SW verified + historical/partial HW**: challenge120ms, no cached renewal, expiry/epoch guards; các raw RF4 incidents vẫn FAIL khi đã FAIL | Thiếu current RF5 loss-return end-to-end/no restart; USB recovery20/12 không đóng scope này vì trước đó chưa có proof hợp lệ. Chỉ kiểm đường còn thiếu; không RF stress/range campaign |
| UDP/source loss | **SW verified + historical scoped HW**: [UDPv2 loss282ms +47.512s off tail](B_LITE_M9_2_VOICE_SESSION_HARDWARE_REVIEW.md); fail-closed silence đã quan sát | Không relabel identity cũ là current RF5. Bổ sung current path nếu review không đủ; không mặc định flag loss cũ sẽ thắng Monitor440ms |
| UART errors/stale/duplicate/malformed | **SW verified + partial HW**: parser/CRC/source/epoch tests; actual soft/resync và UART incidents/các closeout cũ | Không cần physical packet-fuzz matrix. Dùng receipts hiện có; thêm stimulus chỉ khi defect thật hoặc thiếu proof output-off/no restart quan trọng |
| F-01 controlled recovery | **SW verified / HW DEFERRED, INCOMPLETE**: các session chưa đóng Monitor/K0 recovery scope | Ghi limitation, không mở lại F-01; không reset/bỏ latch để vượt một fault thật |
| CPU hang/IWDG/WWDG | **Deferred, absent verification** | Giới hạn rõ; cooperative guards không thay watchdog độc lập. Không implementation/campaign mới |
| Obstacle | **SOFTWARE VERIFIED, physical deferred** | Current OBSTACLE0 không bảo vệ vật cản; không chặn lắp cơ bản |

## Thủ tục hệ thống ngắn nhất đề nghị

1. Bắt đầu physical assembly/power readiness độc lập. Giữ F-01 deferred/unverified,
   không coi hoãn scope là recovery PASS hoặc yêu cầu chạy lại bench.
2. XSTOP latest: preserve supplementary successful idle HAND STOP ACK and old raw
   failures; no immediate repeated test solely for a clean verdict. Before further
   ground admission, explicitly characterize the remaining intermittent/active
   limitations from available evidence; no unsupported root-cause resolution.
3. Chỉ loss-return còn thiếu: cùng cấu hình đang dùng, snapshot output-off và source
   epoch/authorization trước/sau mất và nối lại. Một stimulus cho mỗi đường RF/UDP
   thật sự chưa có đủ bằng chứng; không mở active-switch matrix/UART-fuzz rộng.
   Idle0START có thể chứng minh source retirement/no restart, **không** chứng minh
   active braking. Nếu active evidence cần bổ sung, đề xuất riêng đúng một stimulus
   bị thiếu và operator approval; không suy từ idle thành active PASS.
4. Review cùng existing host/hardware evidence rồi mới đề nghị ground approval.
   M10-XSTOP phải được giải quyết/characterize bằng dữ liệu; không tự waive.

VM-OFF active loss có thể bị Monitor440ms cắt trước source-loss mechanism: khi đó
là evidence không isolate được, không communication-loss PASS. Source cache300ms /
proof160ms và PC feedback148ms là các lớp khác nhau; không tăng timeout, không
lặp blind. Dùng first cause/timestamps, chọn tối thiểu bổ sung sau review thay vì
bắt operator thực hiện một timing race thủ công.

Chưa có hardware mới được phép chạy từ tài liệu này. Không tạo launcher cạnh tranh
hoặc thay pins F-01. Sau review readiness/evidence đã có, chỉ chuẩn bị scope còn thiếu thực tế,
tái dùng console/capture/M10.1 cleanup helpers đã kiểm, một terminal nếu khả thi.
