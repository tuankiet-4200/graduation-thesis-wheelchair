# Android1.2 ASR/local recovery update

Current candidate is Android-only: bounded short-context inference with measured
on-device thread selection; explicit Recover speech after worker drain and new
central off/no-authority proof. No communication/motion deadline change. See
[findings, measurements and install command](../../../docs/testing/M11_ANDROID_ASR_RECOVERY_VI.md).
The deployed M11 Bridge/STM32 and Hand remain unchanged. Previous1.1 APK/artifacts,
logs and their source snapshot are retained. Details below describe the1.1 baseline
where superseded (beam5/default context and permanently blocked local failure).

---

# Wheelchair Control — M11 software candidate

Native Kotlin foreground application, arm64-v8a, Android 8/API26 or newer (target35).
Offline whisper.cpp v1.8.2 (`4979e04f5dcaccb36057e059bbaed8a2f5288315`), bundled tiny.en.
No Android SpeechRecognizer/cloud/server/account. English whole-utterance grammar is
shared with PC. No Confirm button or Manual/Auto selector.

## Build and evidence

From the primary project worktree:

```bash
bash tools/voice/android/build_local.sh
```

Required installed tools: JDK21 (Java/Kotlin bytecode17), Gradle8.9, AGP8.7.3,
Kotlin2.0.21, Android platform35/build-tools35.0.0, NDK28.0.13004108, CMake3.22.1.
The task installed these under `.m11-deps`; SDK/cache/model are generated local
payloads, not source. `build_local.sh` verifies the exact model SHA and Whisper
revision, copies assets and builds the optimized locally signed release APK.
The local debug signing key is for installation/testing, not a public release key.
Host tests run `DeviceControllerTest` against fake transport; they do not prove
AudioRecord, ARM performance, phone Wi-Fi or motor safety on hardware.

## Operation

Install the APK referenced by `docs/testing/evidence/M11/software_20261222_01/candidate_manifest.json`.
Close PC Voice before opening Android. VM disconnected initially; join
`wheelchair-b-lite` manually in Android Wi-Fi settings, remain connected without
Internet, return to the app. No SSID scanning/location permission is needed.
Connection/mode/state remain UNKNOWN/STALE until a genuine central query succeeds.

Release deadman, Hand Neutral, wheels stationary. Select VOICE and wait for actual
central confirmation. Press red STOP and require STOPPED/IDLE before motor-power
admission. Start Listening explicitly, grant microphone permission. Wait for READY.
A fresh complete movement phrase executes automatically through ARM/START; Stop
is restrictive. A movement spoken during ACTIVE stops/discards it; it is not queued.
Stop Listening ceases capture and relinquishes owned authority. Software mode buttons
stop listening first, require fresh stationary/output-off/no-authority proof, and
never use cached optimistic mode. After a mode change, only new speech may execute.

Switching to HAND does not run a STOP poll. Actual HAND-mode ARM refusal alone enters
MODE_WAIT. Genuine faults/uncertainty preserve BLOCKED and require VM OFF review;
mode changes cannot clear that latch. No previous command or token is replayed.
The red STOP remains fixed below a scrollable content area on small screens.
Software STOP needs network communication and does not replace the physical cutoff.

## Execution ownership and deadlines

One scheduled UDP owner, independent AudioRecord capture/VAD and inference workers.
Network callbacks select Wi-Fi; each UDP socket is bound to that Network **before**
connect, so mobile/default-route Internet fallback cannot silently redirect control.
This uses [Android Network.bindSocket](https://developer.android.com/reference/android/net/Network).
Internet permission is used for LAN UDP; no Internet service is contacted. Future
target-SDK changes must review [Android local network protection](https://developer.android.com/privacy-and-security/local-network-permission).

KEEP50ms; RPC150ms; feedback silence148ms; feedback age300ms/clock ratio1.01;
ARM500ms, relative source bound5000ms. All central/Bridge deadlines remain unchanged.
Status QUERY500ms is separate and cannot renew motion health. Actual ARM and START
responses, token/epoch/report progression and stationary admission remain mandatory.
A single Bridge Voice context rejects a competing PC/Android ARM. A global explicit
STOP is still restrictive even across sources; no claim that multiple active clients
are supported. Do not run both applications for practical operation.

Startup16kHz/20ms frames, warmup69 frames, full20-frame calibration, max120 frames;
DC/saturation/stabilization guards; robust median noise floor, bounded threshold,
200ms endpoint, max2s complete clip, at least3 voiced frames. Incomplete capped clips
cannot actuate. Inference4 threads, native abort generation and2s deadline plus
independent owner watchdog; result older than2s discarded. Model loads once/caches.
Capture remains available while ACTIVE, including short spoken Stop; red STOP is
independent of inference. Android device speed and short-STOP recognition remain
pending actual phone validation. No statistical recognition reliability claimed.

onPause/onStop, network loss, microphone failure or ASR worker failure stop listening
and cease renewal; best-effort STOP only if authority may be owned (or explicit red
STOP). Network/foreground return never resumes listening or motion automatically.
Android process kill cannot guarantee a final UDP packet; existing source/feedback
expiry is the independent stopping path and is retained. App requires foreground;
no background microphone service. System Wi-Fi low-latency lock is requested while
foreground; OEM power behavior still needs phone validation.

Events (TX/RX, central status, transcript, origin, terminal/failure) are stored in
`Android/data/org.thesis.voice/files/sessions/<utc-ms>/events.jsonl`. No PCM recording
by default. ADB/file-manager export is operator-only; no phone has been accessed here.

See the [M11 operator and deployment review](../../../docs/testing/M11_ANDROID_AUTO_VOICE_VI.md).

Android1.3 keeps capture/listening after normal STOPPED/COMPLETED/RUN_LIMIT, but
requires a new actual off/stationary query before any fresh ARM. It never replays
speech. Mode buttons serialize behind one pending query and show missing released
Hand proof; actual central FAULT stays latched. STOP retires old query routing;
red STOP does not require restarting the microphone after a normal STOP ACK.
See `docs/testing/M11_ANDROID13_CLOSEOUT_VI.md` and the final Android/PWM runbook.
Hand must remain powered for the currently observed SoftAP availability condition.
