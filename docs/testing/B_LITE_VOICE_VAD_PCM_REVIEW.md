**Reproduced startup failure resolved in candidate PC code15December:**
actual startup_only_bb4jgwyd PCM proved saturation/large DC in the first400ms.
Bounded1–2s stability qualification now precedes original400ms calibration.
[Implementation,105 no-network tests and next offline app command](B_LITE_VOICE_VAD_STARTUP_FIX.md).
Previous no-reproduction conclusion and20-frame diagnostic command below are
historical; preserve them, do not rerun that diagnostic with the new startup state.
Actual microphone success/settling time remains unverified after this fix.

# VAD startup PCM review —15 December2026

**No calibration behavior change justified yet: both supplied WAV files PASS the
unchanged production Segmenter.** Preserve failed `home_mic_svr6X2` and all earlier
Voice attempts. No microphone/UDP/board operation or production edit by Codex.
Volume remains operator-reported27%; no mixer adjustment is proposed.

Retained evidence:
`docs/testing/evidence/B_LITE/M9_2_VOICE/vad_pcm_calibration_20261215_01/`.
Both original `/tmp/voice-audio-check-Y0WBP2/` WAVs are untouched and copied there.
Conditions are operator-reported PipeWire1.6.2/ALC256/internal/default via PipeWire,
not independently observed device settings. WAVs were recorded separately after
the failed app attempt; their samples cannot stand in for its missing startup PCM.

| File | Bytes | SHA256 |
|---|---:|---|
| silence.wav |160044|23da1027de0931d7d17b494c0d3a741e3facbb36d255f650fd18282b5072d11c|
| speech.wav |160044|9687d89124f181e9bd1bf10b62ea1b5057f7b8af657b8da5107c43a7fd67a44e|

Both are PCM16 little-endian/mono16kHz/80000 samples/5s. Full per-frame DC and
DC-removed RMS, first20 frames and successive400ms windows are retained in
`pcm_analysis_before.json`, `*.frames.json` and `*.frames.csv`.

Exact rejection is at frame20, using the **upper median**, sorted20 values[10]:
`required=max(.008,2.5*noise_floor); reject if required>.016`.
Thus upper-median frame RMS must be **>209.7152 PCM**, with at least10/20 frames
above that value. Equality is accepted. `.008` equals262.144 PCM; `.016` is the
maximum permitted calibrated threshold, not the noise-floor rejection boundary.

| Startup20 frames | silence | speech |
|---|---:|---:|
| Upper median DC-removed RMS, PCM |54.781235|45.415424|
| Noise floor normalized |.001671791|.001385969|
| Required threshold |.008|.008|
| Production result |PASS|PASS|

Silence frames1–5 are zero; frame7 RMS419.863 is a real isolated startup spike,
but the original median already tolerates it. It **does not reproduce** the app
failure. All12 complete successive400ms silence windows pass. Actual speech
window1.6–2.0s has upper median785.377 PCM, requires.059920 and correctly rejects.
Full speech replay yields two complete voiced clips1.64–2.18s and3.34–3.92s;
this is segmentation evidence, not recognition of any particular spoken word.
Full silence produces zero clips.

Aggregate frame medians38.872/42.209 match operator values. P95 using linear
interpolation is98.438/817.754; the lower order statistic at index236 is95.91/
812.95, explaining the percentile convention difference. Overall silence429.197
is **whole-record DC-removed RMS**; raw RMS435.604 and DC74.436. These are not the
per-frame noise floor. Changing DC across frames (peak frame DC2457.181) explains
why global RMS can exceed the median of individually DC-removed frames. Speech
global DC−.296 and RMS280.603 match the report.

The live worker requests `arecord -t raw -f S16_LE -r16000 -c1`, reads at most5120
bytes, appends to a buffer, then extracts640-byte/20ms frames. Standalone WAV
replay removes the44-byte WAV header via wave.readframes; raw capture has no WAV
header. Splits of640/5120 bytes and deliberately odd/partial-sample reads produce
identical frames, calibration and clips. The source sample clock, backlog guards
and DC formula are unchanged. No framing defect or startup-transient root cause
has been demonstrated. Unknowns include actual first20 app frames and exact
input/backend state at that earlier launch; the old exception exported no RMS.

Energy-only calibration also cannot reliably label speech: a brief4-frame voiced
burst among16 quiet frames passes the median. Tests explicitly retain this
limitation rather than claiming universal speech rejection. Operator quiet is
still required before READY. Sustained loud speech/noise rejects; synthetic80ms
voiced energy survives after calibration, not proof of actual spoken STOP ASR.
Do not add warm-up, raise thresholds, force READY or call this a hardware fix
without the failing stream's actual statistics.

