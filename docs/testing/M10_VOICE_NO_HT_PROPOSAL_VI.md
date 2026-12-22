# Giảm batching: ưu tiên override HT trên host, chưa cần build Bridge

22/12/2026 — **SOFTWARE/MOCK-VERIFIED; PENDING OPERATOR REVIEW.** Không đổi firmware,
profile NetworkManager hay association thực tế trong task này. Không build/flash,
reset board, microphone, ARM/START/STOP hardware hoặc powered test.

## 1. Các bản sửa VOICE vẫn có

Đã rehash consolidated deployment acceptance, candidate/rollback artifacts và
source-map của build. Bridge đang accepted816880B SHA256
`9885f88142926d362188123d69a996db16786d651da1ef976a00ef0eb688efb7`;
acceptance vẫn là write verification +approved ROM MD5 +partial exact readback,
**không đổi thành full SHA256 device readback**.

| Bản sửa | Trạng thái source/config hiện tại |
|---|---|
| safe_stop giữ terminal feedback | app_b_lite gọi `vbl_restrict`, giữ một ending query không renew authority; repeated restriction không xóa terminal route đang chờ. |
| UDP socket khi UART soft recovery | `vbl_central_available(false)` revoke/block authority, listener vẫn dùng `!bridge.fault`, generation1; hard fault vẫn đóng. |
| Wi-Fi powersave | Bridge init kiểm ESP_OK của `WIFI_PS_NONE`; compiled SDK config không đổi. PC normal launcher vẫn kiểm profile disabled và runtime off trên interface route thực tế. |
| PC MODE_WAIT | Chỉ correlated ARM-only WRONG_MODE/HAND, chưa START/authority; bỏ pending/token/context, không poll STOP. Fresh speech/confirmation rồi actual VOICE ARM trước START. |
| PC feedback | Session/source/request/token/epoch, age300ms, report progression và148ms silence giữ nguyên; timeout/ambiguous START vẫn BLOCKED/STOP, không auto restart. |

CONFIG_B_LITE_VOICE=y, ICR_LITE/HAND_RF_TWO_STAGE/HAND_MODE_TRIPLE_CLICK và VPD đều
enabled trong compiled config/command. Các source chính khớp manifest của artifact.
Không dùng sự hiện diện của code để tuyên bố mọi nhánh đã được hardware kiểm lại.
PC source đang dùng MODE_WAIT đã accepted, chỉ có dirty diagnostic label phân biệt
ARM chưa ACK với START chưa gửi; DeviceSession/UDPClient không đổi so checkpoint
MODE_WAIT `cc171ab2`. Không thay PC runtime trong task này.

## 2. So với hai session thành công

| Session | Actual START accepted | Outcomes | Feedback accepted / reject |
|---|---:|---|---:|
| W4g3kf | 10 | 6STOPPED,3COMPLETED,1LIMIT | 570 /0 |
| dR885P | 9 | 5STOPPED,3COMPLETED,1LIMIT | 479 /0 |

W4g3kf final exit2 là intentional HAND-mode refusal, không ACTIVE silence. dR885P
exit0,3HAND ARM refusals và2fresh MODE_WAIT recoveries. Hai normal logs không có
pcap/all STATUS receive timestamps, nên **không biết max interarrival của chúng**.
Không dùng max accepted source-age hoặc first-KEEP RTT làm max feedback gap.

Bridge trước2a6da194/816864 và hiện tại9885f881/816880 giữ nguyên byte/hash ở
voice_b_lite, UDP listener/protocol, ESP-NOW networking và SDK config. app_b_lite
chỉ đổi RF metadata projection cho calibration (RUNNING/OUTPUT_OFF). Những fixes
ở mục1 không bị rollback; SDK config SHA `ae8b76ed…0628b1` byte-identical.
Successful sessions không chứng minh link HT luôn ổn: OaBNA3 đã có feedback failure
trên build cũ. Dataset mới chứng minh generic-path batching ngay VM-OFF, không cần
motor hoặc Whisper để tạo gap; chưa định danh AP/air/host-driver cụ thể.

Baseline đã giữ:295q liên tục, host max215,349ms,10/294gaps≥148ms,105/294gaps≤5µs,
53cụm cùng timestamp; Bridge/UART max42ms. Không thu lại baseline.

