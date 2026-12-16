"""Optional synthetic smoke fixtures via system libespeak-ng; never a human benchmark.

Usage: python3 scripts/synthetic_audio.py OUTPUT_DIR
Uses retrieval callback only: no microphone or speaker access.
"""
from array import array
import argparse
import ctypes
import ctypes.util
import json
from pathlib import Path
import sys
import wave

root = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("output", type=Path)
p.add_argument("--voice", default="en-us", choices=("en-us", "en"))
p.add_argument("--rate", type=int, default=145, help="synthetic words/minute, 80..450")
args = p.parse_args()
if not 80 <= args.rate <= 450:
    p.error("rate must be 80..450")
output = args.output
output.mkdir(parents=True, exist_ok=True)
library = ctypes.util.find_library("espeak-ng")
if not library:
    raise SystemExit("Optional dependency libespeak-ng is missing")
lib = ctypes.CDLL(library)
lib.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
lib.espeak_Initialize.restype = ctypes.c_int
rate = lib.espeak_Initialize(2, 0, None, 0)  # AUDIO_OUTPUT_SYNCHRONOUS
if rate <= 0:
    raise SystemExit("eSpeak initialization failed")
lib.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
if lib.espeak_SetVoiceByName(args.voice.encode("ascii")) != 0:
    raise SystemExit("requested eSpeak English voice unavailable")
lib.espeak_SetParameter(1, args.rate, 0)  # words/minute
callback_type = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.c_void_p)
chunks = []


@callback_type
def callback(samples, count, events):
    if samples and count:
        chunks.extend(samples[:count])
    return 0


lib.espeak_SetSynthCallback.argtypes = [callback_type]
lib.espeak_SetSynthCallback(callback)
lib.espeak_Synth.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_uint, ctypes.c_int,
                            ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
for line in (root / "shared/smoke.jsonl").read_text().splitlines():
    row = json.loads(line)
    chunks.clear()
    text = row["text"].encode("utf-8")
    if lib.espeak_Synth(text, len(text) + 1, 0, 1, 0, 1, None, None) != 0:
        raise SystemExit("eSpeak synthesis failed")
    # Linear resampling is sufficient for smoke fixtures, not a production converter.
    pcm = [0] * 4000
    for j in range(int(len(chunks) * 16000 / rate)):
        position = j * rate / 16000
        k, fraction = int(position), position - int(position)
        pcm.append(round(chunks[k] * (1 - fraction) + chunks[min(k + 1, len(chunks) - 1)] * fraction))
    pcm.extend([0] * 4000)
    values = array("h", pcm)
    if sys.byteorder != "little":
        values.byteswap()
    with wave.open(str(output / (row["id"] + ".wav")), "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(values.tobytes())
print(f"Synthetic {args.voice} {args.rate} words/min fixtures in {output}; source sample rate {rate}")
