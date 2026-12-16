#!/usr/bin/env python3
"""One operator-only PCM take, or file-only analysis. Never creates Voice/UDP authority."""
from array import array
from pathlib import Path
import argparse,hashlib,json,math,shutil,subprocess,sys,time,wave

RATE=16000
FRAME=320
DURATION=44
CUES=((0,'Startup; ordinary background, do not speak'),
      (4,'Background only; keep ordinary room conditions'),
      (12,'Say Forward once naturally'),(16,'Say Go back once naturally'),
      (20,'Say Left once naturally'),(24,'Say Right once naturally'),
      (28,'Say Stop once naturally'),(32,'Say one short natural Stop'),
      (36,'Say Stop once naturally again'),(40,'Background only; recording ends at44s'))

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):
    with Path(path).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
def percentile(values,q):
    a=sorted(values)
    if not a:return None
    i=(len(a)-1)*q;lo=math.floor(i);hi=math.ceil(i)
    return a[lo]+(a[hi]-a[lo])*(i-lo)
def frames(path):
    with wave.open(str(path),'rb') as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype())==(1,2,RATE,'NONE'),'Need mono16kHz PCM16 WAV'
        raw=w.readframes(w.getnframes())
    result=[]
    for i in range(0,len(raw)-FRAME*2+1,FRAME*2):
        b=raw[i:i+FRAME*2];a=array('h',b)
        if sys.byteorder!='little':a.byteswap()
        dc=sum(a)/len(a);rms=math.sqrt(sum((x-dc)**2 for x in a)/len(a))
        result.append({'start_s':i/(RATE*2),'end_s':(i+FRAME*2)/(RATE*2),
                       'dc_pcm':dc,'rms_pcm':rms,'rms':rms/32768,
                       'saturated_samples':sum(abs(x)>=32760 for x in a),'pcm':b})
    return result,len(raw)/(RATE*2)
def longest_run(values,threshold):
    best=run=0
    for x in values:
        run=run+1 if x>=threshold else 0;best=max(best,run)
    return best
def analyze(path,labeled=False):
    rows,duration=frames(path)
    assert rows,'No complete20ms frames'
    # This table evaluates runtime energy sensitivity only. It never grants READY.
    sys.path.insert(0,'/home/kietnt/Projects/graduation-thesis-voice/tools/voice')
    from voice_control.interactive_audio import Segmenter
    thresholds=(.008,.012,.016,.01851201670176945,.020)
    table=[]
    for threshold in thresholds:
        s=Segmenter();s.calibrated=True;s.threshold=threshold;clips=[]
        for r in rows:
            c=s.feed(r['pcm'],r['end_s'])
            if c:clips.append({k:c[k] for k in ('started','ended','voiced_frames','complete','end_reason')})
        table.append({'candidate_threshold':threshold,'clips':clips})
    noise=[r for r in rows if 4<=r['start_s'] and r['end_s']<=12] if labeled else []
    noise_rms=[r['rms'] for r in noise];n=percentile(noise_rms,.5)
    slots=[]
    if labeled:
        for start,text in CUES[2:-1]:
            slot=[r['rms'] for r in rows if start<=r['start_s'] and r['end_s']<=start+4]
            p90=percentile(slot,.9)
            slots.append({'cue_s':start,'cue':text,'label_scope':'prompt interval, NOT independently annotated speech',
                'rms_p90':p90,'energy_contrast_db_vs_background_median':20*math.log10(p90/n) if n and p90 else None,
                'contrast_scope':'signal+background window energy, not isolated speech SNR',
                'candidate_runs':[{'threshold':t,'longest_run_ms':20*longest_run(slot,t)} for t in thresholds]})
    windows=[]
    for i in range(0,len(noise)-19,20):
        window=noise[i:i+20];v=sorted(r['rms'] for r in window);median=v[10]
        windows.append({'start_s':window[0]['start_s'],'upper_median':median,'required':max(.008,median*2.5),
                        'reject_threshold_limit':max(.008,median*2.5)>.016,
                        'reject_any_frame_at_base':any(x>=.008 for x in v),
                        'DC_range_pcm':max(r['dc_pcm'] for r in window)-min(r['dc_pcm'] for r in window),
                        'saturated_samples':sum(r['saturated_samples'] for r in window)})
    return {'scope':'FILE-ONLY ENERGY ANALYSIS; no ASR/recognition/READY/motor acceptance',
        'path':str(path),'sha256':digest(path),'duration_s':duration,'frame_ms':20,
        'all_frames':[{k:v for k,v in r.items() if k!='pcm'} for r in rows],
        'background_summary':{'p25':percentile(noise_rms,.25),'p50':n,'p75':percentile(noise_rms,.75),
                              'p95':percentile(noise_rms,.95),'p99':percentile(noise_rms,.99)},
        'background400ms_windows':windows,'prompt_slots':slots,'runtime_sensitivity_only':table,
        'limits':'Runtime replay deliberately skips startup only in this analyzer; no production calibration is changed. Prompt clocks approximate sample positions; inspect WAV before labeling STOP or inferring speech separation.'}

