#!/usr/bin/env bash
set -euo pipefail
# Explicit external dependency path; never vendor whisper.cpp in this repository.
voice_dep_dir="${1:?Usage: bash scripts/setup_whisper.sh /absolute/external/whisper.cpp}"
voice_repo_dir="$(cd "$(dirname "$0")/../../.." && pwd)"
voice_dep_dir="$(realpath -m "$voice_dep_dir")"
case "$voice_dep_dir/" in "$voice_repo_dir/"*) echo 'Choose a dependency directory outside the thesis repository' >&2; exit 2;; esac
voice_revision=4979e04f5dcaccb36057e059bbaed8a2f5288315
if [[ ! -d "$voice_dep_dir" ]]; then
    git clone --depth 1 --branch v1.8.2 https://github.com/ggml-org/whisper.cpp.git "$voice_dep_dir"
fi
[[ "$(git -C "$voice_dep_dir" rev-parse HEAD)" == "$voice_revision" ]] || { echo 'Wrong dependency revision' >&2; exit 2; }
[[ -z "$(git -C "$voice_dep_dir" status --porcelain --untracked-files=no)" ]] || { echo 'Dependency source has local edits' >&2; exit 2; }
cmake -S "$voice_dep_dir" -B "$voice_dep_dir/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DWHISPER_BUILD_TESTS=OFF -DWHISPER_CURL=OFF -DGGML_NATIVE=OFF -DGGML_CCACHE=OFF
cmake --build "$voice_dep_dir/build" --target whisper-cli -j 4
if [[ ! -f "$voice_dep_dir/models/ggml-tiny.en.bin" ]]; then
    (cd "$voice_dep_dir" && bash models/download-ggml-model.sh tiny.en)
fi
printf '%s  %s\n' 921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f \
    "$voice_dep_dir/models/ggml-tiny.en.bin" | sha256sum --check
