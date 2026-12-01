#!/usr/bin/env bash
set -euo pipefail
voice_root="$(cd "$(dirname "$0")/.." && pwd)"
voice_java_bin="${VOICE_JAVA_BIN:-/usr/bin}"
voice_classes="$(mktemp -d /tmp/voice-java-test.XXXXXX)"
trap 'rm -rf "$voice_classes"' EXIT
"$voice_java_bin/javac" --release 17 -d "$voice_classes" \
    "$voice_root/android/app/src/main/java/org/thesis/voice/VoiceCore.java" \
    "$voice_root/android/app/src/main/java/org/thesis/voice/NativeWhisper.java" \
    "$voice_root/android/host-tests/CoreTest.java"
"$voice_java_bin/java" -cp "$voice_classes" CoreTest "$voice_root/shared"