## 3. Host-only có đường hỗ trợ thực tế

Host hiện tại: PCI14c3:7961, **mt7921e → mac80211**, kernel7.0.0-48;
NetworkManager1.54.3, wpa_supplicant2.11, iw6.17. System Python có Gio/GLib.

- Installed driver parameters chỉ có disable_aspm (mt7921e), disable_clc
  (mt7921_common); không có `11n_disable` kiểu driver Intel.
- Installed NM manpage: `band=bg` chỉ chọn2,4GHz; `channel-width` chỉ dành cho
  host AP mode. Không có NM `htmode`/`disable_ht` profile property. Không bịa các
  option này. Rate-mask TX hoặc `iw tidconf` help không chứng minh tắt receive HT.
- Installed supplicant example và binary có **disable_ht=1**. Đối chiếu exact
  upstream tag hostap_2_11: Network.Properties setter chấp nhận partial dictionary,
  gọi wpa_config_set; driver_nl80211 chuyển disable_ht thành
  `NL80211_ATTR_DISABLE_HT`. Installed kernel header định nghĩa flag này tắt HT
  khi association, hỗ trợ ở mac80211. Đây là negotiation-level override, không chỉ
  hạn chế bitrate TX. BSS vẫn quảng bá HT nhưng client sẽ yêu cầu association non-HT.
