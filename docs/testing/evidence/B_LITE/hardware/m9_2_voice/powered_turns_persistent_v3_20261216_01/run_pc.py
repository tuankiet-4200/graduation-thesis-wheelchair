"""Operator-only per-stage wrapper; unchanged V3 app, one confirmed START per direction."""
from pathlib import Path
import json,os,signal,subprocess,sys,threading,time
from session_support import (StopSession,admit,latch,live,save,utc,STAGES,COMMANDS,budget_remaining,complete_rows,check_sample)
P=Path(__file__).resolve().parent
V=Path('/home/kietnt/Projects/graduation-thesis-voice')
INTENTS={'backward':'BACKWARD','left':'TURN_LEFT','right':'TURN_RIGHT'}

def events(out):
    f=out/'events.jsonl'
    return complete_rows(f,10000000) if f.exists() else []

def validate_events(out,kind,final=False):
    es=events(out)
    pending=[e for e in es if e['event']=='PENDING_CONFIRMATION']
    confirms=[e for e in es if e['event']=='CONFIRM_RESULT']
    if len(pending)>1 or any(e['command']['intent']!=INTENTS[kind] for e in pending):raise StopSession('Unexpected/repeated pending direction; no retry')
    if len(confirms)>1:raise StopSession('Repeated manual confirmation')
    if any(e['event'] in ('UNCERTAIN','WORKER_FAILURE','CONFIRMATION_EXPIRED') for e in es):raise StopSession('Uncertain/failed/expired stage')
    terminals=[e for e in es if e['event']=='TERMINAL']
    if any(e['state']!='COMPLETED' for e in terminals):raise StopSession('Unexpected terminal; no restart')
    if not final:return
    if len(pending)!=1 or len(confirms)!=1 or confirms[0].get('response',{}).get('authority')!='ACCEPTED':raise StopSession('Missing single intended accepted confirmation')
    traces=[e for e in es if e['event']=='TRANSPORT_END']
    starts=[t for e in traces for t in e['request_trace'] if t['type']=='START']
    if len(starts)!=1 or starts[0]['authority']!='ACCEPTED':raise StopSession('Missing exactly one actual START ACCEPTED')
    if kind=='backward':
        stops=[t for e in traces for t in e['request_trace'] if t['type']=='STOP' and t.get('authority')=='STOPPED']
        speech=[e for e in es if e['event']=='TRANSCRIPT' and e.get('text','').strip().lower().rstrip('.!')=='stop']
        if terminals or not stops or not speech:raise StopSession('Backward expected active spoken STOP; expiry/cleanup alone insufficient')
        first=stops[0]
        if not any(starts[0]['receive_monotonic_s']<e['audio_started_monotonic_s'] and e['audio_metadata']['asr_completed']<=first['send_monotonic_s'] for e in speech):raise StopSession('No ASR-correlated active Stop before cleanup')
    elif len(terminals)!=1 or terminals[0].get('response',{}).get('authority')!='COMPLETED':
        raise StopSession('Turn must reach actual central COMPLETED; STOP/LIMIT is not angle completion')
    if not any(e['event']=='READY' for e in es):raise StopSession('Microphone not READY')
    for e in es:
        if e['event']=='WORKER_DIAGNOSTICS':
            d=e['diagnostics']
            if d.get('first_exception') or d.get('unhandled_timeout'):raise StopSession('Worker error retained')

