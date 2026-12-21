# MODE_WAIT hardware closeout — 21/12/2026

**FUNCTIONAL PASS — đóng phát triển VOICE cho demo luận văn không người có kiểm
soát.** Operator xác nhận mọi movement được cho phép chạy đúng, đổi HAND/VOICE
nhiều lần, MODE_WAIT đúng, không cần `/resume`. Đây không phải kết luận chứng nhận
an toàn hay độ tin cậy liên lạc. Bỏ HOLD triển khai HAND Phases2–5 sau checkpoint
này; không yêu cầu thêm campaign VOICE để đạt verdict sạch hơn.

## Đối chiếu normal app dR885P

`voice_normal_dR885P/voice_events.jsonl`: 12 confirmation outcomes, đúng9 ARM→START
ACCEPTED/VOICE/ACTIVE,3 ARMrequest1 REJECTED/WRONG_MODE/HAND/IDLE/active0/tokenempty.
Mỗi refusal chỉ có1 ARM, không START/KEEP/STOP; context cũ bị bỏ. Tất cả12session
khác nhau;9 movement token khác nhau, không trace drop. Không UNCERTAIN,
FAIL_CLOSED, ASR_TIMEOUT/ASR_RECOVERED. Exit0;2 worker exit0, first_exception và
unhandled_timeout null. Startup mic READY84frames, warmup64; không retest mic.

| Confirm ID | Intent | START | Kết thúc |
|---:|---|---:|---|
| 1 | FORWARD | 1 | STOPPED |
| 2 | BACKWARD | 1 | STOPPED |
| 3 | TURN_RIGHT | 1 | COMPLETED |
| 4 | FORWARD | 0 | REJECTED |
| 5 | FORWARD | 0 | REJECTED |
| 6 | FORWARD | 1 | STOPPED |
| 7 | BACKWARD | 1 | STOPPED |
| 8 | TURN_LEFT | 1 | COMPLETED |
| 9 | FORWARD | 1 | STOPPED |
| 10 | TURN_RIGHT | 0 | REJECTED |
| 11 | FORWARD | 1 | LIMIT |
| 12 | TURN_LEFT | 1 | COMPLETED |

Refusal4/5 rồi fresh speech+`/confirm6`: MODE_READY AUTHORIZED/VOICE/IDLE ở
5757.361464 PC-monotonic, token/epoch/session mới, sau đó STARTrequest2 ACCEPTED,
cuối STOPPED. Refusal10 rồi speech+`/confirm11`: MODE_READY5865.259148, session/
epoch/token mới, STARTACCEPTED, cuối RUN_LIMIT. ARM ACK→STARTsend0.093/0.105ms,
đều trong500ms; không lệnh cũ được replay. Không LISTENING recovery event từ
`/resume`; operator cũng xác nhận không dùng `/resume`. Actual ARM là central
stationary authorization qua gate đang có, không mode cache hay suy từ IDLE đơn lẻ.
Không có raw từng MODE_RESULT nên không gán timestamp cho động tác chuyển mode.

9movement:5STOPPED/3COMPLETED/1LIMIT(RUN_LIMIT), terminal đều IDLE/active0/tokenempty.
Report deltas lần lượt1808,1968,1739,2459,1729,1753,2148,4020,1728ms; đây là khoảng
RESULT/STATUS report, **không phải exact PWM-on time**. Không có SWD/encoder/targets
trong normal log để đo motor timing/ground-turn accuracy.

479accepted feedback,0rejection counters. Max conservative accepted **source-age**
149.257ms (<300ms), không phải max feedback interarrival và không mâu thuẫn guard
silence148ms. First-response request trace không chứa mọi STATUS lặp START-id;
không pcap nên không tính được complete max CENTRAL_STATUS gap. Chỉ kết luận guards
không báo active silence trong lượt này.5STOPPED có5full Stop audio clips bắt đầu
sau START; ASR hoàn tất trước STOPsend, protocol trả actual STOPPED/VOICE/IDLE.
STOP RTT28.603/29.548/26.324/45.556/28.266ms. Mailbox gộp speech/keyboard, không có
raw keyboard-origin log để loại trừ một phím đồng thời, nhưng không nhầm shutdown
với5active spoken STOP. Shutdown STOP riêng xảy ra3.7s sau turn cuối COMPLETED,
VOICE/IDLE, RTT22.765ms, không có START.

## DkOXRZ: startup từ chối đúng mode, không timeout

Raw4files, actual_exit1 giữ nguyên, không voice_events/microphone phase.
STOPrequest1 gửi2026-12-20T23:47:09.327675Z, reply45.024ms (<150ms), beacon5389079,
epochb2b154ade584bc72. Actual **ACK/STOPPED/OK/HAND/IDLE/active0/tokenempty**.
Trong6conditions của wrapper, **chỉ `reply['mode']=='VOICE'` false**. Session/request
và decoder validation hợp lệ; không phản hồi sai định dạng hay mất gói được chứng
minh. Network preflight PASS, profiledisable/runtimeoff, route192.168.4.1 qua wlo1,
IP192.168.4.2; ping103.136ms không giải thích lỗi mode. Lượt sau central VOICE với
ACK30.312ms/beacon5547986, epochb2b154ade584bc7a. Không có mode-operation log giữa
hai lượt để tự kết luận người dùng/challenge/reset làm đổi mode. Không có bằng
chứng stale STATUS; cũng không đủ per-hop data để chứng minh trạng thái toàn hệ
thống. Cặp này cho thấy **actual HAND khác expected VOICE**, không chứng minh lỗi
“lần đầu app startup” hoặc regression MODE_WAIT. Không cần sửa nguồn/deadline cho
check đang đúng này. Khi startup báo HAND: giữ VM rời, chọn VOICE đứng yên rồi mở
app; không mong mở lại app tự chuyển mode. Không auto-retry thêm STOP hay tự MODE.

## Bảo toàn và giới hạn

Raw mới10files giữ nguyên, cùng pair archive32,079bytes SHA256
`8eb46c40ce300aa54ff1d05efa8eef616a7ed730f397ebefe06952e0ab0c5103`.
Archive trong `archives/m10_voice_operational_20261221_01/mode_wait_pair_20261221_01.tar.gz`;
inventory và full temporary restore10members PASS tại
`evidence/M10_VOICE_TERMINAL_FIX/mode_wait_closeout_20261221_01/`.
12raw files W4g3kf/OaBNA3 và archive trước rehash PASS. Không rewrite exit/ABORT.
Source candidate tools hashes khớp software verification62methods PASS; không đổi
firmware/deadlines/ASR, không build/flash/reset/readback/hardware execution mới.

Intermittent ACTIVE feedback silence (OaBNA3 và các lượt lỗi thật trước) **unresolved**;
không tuyên bố đã sửa hoàn toàn. Startup/cold-boot/serial và ASR limitations trước
vẫn giữ scope cũ; DkOXRZ riêng là mode mismatch. Demo vẫn cần cutoff, không người,
manual confirmation, STOP/feedback/fault/authority guards và dừng ngay khi UNCERTAIN.
Đóng functional development không tự cấp phép thao tác hardware mới. Ground90°,
full-system fault/safety acceptance chưa được suy ra. Obstacle vật lý và IWDG còn
deferred; không operational obstacle protection. Bước tới là HAND theo thiết kế
đã duyệt, không thêm launcher hay campaign chẩn đoán VOICE.

PC source checkpoint: `134f40160a62e3c3c7674f61071c15541fbca858`. Evidence/docs checkpoint follows this source
commit on local develop; no push. HAND preparation is separate from firmware implementation.