- D-Bus API: [Network Properties và Reassociate](https://w1.fi/wpa_supplicant/devel/dbus.html).
  Exact2.11 source URLs/hash nằm trong upstream_sources.json; local binary/docs/
  kernel header hashes và version receipts nằm trong host_support.json.

**Phân biệt:** configuration path được hỗ trợ; setter/association trên host thật
**chưa chạy**. User D-Bus bị policy từ chối, sudo -n cần interactive authentication.
Không coi điều đó là driver không hỗ trợ; cũng không gọi override đã có hiệu lực.

Đã chuẩn bị `tools/voice/scripts/host_no_ht.py`: chỉ ghi **một** thuộc tính
disable_ht vào **current** supplicant network đúng SSID; một Reassociate có Enter
cho phép, chờ transition ra completed rồi quay lại completed, readback override.
Không SaveConfig, sửa NM profile, đổi module parameters, restart NM/supplicant,
driver reload, tạo network mới hoặc thao tác board. Receipt giữ prior effective
value và owner/object identity. Restore chỉ cùng object; object bị NM thay thì
dừng, không ghi nhầm network khác. Value0 có cùng semantics với default unset.
Nếu setter/association lỗi, giữ receipt để restore; không tự retry.

Hiệu lực radio vẫn cần đọc negotiated link/association sau apply: rate không có
MCS và ≤54Mbps phù hợp legacy, nhưng **một rate sample thấp riêng lẻ không đủ
chứng minh HT disabled**. Chỉ khi override readback1, fresh association đã qua và
kernel reporting không mâu thuẫn mới dùng capture làm candidate; nếu xuất hiện MCS,
override bị mất hoặc NM thay object thì dừng trước ARM. Chưa thấy driver bị từ chối
không có nghĩa hiệu quả giảm batching đã được chứng minh.

## 4. Một lượt comparative VM-OFF, để review trước khi chạy

1. VM rời vật lý, Voice/console/debugger đóng, Hand thả/Neutral; source central
   VOICE/output-off như admission hiện có. Apply host override và ghi link/profile/
   runtime powersave bằng các kiểm hiện có. Việc reconnect chỉ diễn ra ở VM-OFF.
2. Tái dùng `run_voice_vmoff_boundary_once.py`, **không sửa helper đã tạo baseline**;
   cấp session mới `voice_vmoff_no_ht_20261222_01` qua main(session=...). Một ARM→STOP,
   không START/KEEP/mic/MODE, tối đa20s, pcap8765/8766 và hai RAM snapshots cũ.
3. Restore host disable_ht về prior effective value và một reassociation, kể cả
   measurement ABORT. Không auto-retry ARM/STOP hoặc measurement. Giữ nguyên captures.
4. So với baseline bằng `compare_packets.py`: max/p95/median gap, gaps≥148ms/min,
   near-zero pair fraction, số cụm cùng timestamp, Bridge/UART progression. Require
   complete capture, zero kernel drops, genuine contiguous q, unchanged START,
   output-off ending và ARM/STOP actual ACK. Cùng nơi/khoảng cách/VM-OFF, Hand idle,
   duration tương đương. Không chỉ so packet loss hoặc gọi một lượt sạch là hết lỗi.

**Điều kiện thật đang thiếu:** observer OBS1 chỉ được dùng một lần mỗi Bridge boot;
baseline đã dùng slot đó. Không được chạy lại trên cùng boot, không auto reset hoặc
re-arm. Muốn comparative đúng path cần một slot từ **lần bật nguồn thông thường
tiếp theo**, hoặc một Bridge-only restart được operator duyệt riêng, VM rời.
Không thay firmware để bỏ guard này. Source/mode readiness sau boot vẫn phải kiểm.
Đây là giới hạn instrumentation hiện có, không tạo thêm idle campaign để thăm dò.

Các lệnh dưới đây là **đã chuẩn bị để review**, chưa yêu cầu operator chạy ngay;
phải có slot mới và duyệt thao tác association/boot trước. cwd cho mọi lệnh:

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair/.integration-worktrees/develop_20261217_01
```

Apply host-only (cần đang nối wheelchair-b-lite, chưa mở Voice):

```bash
mkdir -p docs/testing/evidence/M10_HAND_FINAL/voice_no_ht_host_once_20261222_01
sudo /usr/bin/python3 -B tools/voice/scripts/host_no_ht.py apply --interface wlo1 --receipt docs/testing/evidence/M10_HAND_FINAL/voice_no_ht_host_once_20261222_01/override.json
```

Sau apply, chưa phải motor admission. Dừng nếu readback/link/readiness không đạt.
Khi operator đã kiểm link và slot sẵn, command đo tái dùng nguyên entry point:

```bash
PYTHONPATH=tools /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u -c 'import run_voice_vmoff_boundary_once as x; raise SystemExit(x.main(session=x.SESSION.with_name("voice_vmoff_no_ht_20261222_01")))'
```

Restore (thao tác cleanup riêng, không replay phase):

```bash
sudo /usr/bin/python3 -B tools/voice/scripts/host_no_ht.py restore --receipt docs/testing/evidence/M10_HAND_FINAL/voice_no_ht_host_once_20261222_01/override.json
```

Không chạy các lệnh trong task chuẩn bị này. Chỉ chuẩn bị host helper/mocks,
file-only calculator và proposal; không có application firmware change.

## 5. Bridge fallback nếu host experiment thực sự không dùng được

Chưa cần sửa Bridge khi host path chưa được thử. Nếu có concrete host rejection
hoặc NM liên tục thay override/object, thay đổi Bridge hẹp nhất để review là thêm
đúng một checked API sau AP config và trước esp_wifi_start trong rl_init:

```c
if(e==ESP_OK)e=esp_wifi_set_protocol(WIFI_IF_AP,
                                  WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G);
```

Chỉ nhánh CONFIG_B_LITE_VOICE, không WIFI_IF_STA, không đổi channel6/APSTA/peer/
UART/buffers/priorities/timeouts. ESP-IDF5.4.1 header hỗ trợ đúng signature/bitmap;
return lỗi đi qua init fail-closed sẵn có. Loại HT negotiation ở AP sẽ loại HT
aggregation trên PC link; không đổi chính sách ESPNOW STA. Không dùng thêm nhiều
knobs cùng lúc. Đây là fallback source proposal **chưa áp dụng**, không build/flash.
Trước một build được duyệt sau này cần targeted Wi-Fi-init test đúng AP bitmap,
failure branch, unchanged STA/peer/channel, terminal/recovery regression; không
cần general campaign. Rollback artifacts và tất cả historical verdict giữ nguyên.

## Kiểm tra chuẩn bị

10focused host-helper/comparison tests và24MODE_WAIT/retained-feedback/network
regressions PASS; real Gio variant serialization kiểm offline, không bus connection.
No native/firmware rebuild hoặc cached native execution mới được gọi là target
verification. Không có kết quả latency mới; intermittent ACTIVE issue vẫn OPEN.