def main():
    kind=sys.argv[1] if len(sys.argv)==2 else ''
    if kind!='udp_stop':raise SystemExit('Connectivity STOP only; use run_turns.py for two-turn campaign')
    moving=kind!='udp_stop';index=STAGES.index(kind) if moving else -1
    if moving:
        assert (P/'powered_idle.json').is_file(),'Powered idle required'
        for prior in ('udp_stop',*STAGES[:index]):assert json.loads((P/'pc'/prior/'result.json').read_text())['operator_review']=='PASS',prior
        if budget_remaining(P)<110:raise StopSession('Insufficient fixed capture budget; disconnect VM/end, no new START')
    admit(P)
    before=live(P)['snapshot'];base=complete_rows(P/'capture/snapshots.jsonl',100000000)[0]['snapshot']
    if before['starts']-base['starts']!=(index if moving else 0):raise StopSession('Unexpected prior START count')
    (P/'pc').mkdir(exist_ok=True);out=P/'pc'/kind;out.mkdir(exist_ok=False)
    common=['--udp','192.168.4.1:8765','--device-profile','B_LITE_DEVICE','--udp-timeout','.15']
    audio=['--whisper-cli',os.environ['VOICE_WHISPER_CLI'],'--model',os.environ['VOICE_MODEL'],'--threads','2','--device','default']
    options=['--interactive-mic','--console','human','--event-log',str(out/'events.jsonl'),*audio,'--asr-timeout','2','--vad-rms','.008','--vad-endpoint','.20','--clip-cap','2'] if moving else ['--text','Stop']
    argv=[sys.executable,'-B','-u','-m','voice_control',*options,*common]
    save(out/'started.json',{'host_utc':utc(),'kind':kind,'argv':argv,'starts_before':before['starts'],'planned_new_STARTs':int(moving),'scope':'Operator only; no automatic confirmation/retry'})
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(V/'tools/voice')}
    child=None;reader=None;reason=None;reader_errors=[];began=time.monotonic()
    try:
        with open('/dev/tty') as tty:
            child=subprocess.Popen(argv,cwd=V,env=env,stdin=tty,stdout=None if moving else subprocess.PIPE,stderr=None if moving else subprocess.STDOUT)
            if not moving:
                def copy_output():
                    try:
                        with (out/'console.log').open('xb') as f:
                            while True:
                                data=os.read(child.stdout.fileno(),4096)
                                if not data:break
                                f.write(data);f.flush();sys.stdout.buffer.write(data);sys.stdout.buffer.flush()
                    except BaseException as e:reader_errors.append(str(e));latch(P,'C/log',str(e))
                reader=threading.Thread(target=copy_output,daemon=True);reader.start()
            while child.poll() is None:
                live(P,COMMANDS.get(kind,0))
                if moving:validate_events(out,kind)
                if reader_errors:raise StopSession('Evidence writer failed')
                if time.monotonic()-began>90:raise StopSession('90s operator app budget expired; no retry')
                time.sleep(.05)
            if reader:reader.join(timeout=1)
            if reader and reader.is_alive():raise StopSession('Output writer did not finish')
            live(P,COMMANDS.get(kind,0))
            if child.returncode!=0:raise StopSession('PC actual exit='+str(child.returncode))
            if moving:validate_events(out,kind,True)
    except BaseException as exc:reason=type(exc).__name__+': '+str(exc);latch(P,'C/'+kind,reason)
    finally:
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:child.wait(timeout=6)
            except subprocess.TimeoutExpired:child.kill();child.wait();reason=(reason or '')+'; cleanup exceeded6s'
        if reader:reader.join(timeout=1)
        save(out/'exit.json',{'host_utc':utc(),'actual_exit':None if child is None else child.returncode,'guard_error':reason})
    if reason:raise StopSession(reason+'; cut/disconnect VM immediately, no retry')
    if moving:
        print('Retaining7s output-off settling; then one short PASS entry. No next movement in this app.',flush=True)
        # A prior ACTIVE sample can still be newest when STOP/child exit occurs.
        # Require the next acknowledged snapshot within the unchanged1s freshness
        # bound, then require OFF; never declare an old sample settled.
        last_ack=live(P,COMMANDS[kind])['snapshot']['ack'];wait=time.monotonic()
        while True:
            row=live(P,COMMANDS[kind])
            if row['snapshot']['ack']!=last_ack:
                check_sample(row);break
            if time.monotonic()-wait>=1:raise StopSession('No new post-client snapshot within1s')
            time.sleep(.02)
        tail=time.monotonic()
        while time.monotonic()-tail<7:live(P);time.sleep(.1)
        tick=admit(P);s=live(P)['snapshot']
        if s['starts']-before['starts']!=1 or s['icr_starts']-before['icr_starts']!=1:raise StopSession('Not exactly one stage START')
        save(out/'settled.json',{'host_utc':utc(),'tick':tick,'starts':s['starts'],'generation':s['generation']})
    print('Enter PASS only if expected physical wheel directions, stop/completion and no abnormality observed; otherwise FAIL. No long notes here:',flush=True)
    with open('/dev/tty') as tty:answer=tty.readline().strip()
    live(P)
    if answer!='PASS':raise StopSession('Operator did not pass stage; end campaign')
    save(out/'result.json',{'host_utc':utc(),'operator_review':'PASS','scope':'Preliminary observation; raw offline correlation required'})
    print(kind+': stage review recorded. Follow next separate runbook block; never confirm another command in this app.',flush=True)

if __name__=='__main__':
    try:main()
    except BaseException as exc:
        if not (isinstance(exc,SystemExit) and exc.code in (None,0)):latch(P,'C',type(exc).__name__+': '+str(exc))
        raise
