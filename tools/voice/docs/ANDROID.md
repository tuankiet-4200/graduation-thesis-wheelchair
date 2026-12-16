# Android prototype — chưa xác minh APK/thiết bị

Đã có source Java UI, AudioRecord push-to-talk, JNI English whisper.cpp,
schema/parser/confirmation/mock. Không có INTERNET/Bluetooth permission hoặc
code gửi ESP32. Shared grammar được đưa vào assets bằng Gradle sourceSets.

Chỉ **Java core và JNI Linux host** được kiểm thử trong phiên này. Không có
Android SDK/NDK/Gradle/adb ở các vị trí/PATH đã kiểm; chưa build APK, chưa cài
Redmi. JDK 21 của CubeIDE chỉ dùng cho host tests. Không suy ra Android PASS.

## Toolchain tái lập

Chọn AGP 8.7.3, Gradle 8.9, JDK 17, SDK platform/build-tools 35,
NDK `28.0.13004108`, CMake `3.22.1`; app minSdk 26, ABI `arm64-v8a` baseline.
Đây là cấu hình prototype, không phải kết luận SoC/ABI Redmi. Cần xác nhận
model máy, Android version, ABI và page size trước cài thử.

1. Cài JDK 17 và Android Studio hoặc Android command-line tools từ nguồn chính thức.
2. Dùng SDK Manager cài các package sau, đọc/chấp nhận license nếu cần:

```bash
sdkmanager 'platforms;android-35' 'build-tools;35.0.0' \
  'ndk;28.0.13004108' 'cmake;3.22.1' 'platform-tools'
```

3. Cài Gradle **8.9** từ [distribution chính thức](https://services.gradle.org/distributions/gradle-8.9-bin.zip),
   đối chiếu [SHA256](https://services.gradle.org/distributions/gradle-8.9-bin.zip.sha256),
   thêm thư mục `gradle-8.9/bin` vào PATH. Repo không bundle Gradle wrapper/JAR;
   không dùng ngẫu nhiên Gradle hệ thống khác version. Android Studio phải dùng
   đúng local Gradle 8.9 và JDK 17.
4. Chuẩn bị dependency/model bằng `setup_whisper.sh` trong README. Đặt
   `ANDROID_HOME` tới SDK thật và `JAVA_HOME` tới JDK 17. Không sửa firmware.

Chạy từ root repository:

```bash
export VOICE_WHISPER=/tmp/voice-whisper-deps/whisper.cpp
mkdir -p tools/voice/android/app/src/main/assets/models
cp "$VOICE_WHISPER/models/ggml-tiny.en.bin" \
  tools/voice/android/app/src/main/assets/models/ggml-tiny.en.bin
gradle -p tools/voice/android --no-daemon \
  -PwhisperDir="$VOICE_WHISPER" :app:assembleDebug :app:lintDebug
```

Model `.bin` bị gitignore; kiểm checksum như setup script. CMake từ chối
dependency revision khác `4979e04f5dcaccb36057e059bbaed8a2f5288315`.
APK dự kiến: `tools/voice/android/app/build/outputs/apk/debug/app-debug.apk`.
Lần đầu build cần mạng tải plugin; inference trên điện thoại không cần mạng.
Build release để đo latency; Debug không đại diện hiệu năng triển khai.
Đây là prototype sideload, không chuẩn bị Google Play release/signing.

Model được copy assets → app-private files ở worker trong lần dùng đầu của
Activity. Mỗi inference tạo context riêng; có thêm model load time nhưng
ownership rõ ràng. Khi tối ưu về sau phải giữ cancellation/generation gate.

## Kiểm tra thủ công trên Redmi (chưa thực hiện)

Các lệnh cài bên dưới thay đổi điện thoại; chỉ người dùng chạy khi muốn cài
prototype. Không thực hiện trong phiên Codex này.

```bash
adb shell getprop ro.product.model
adb shell getprop ro.soc.model
adb shell getprop ro.product.cpu.abilist
adb shell getprop ro.build.version.release
adb shell getconf PAGE_SIZE
adb install -r tools/voice/android/app/build/outputs/apk/debug/app-debug.apk
```

- Mở Voice Mock. Từ chối quyền mic: thấy lỗi/hướng dẫn, không tự thu lại.
  Cấp quyền rồi **nhấn giữ lại** để ghi; thả để inference, tối đa 8s.
- Nói `Forward.`; kiểm transcript và `continuous=true`,
  nhấn Confirm trong 10s; chỉ thấy `MOCK_ONLY`.
- Confirm chỉ khả dụng khi có pending. Đợi >=10s phải TIMED_OUT; nhấn lại
  không sinh lệnh. Cancel và câu mới phải vô hiệu pending cũ.
- Nhấn STOP trong capture, inference và pending: chỉ STOP local; kết quả
  ASR cũ không được khôi phục movement. UI không chờ inference để nhận STOP.
- Home, khóa màn hình, xoay màn hình hoặc hủy touch phải bỏ phiên cũ;
  trở lại không tự xác nhận/khởi động thu âm. Worker bị abort/loại kết quả.
- Thử thiếu model, audio quá ngắn, silence, mic bận, câu sai, phủ định, câu ghép.
  Tất cả phải không sinh movement mock.
- Chạy airplane mode; kiểm transcript offline. Ghi latency/RSS/nhiệt sau
  nhiều lượt; không xác nhận khả năng realtime từ một lượt.

Native abort kiểm generation và deadline trong inference. Model loading là
call đồng bộ ở worker, không có hard preemption tại mọi điểm; UI bỏ kết quả
ngay nhưng CPU có thể cần thêm thời gian thoát. Không queue utterance mới khi
worker cũ còn chạy. App background/rotation không giữ pending để phục hồi.

## Host Java/JNI verification

```bash
VOICE_JAVA_BIN=/path/to/jdk/bin bash tools/voice/scripts/test_java.sh
JAVA_HOME=/path/to/jdk cmake -S tools/voice/android/app/src/main/cpp \
  -B /tmp/voice-whisper-deps/jni-build -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DWHISPER_DIR=/tmp/voice-whisper-deps/whisper.cpp
cmake --build /tmp/voice-whisper-deps/jni-build --target voice_whisper -j 4
```

`android/host-tests/NativeTest.java` dùng WAV Forward synthetic `00.wav`, gọi JNI thật,
kiểm transcript/parse và stale request, silence, length, cancellation.
Không dùng Android stubs để tuyên bố Activity/AudioRecord build PASS.

Nguồn: [ví dụ Kotlin](https://github.com/ggml-org/whisper.cpp/tree/master/examples/whisper.android),
[ví dụ Java](https://github.com/ggml-org/whisper.cpp/tree/master/examples/whisper.android.java),
[AGP compatibility](https://developer.android.com/build/releases/agp-8-7-0-release-notes),
[16 KB native alignment và cách kiểm ELF/APK](https://developer.android.com/guide/practices/page-sizes).

V2–V3 chỉ đồng bộ tối thiểu Java command schema, grammar và host tests.
Forward/Backward cần `continuous=true`, turn cần `angle_deg=90`, STOP không
tham số. Không thêm tính năng Android; APK/AudioRecord/device vẫn NOT VERIFIED.
