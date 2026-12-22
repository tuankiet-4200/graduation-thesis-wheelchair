#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT"
export JAVA_HOME="${JAVA_HOME:-/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.jre.linux64_3.4.300.202604201452/jre}"
export PATH="$JAVA_HOME/bin:$PATH"
export GRADLE_USER_HOME="$ROOT/.m11-deps/gradle-cache"
WHISPER_DIR="${WHISPER_DIR:-/home/kietnt/Projects/voice-whisper-deps/whisper.cpp}"
[[ "$(git -C "$WHISPER_DIR" rev-parse HEAD)" == 4979e04f5dcaccb36057e059bbaed8a2f5288315 ]]
python3 - "$ROOT" "$WHISPER_DIR" <<'PY'
import hashlib,shutil,sys
from pathlib import Path
r,w=map(Path,sys.argv[1:]);model=w/'models/ggml-tiny.en.bin';expected='921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f'
assert hashlib.sha256(model.read_bytes()).hexdigest()==expected,'Pinned offline model differs'
a=r/'.m11-deps/app-assets';(a/'models').mkdir(parents=True,exist_ok=True)
shutil.copyfile(model,a/'models/ggml-tiny.en.bin');(a/'model.sha256').write_text(expected+'\n')
(r/'tools/voice/android/local.properties').write_text('sdk.dir='+str(r/'.m11-deps/android-sdk')+'\n')
PY
if [[ ! -f .m11-deps/debug.keystore ]]; then
 keytool -genkeypair -keystore .m11-deps/debug.keystore -alias androiddebugkey -storepass android -keypass android -dname 'CN=Wheelchair Thesis Debug,O=Local,C=VN' -keyalg RSA -keysize 2048 -validity 3650
fi
exec .m11-deps/gradle-8.9/bin/gradle -p tools/voice/android "-PwhisperDir=$WHISPER_DIR" --no-daemon --max-workers=1 :app:testDebugUnitTest :app:assembleRelease
