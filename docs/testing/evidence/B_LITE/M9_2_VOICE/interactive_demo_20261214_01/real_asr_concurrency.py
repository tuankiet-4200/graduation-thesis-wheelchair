"""One offline CPU ASR/owner concurrency smoke. Fake motion/socket; no mic/boards."""
from pathlib import Path
import json
import multiprocessing as mp
import statistics
import sys
import time
import wave
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[6]
VOICE=ROOT.parent/'graduation-thesis-voice'
sys.path[:0]=[str(VOICE/'tools/voice'),str(VOICE/'tools/voice/tests')]
from voice_control.interactive import Interactive
from voice_control.interactive_audio import Signals,asr_worker
from test_interactive import Client

def main():
    out=Path(__file__).resolve().parent
    with wave.open(str(out/'synthetic_audio/04.wav'),'rb') as wav:
        pcm=wav.readframes(wav.getnframes());duration=wav.getnframes()/wav.getframerate()
    ctx=mp.get_context('spawn');s=Signals(ctx);clips=ctx.Queue(1);results=ctx.Queue(1)
    root=ROOT.parent/'voice-whisper-deps/whisper.cpp'
    process=ctx.Process(target=asr_worker,args=(s,clips,results,str(root/'build/bin/whisper-cli'),str(root/'models/ggml-tiny.en.bin'),2,2.))
    process.start();calls=[];reports=[];app=None
    try:
        deadline=time.monotonic()+3
        while not s.asr_tick.value and time.monotonic()<deadline:time.sleep(.005)
        assert s.asr_tick.value and process.is_alive()
        def healthy(now):
            return process.is_alive() and not s.failed.is_set() and (now<s.busy_until.value or now-s.asr_tick.value<.5)
        workers=SimpleNamespace(signals=s,healthy=healthy)
        app=Interactive(workers,lambda:Client(time.monotonic,calls),reports.append)
        start=time.monotonic();time.sleep(.005)
        # Ongoing motion is fake/test-authorized, not a claim that synthetic
        # Forward was recognized. Only Stop WAV uses the actual English model.
        app.recognition(dict(sequence=1,started=start+.001,ended=time.monotonic(),text='forward'))
        app.key('/confirm 1',time.monotonic());assert app.client.active
        started=time.monotonic()+.01;ended=started+duration;queued=False
        deadline=time.monotonic()+4
        while app.client is not None and time.monotonic()<deadline:
            if not queued and time.monotonic()>=ended:
                clips.put_nowait(dict(sequence=2,started=started,ended=ended,pcm=pcm));queued=True
            app.poll();time.sleep(.002)
        assert s.stop_serial.value>=1 and app.client is None and not s.failed.is_set()
        sends=[t for kind,t in calls if kind=='KEEP']
        gaps=[(b-a)*1000 for a,b in zip(sends,sends[1:])]
        assert len(sends)>=15 and max(gaps)<100
        assert sum(kind=='START' for kind,_ in calls)==1
        report={'status':'PASS','scope':'Actual whisper.cpp v1.8.2/tiny.en CPU2 + prerecorded synthetic Stop; fake ongoing motion/client; no real mic/network/boards',
            'KEEP_count':len(sends),'KEEP_interval_min_mean_max_ms':[min(gaps),statistics.mean(gaps),max(gaps)],
            'spoken_STOP_mailbox':s.stop_serial.value,'fake_START_count':1,'reports':reports,
            'not_claimed':'No physical STOP/microphone quality or real-network latency measurement'}
        (out/'real_asr_concurrency.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({k:report[k] for k in ['status','KEEP_count','KEEP_interval_min_mean_max_ms','spoken_STOP_mailbox']}))
    finally:
        if app is not None:app.close()
        s.shutdown.set();process.join(2)
        if process.is_alive():process.kill();process.join()
        for q in [clips,results,s.errors]:q.cancel_join_thread();q.close()

if __name__=='__main__':main()
