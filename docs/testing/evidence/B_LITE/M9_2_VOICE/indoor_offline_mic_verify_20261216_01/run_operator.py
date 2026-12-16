"""Operator-only ONE offline microphone check; unchanged PC CLI, no UDP/authority."""
from pathlib import Path
import datetime,hashlib,json,os,signal,subprocess,sys,time
P=Path(__file__).resolve().parent
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2);f.write('\n')
def validate():
    pins=json.loads((P/'source_pins.json').read_text());v=Path(pins['PC_root'])
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=v,text=True).strip()==pins['PC_commit']
    assert subprocess.check_output(['git','status','--porcelain'],cwd=v,text=True)==pins['PC_expected_worktree_status']
    for f,h in pins['PC_source_hashes'].items():assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
    w=Path(pins['whisper']['root'])
    assert hashlib.sha256((w/'build/bin/whisper-cli').read_bytes()).hexdigest()==pins['whisper']['binary_sha256']
    assert hashlib.sha256((w/'models/ggml-tiny.en.bin').read_bytes()).hexdigest()==pins['whisper']['model_sha256']
    return pins
def gain():
    sys.path.insert(0,str(R/'tools'))
    try:
        from voice_vad_indoor_measurement import gain_observation
        return gain_observation()
    except Exception as exc:return {'read_only_gain_observation_error':str(exc)}
def main():
    pins=validate();v=Path(pins['PC_root']);w=Path(pins['whisper']['root'])
    out=P/'run_once';out.mkdir(exist_ok=False)  # failure consumes one attempt
    argv=[sys.executable,'-B','-u','-m','voice_control','--interactive-mic','--offline-mic','--device-profile','MOCK_ONLY',
        '--console','human','--event-log',str(out/'events.jsonl'),
        '--whisper-cli',str(w/'build/bin/whisper-cli'),'--model',str(w/'models/ggml-tiny.en.bin'),
        '--threads','2','--device','default','--asr-timeout','2','--vad-rms','.008','--vad-endpoint','.20','--clip-cap','2']
    assert '--udp' not in argv and '--offline-mic' in argv
    save(out/'started.json',{'host_utc':utc(),'argv':argv,'scope':pins['scope'],'operator_budget_seconds':pins['operator_budget_seconds']})
    child=None;reason=None;budget_expired=False;started=time.monotonic()
    try:
        save(out/'gain_before.json',gain())
        env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(v/'tools/voice')}
        print('LOCAL MOCK ONLY — NO UDP / NO MOTOR. One90s maximum run. Follow the prepared utterances, finish /quit.',flush=True)
        with open('/dev/tty') as tty:
            child=subprocess.Popen(argv,cwd=v,env=env,stdin=tty)  # keep human display/stdin direct, never tee
            child.wait(timeout=pins['operator_budget_seconds'])
    except subprocess.TimeoutExpired:
        budget_expired=True;reason='Operator90s budget expired; intentional supervisor interruption, not spontaneous worker failure'
    except BaseException as exc:reason=type(exc).__name__+': '+str(exc)
    finally:
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:child.wait(timeout=6)
            except subprocess.TimeoutExpired:child.kill();child.wait(timeout=2);reason=(reason or '')+'; cleanup killed after6s'
        save(out/'gain_after.json',gain())
        save(out/'result.json',{'host_utc':utc(),'actual_exit':None if child is None else child.returncode,
            'supervisor_reason':reason,'operator_budget_expired':budget_expired,'elapsed_s':time.monotonic()-started,
            'scope':'OFFLINE MOCK microphone only; not device/motor acceptance','requires_offline_event_review':True})
    if reason or child is None or child.returncode!=0:raise SystemExit('STOP; preserve run_once, no retry. Actual result saved.')
    print('Offline microphone process ended normally; review events.jsonl before planning device integration.',flush=True)
if __name__=='__main__':main()