def gain_observation():
    if shutil.which('wpctl'):argv=['wpctl','get-volume','@DEFAULT_AUDIO_SOURCE@']
    elif shutil.which('pactl'):argv=['pactl','get-source-volume','@DEFAULT_SOURCE@']
    else:return {'status':'Unavailable; operator must report unchanged actual gain'}
    try:
        r=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=3)
        return {'argv':argv,'exit':r.returncode,'output':r.stdout}
    except subprocess.TimeoutExpired:return {'argv':argv,'status':'Read-only gain query timeout; no retry'}

def record(session):
    session=Path(session);assert session.is_dir(),'Prepared session must exist'
    out=session/'measurement_once';out.mkdir(exist_ok=False)  # one take, failure consumes guard
    before=gain_observation();save(out/'gain_before.json',before)
    argv=['arecord','-q','-D','default','-t','wav','-f','S16_LE','-r',str(RATE),'-c','1','-d',str(DURATION),str(out/'measurement.wav')]
    save(out/'started.json',{'scope':'LOCAL PCM ONLY; NO UDP/ASR/MOTOR','argv':argv,'duration_s':DURATION,'cues':CUES,
                            'gain_policy':'Retain same gain/distance as failed session; do not set gain here'})
    print('LOCAL PCM ONLY — NO UDP / NO MOTOR. One44s take; same normal voice/distance/gain. Do not speak until12s.',flush=True)
    proc=None;events=[];error=None;exitcode=None;started=time.monotonic()
    try:
        with (out/'arecord.log').open('xb') as log:
            proc=subprocess.Popen(argv,stdout=subprocess.DEVNULL,stderr=log)
            for offset,text in CUES:
                while time.monotonic()-started<offset:
                    if proc.poll() is not None:raise RuntimeError('Recording ended before final cue; no retry')
                    time.sleep(min(.1,max(0,offset-(time.monotonic()-started))))
                events.append({'cue_offset_s':offset,'displayed_elapsed_s':time.monotonic()-started,'text':text})
                print(f'{offset:02d}s: {text}',flush=True)
            exitcode=proc.wait(timeout=max(1,DURATION+3-(time.monotonic()-started)))
            if exitcode:raise RuntimeError('arecord exit='+str(exitcode))
    except BaseException as exc:error=type(exc).__name__+': '+str(exc)
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=2)
            except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=2)
        if proc is not None:exitcode=proc.returncode
        save(out/'cues.json',{'events':events,'alignment':'Host prompt clock relative to process launch; not exact PCM speech annotations'})
        save(out/'gain_after.json',gain_observation())
        save(out/'result.json',{'error':error,'actual_exit':exitcode,'scope':'PCM acquisition only; not microphone integration acceptance',
            'files':{f.name:digest(f) for f in out.iterdir() if f.is_file()}})
    if error:raise SystemExit(error+'; preserve this take, no retry')
    try:
        data=analyze(out/'measurement.wav',labeled=True)
        if not 43.9<=data['duration_s']<=44.1:raise ValueError('Unexpected WAV length')
    except Exception as exc:
        save(out/'analysis_error.json',{'error':type(exc).__name__+': '+str(exc),'no_retry':True})
        raise SystemExit('PCM analysis failed; preserve take, no retry') from exc
    save(out/'analysis.json',data);print('Saved:',out,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    r=sub.add_parser('record');r.add_argument('--session',type=Path,required=True)
    a=sub.add_parser('analyze');a.add_argument('wav',type=Path);a.add_argument('--output',type=Path,required=True);a.add_argument('--prompted44s',action='store_true')
    args=p.parse_args()
    if args.mode=='record':record(args.session)
    else:save(args.output,analyze(args.wav,args.prompted44s))
if __name__=='__main__':main()
