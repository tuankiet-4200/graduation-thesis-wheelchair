"""Bounded retained-PCM comparison, sequential CPU inference only; no mic/device."""
from pathlib import Path
import hashlib,json,os,platform,statistics,sys,time,wave
R=Path(__file__).resolve().parents[5];E=Path(__file__).parent
sys.path[:0]=[str(R/'tools/voice'),str(R/'tools/voice/tests')]
from voice_control.audio import Whisper
from voice_control.core import Parser
from test_vad_indoor import replay
BASE=R/'docs/testing/evidence/B_LITE/M9_2_VOICE/vad_indoor_fix_20261216_01/production'
CLI=Path('/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/build/bin/whisper-cli');MODEL=CLI.parents[2]/'models/ggml-tiny.en.bin'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 _,clips,_=replay();assert len(clips)==8
 expected=['FORWARD','BACKWARD','TURN_LEFT','TURN_RIGHT','STOP',None,'STOP','STOP'];inputs=[]
 for i,c in enumerate(clips):
  f=BASE/f'clip_{i:02}.wav'
  with wave.open(str(f),'rb') as w:assert w.readframes(w.getnframes())==c['pcm']
  inputs.append(dict(path=str(f.relative_to(R)),sha256=sha(f),expected=expected[i],start=c['started'],end=c['ended'],complete=c['complete'],end_reason=c['end_reason']))
 result=dict(scope='OFFLINE CPU inference only; retained PCM; no audio capture/UDP/hardware',runtime_ASR_limit_s=2.,runtime_audio_age_limit_s=2.,measurement_timeout_s=5.,timeout_note='5s measurement ceiling only; runtime unchanged',platform=platform.platform(),python=sys.version,available_CPUs=len(os.sched_getaffinity(0)),loadavg=os.getloadavg(),CLI=str(CLI),CLI_sha256=sha(CLI),model_sha256=sha(MODEL),source_before_sha256=sha(R/'tools/voice/voice_control/audio.py'),inputs=inputs,rows=[])
 assert not (E/'benchmark_baseline.json').exists()
 # Every clip once per thread count; repeat Forward/short STOP to observe variation.
 for repeat,indices in [(0,range(8)),(1,[0,6])]:
  for i in indices:
   for threads in ([2,4] if (i+repeat)%2==0 else [4,2]):
    b=Whisper(CLI,MODEL,threads,timeout=5.);t=time.monotonic();v=b.transcribe(BASE/f'clip_{i:02}.wav',allow_empty=True)
    try:intent=Parser().parse(v.text).intent.name
    except ValueError:intent=None
    row=dict(repeat=repeat,clip=i,threads=threads,text=v.text,intent=intent,expected=expected[i],match=intent==expected[i],asr_s=v.elapsed_s,wall_s=time.monotonic()-t,under_runtime_ASR_limit=v.elapsed_s<2.)
    result['rows'].append(row);(E/'benchmark_progress.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(row),flush=True)
 result['summary']={str(n):dict(count=len(v:=[r['asr_s'] for r in result['rows'] if r['threads']==n]),median_s=statistics.median(v),min_s=min(v),max_s=max(v),over_runtime_limit=sum(t>=2. for t in v),matches=sum(r['match'] for r in result['rows'] if r['threads']==n)) for n in (2,4)}
 (E/'benchmark_baseline.json').write_text(json.dumps(result,indent=2)+'\n');print('SUMMARY',json.dumps(result['summary']),flush=True)
if __name__=='__main__':main()