Verification:9/9 retained-PCM/synthetic tests plus85/85 existing no-network PC
cases PASS. Existing133-test suite is untouched; its earlier full PASS is retained,
not claimed rerun here.48 UDP/device-module cases were not rerun because this task
prohibits UDP connections. No actual microphone, Whisper inference or firmware
build was run. Pending/barriers, capped STOP, worker health/fail-closed, console,
MockSink and source files remain unchanged.

## Proposed next diagnostic — one capture-worker startup only

This is a **proposal**, not another controller rehearsal or a calibration fix.
Operator Home Wi-Fi, VM physically disconnected, unchanged volume27%, quiet
before launching. No Terminal A/B, ESP32, UDP, Whisper or movement authority.
One bounded capture uses the existing production `capture_worker`, auditing its
exact20 input frames **after** the original decision, without changing that
criterion or input bytes. It saves first400ms WAV, per-frame DC/RMS, exact threshold
and first worker error; exits on the decision or at most5s plus bounded cleanup.
It does not reproduce the full app's concurrent scheduling or measure runtime
latency. It does not enable motion or mean VOICE READY. Do not repeat on failure.
The code below is provided for operator review; Codex has not executed its live path.

```bash
cd /home/kietnt/Projects/graduation-thesis-wheelchair
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/home/kietnt/Projects/graduation-thesis-voice/tools/voice
python3 -B - <<'PY'
from array import array
import hashlib,json,math,multiprocessing as mp,os,signal,sys,tempfile,wave
from pathlib import Path
from queue import Empty
import voice_control.interactive_audio as audio

root=Path('docs/testing/evidence/B_LITE/M9_2_VOICE/vad_pcm_calibration_20261215_01')
out=Path(tempfile.mkdtemp(prefix='startup_only_',dir=root))
print('LOCAL STARTUP CAPTURE ONLY — NO UDP / NO MOTOR. VM OFF; volume27%; keep quiet.',flush=True)
print('Evidence:',out,flush=True)
ctx=mp.get_context('fork')  # Ubuntu; child gets existing production worker.
signals=audio.Signals(ctx);clips=ctx.Queue(1)
Original=audio.Segmenter
class Audit(Original):
    def feed(self,pcm,ended):
        if not hasattr(self,'audit'):self.audit=[];self.saved=False
        if len(self.audit)<20:self.audit.append((bytes(pcm),ended))
        try:return super().feed(pcm,ended)
        finally:
            if len(self.audit)==20 and not self.saved:
                self.saved=True;rows=[]
                for i,(raw,at) in enumerate(self.audit,1):
                    v=array('h',raw)
                    if sys.byteorder!='little':v.byteswap()
                    dc=sum(v)/len(v);rms=math.sqrt(sum((x-dc)**2 for x in v)/len(v))
                    rows.append(dict(frame=i,ended_monotonic_s=at,dc_pcm=dc,rms_pcm=rms))
                floor=sorted(r['rms_pcm']/32768 for r in rows)[10]
                required=max(self.base,2.5*floor)
                with wave.open(str(out/'startup400ms.wav'),'wb') as w:
                    w.setparams((1,2,16000,0,'NONE','not compressed'))
                    w.writeframes(b''.join(raw for raw,at in self.audit))
                (out/'calibration.json').write_text(json.dumps(dict(
                    frames=rows,upper_median_pcm=floor*32768,required=required,
                    rejection_threshold=self.base*2,rejected=required>self.base*2,
                    calibrated=self.calibrated),indent=2)+'\n')
                # Do not set shutdown on rejection: preserve original exception
                # through the production worker's normal first-error path.
                if self.calibrated:signals.shutdown.set()
audio.Segmenter=Audit
p=ctx.Process(target=audio.capture_worker,args=(signals,clips,'default',.008,.20,2.))
try:
    p.start();p.join(5)
finally:
    signals.shutdown.set()
    if p.pid is not None:
        p.join(1)
        if p.is_alive():
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:p.kill()
            p.join(1)
error=None
try:error=signals.errors.get(timeout=.3)
except Empty:pass
result=dict(scope='STARTUP CALIBRATION ONLY; NOT VOICE READY',failed=signals.failed.is_set(),
            first_exception=error,worker_exitcode=p.exitcode,
            decision_saved=(out/'calibration.json').is_file(),
            artifacts={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.iterdir() if f.is_file()})
(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2),flush=True)
for q in (clips,signals.errors):q.cancel_join_thread();q.close()
if not result['decision_saved'] or result['failed'] or p.exitcode!=0:raise SystemExit(2)
PY
```

Return the new directory after **one** execution. If rejected, the20-frame WAV and
exact RMS distinguish a high median from an isolated transient. If it passes,
report that result without concluding that the prior failure disappeared or
changing production calibration. Preserve all evidence; no automatic retry.
