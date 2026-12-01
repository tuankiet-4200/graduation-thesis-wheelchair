# Đánh giá kỹ thuật — English voice

Tra cứu nguồn chính thức ngày 16/11/2026. Master upstream có thể thay đổi;
implementation và API đã đối chiếu trực tiếp với v1.8.2,
`4979e04f5dcaccb36057e059bbaed8a2f5288315`.

| Lựa chọn | Offline / tài nguyên | Chất lượng và độ trễ | Triển khai |
|---|---|---|---|
| whisper.cpp tiny.en | CPU, ~75 MiB model; upstream ước tính ~273 MB memory | Điểm khởi đầu nhẹ; cần đo lỗi với câu ngắn và giọng người dùng | C/C++, CMake; MIT |
| whisper.cpp base.en | CPU, ~142 MiB model; upstream ước tính ~388 MB memory | Có thể cải thiện nhận dạng, tăng chi phí tính toán; không bảo đảm đúng mọi câu | Cùng adapter, đổi model path |
| Python → whisper-cli | Offline, Python standard library + binary/model | Mỗi utterance load model; latency gồm spawn/load/decode | Dễ tái hiện lỗi bằng đúng argv; timeout và kill process rõ ràng |
| Python native binding | Offline; giữ context có thể giảm load time | Cần đo trước khi tối ưu | Thêm dependency/ABI/wheel; chưa cần cho prototype |
| Android Java/Kotlin → JNI | Offline, AudioRecord PCM → float32 | SoC, nhiệt độ, thread count và ABI ảnh hưởng lớn | Cần JDK, Gradle, SDK, NDK, CMake; UI worker riêng |
| Cloud tùy chọn | Cần mạng, tài khoản, upload audio; không offline | Có thêm network delay/failure; không coi transcript là quyền chuyển động | Chưa tích hợp, không có API key hay dịch vụ trả phí |

Kích thước và memory là số upstream, không phải RSS đo trên Redmi.
Nguồn: [whisper.cpp README tại revision dùng](https://github.com/ggml-org/whisper.cpp/blob/4979e04f5dcaccb36057e059bbaed8a2f5288315/README.md),
[model English và checksum](https://github.com/ggml-org/whisper.cpp/blob/4979e04f5dcaccb36057e059bbaed8a2f5288315/models/README.md).

Trước phép đo, ước lượng lập kế hoạch là vài giây/utterance trên PC CPU và
vài giây đến hàng chục giây trên điện thoại, tùy SoC và model; không phải cam kết
realtime. Kết quả thực đo riêng ở [REPORT.md](REPORT.md). Không dùng tỷ lệ lỗi
của giọng tổng hợp để kết luận giọng người dùng. Model `.en` và `language=en`
được chọn rõ; không bật translate/detect-language, không ép grammar decoder
để biến tiếng ồn thành một câu lệnh có sẵn.

## Android chính thức và lựa chọn prototype

[Ví dụ Kotlin](https://github.com/ggml-org/whisper.cpp/tree/master/examples/whisper.android)
dùng app + lib JNI, assets model và AudioRecord; cấu hình được kiểm tra là
compileSdk 34, minSdk 26, AGP 8.1.1, Kotlin 1.9.0, NDK 25.2.9519653.
[Ví dụ Java](https://github.com/ggml-org/whisper.cpp/tree/master/examples/whisper.android.java)
có cấu hình cũ hơn (compile/target 31, min 21). Cả hai tham chiếu mã nguồn
whisper.cpp ở bên ngoài thư mục app; không thể chỉ chép thư mục Android là đủ.

Prototype này chọn Java Activity thuần và JNI nhỏ, không Compose/AndroidX;
CMake add_subdirectory trỏ checkout ngoài repo. Cấu hình dự kiến: AGP 8.7.3,
Gradle 8.9, JDK 17, SDK 35, minSdk 26, NDK r28, arm64-v8a baseline.
[Tương thích AGP 8.7](https://developer.android.com/build/releases/agp-8-7-0-release-notes).
Chọn toolchain mới hơn ví dụ để hỗ trợ căn chỉnh native 16 KB; vẫn phải
kiểm ELF/APK và thử thiết bị, không suy ra tương thích từ build flags.
[Hướng dẫn Android page sizes](https://developer.android.com/guide/practices/page-sizes).

Audio: PCM16 mono 16 kHz; Android AudioRecord cần quyền RECORD_AUDIO lúc chạy.
Nếu format không được hỗ trợ hoặc quyền bị từ chối, hiển thị lỗi, hủy pending,
không tự chạy lại sau cấp quyền. Không ghi nền. [AudioRecord API](https://developer.android.com/reference/android/media/AudioRecord).

## Cloud và license

Một fallback chi phí thấp để cân nhắc sau: `gpt-4o-mini-transcribe`, bảng giá
hiện tra cứu khoảng USD 0.003/phút (~0.18/giờ audio), chưa tính network/tax.
Không gọi dịch vụ này trong task; nếu được duyệt về sau vẫn giữ parser và
confirmation cục bộ, timeout, không tự retry lệnh. [Giá chính thức](https://developers.openai.com/api/docs/pricing).

whisper.cpp và model Whisper có MIT license; giữ notice khi phân phối.
[License Whisper](https://github.com/openai/whisper/blob/main/LICENSE).
Python chỉ cần stdlib; arecord là tiện ích hệ thống ALSA. Script smoke tùy chọn
dùng libespeak-ng cài trong máy, không bundle vào ứng dụng; thư viện có GPLv3+.
[eSpeak NG API/license](https://github.com/espeak-ng/espeak-ng/blob/master/src/include/espeak-ng/speak_lib.h).
Android SDK/NDK và Gradle được cài ngoài repo theo license tương ứng.
