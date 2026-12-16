"""Operator-only supervisor, unchanged V3 Popen ONCE; never writes stdin or sends UDP."""
from pathlib import Path
import json,os,signal,subprocess,sys,time
from session_support import (admit,live,save,utc,latch,StopSession,complete_rows,check_sample,budget_remaining)
from turn_sequence import TurnSequence
P=Path(__file__).resolve().parent;V=Path('/home/kietnt/Projects/graduation-thesis-voice')

def main():
    assert json.loads((P/'pc/udp_stop/result.json').read_text())['operator_review']=='PASS'
    assert (P/'powered_idle.json').exists(),'Powered idle required'
    admit(P)
    if budget_remaining(P)<210:raise StopSession('Insufficient fixed capture budget; disconnect VM/end')
    base=live(P)['snapshot'];first=complete_rows(P/'capture/snapshots.jsonl',100000000)[0]['snapshot']
    if base['starts']!=first['starts']:raise StopSession('Unexpected START before Left')
    (P/'pc').mkdir(exist_ok=True);out=P/'pc/turns';out.mkdir(exist_ok=False)
    left=P/'pc/left';left.mkdir(exist_ok=False)
    audio=['--whisper-cli',os.environ['VOICE_WHISPER_CLI'],'--model',os.environ['VOICE_MODEL'],'--threads','2','--device','default']
    argv=[sys.executable,'-B','-u','-m','voice_control','--interactive-mic','--console','human','--event-log',str(out/'events.jsonl'),*audio,'--asr-timeout','2','--vad-rms','.008','--vad-endpoint','.20','--clip-cap','2','--udp','192.168.4.1:8765','--device-profile','B_LITE_DEVICE','--udp-timeout','.15']
    save(left/'started.json',{'host_utc':utc(),'planned_new_STARTs':1,'kind':'left','scope':'Stage permit only, no automatic ARM/confirmation'})
    save(out/'started.json',{'host_utc':utc(),'argv':argv,'planned_STARTs':2,'mic_lifetimes':1,'operator_budget_s':180,'starts_before':base['starts']})
    seq=TurnSequence();seen=0;child=None;reason=None;began=time.monotonic();pause_ack=None;pause_wait=None;tail_begin=None
    def consume():
        nonlocal seen
        f=out/'events.jsonl';es=complete_rows(f,10000000) if f.exists() else []
        if len(es)<seen:raise StopSession('Event log truncated')
        for e in es[seen:]:
            prior=seq.phase;seq.feed(e)
            if prior!=seq.phase and seq.phase=='WAIT_PAUSE':print('\nLEFT central COMPLETED. Type /pause now, keep quiet; wait RIGHT GATE PASS before /resume.',flush=True)
            if prior!=seq.phase and seq.phase=='COMPLETE':print('\nRIGHT central COMPLETED. Type /quit now. No further movement.',flush=True)
        seen=len(es)
    def fresh_off_after_exit():
        ack=live(P,4)['snapshot']['ack'];start=time.monotonic()
        while True:
            r=live(P,4)
            if r['snapshot']['ack']!=ack:check_sample(r);return
            if time.monotonic()-start>=1:raise StopSession('No new post-app snapshot within1s')
            time.sleep(.02)
    try:
        env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(V/'tools/voice')}
        with open('/dev/tty') as tty:
            child=subprocess.Popen(argv,cwd=V,env=env,stdin=tty,stdout=None,stderr=None)
            while child.poll() is None:
                consume();now=time.monotonic()
                if now-began>=180:raise StopSession('Fixed180s operator app budget ended; no retry')
                row=live(P,3 if seq.stage==1 else 4)
                if seq.phase=='SETTLING':
                    if pause_ack is None:pause_ack=row['snapshot']['ack'];pause_wait=now
                    if tail_begin is None:
                        if row['snapshot']['ack']!=pause_ack:check_sample(row);tail_begin=now
                        elif now-pause_wait>=1:raise StopSession('No new paused snapshot within1s')
                    else:
                        check_sample(row)
                        if now-tail_begin>=7:
                            tick=admit(P);s=live(P)['snapshot']
                            if s['starts']-base['starts']!=1 or s['icr_starts']-base['icr_starts']!=1 or s['generation']-base['generation']!=1:raise StopSession('Left not exactly one generation/START')
                            if budget_remaining(P)<110:raise StopSession('Insufficient budget for Right; disconnect/end')
                            save(left/'settled.json',{'host_utc':utc(),'tick':tick,'starts':s['starts'],'generation':s['generation']})
                            save(left/'result.json',{'host_utc':utc(),'central':'COMPLETED','live_settled_gate':'PASS','scope':'Physical review still required; no automatic acceptance'})
                            right=P/'pc/right';right.mkdir(exist_ok=False)
                            save(right/'started.json',{'host_utc':utc(),'planned_new_STARTs':1,'kind':'right','scope':'Settled stage permit only; operator must /resume then fresh speech and confirm, no automatic ARM'})
                            seq.permit_right(time.monotonic())
                            save(out/'right_gate.json',{'host_utc':utc(),'monotonic_s':seq.gate_at,'tick':tick,'scope':'Left COMPLETED/explicit PAUSED/current off-settled gate PASS; manual resume required'})
                            print('\nRIGHT GATE PASS. Same microphone remains calibrated. Type /resume manually; wait LISTENING, then say Turn right once and confirm displayed ID once.',flush=True)
                time.sleep(.05)
            consume()
            if child.returncode!=0:raise StopSession('PC actual exit='+str(child.returncode))
            seq.finish();fresh_off_after_exit()
            start=time.monotonic()
            while time.monotonic()-start<7:live(P);time.sleep(.1)
            tick=admit(P);s=live(P)['snapshot']
            if any(s[k]-base[k]!=2 for k in ('starts','icr_starts','generation')):raise StopSession('Expected exactly two final STARTs/generations')
            save(P/'pc/right/settled.json',{'host_utc':utc(),'tick':tick,'starts':s['starts'],'generation':s['generation']})
            save(P/'pc/right/result.json',{'host_utc':utc(),'central':'COMPLETED','live_settled_gate':'PASS','scope':'Physical review still required; no automatic acceptance'})
    except BaseException as exc:reason=type(exc).__name__+': '+str(exc);latch(P,'C/turns',reason)
    finally:
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:child.wait(timeout=6)
            except subprocess.TimeoutExpired:child.kill();child.wait();reason=(reason or '')+'; cleanup exceeded6s'
        save(out/'exit.json',{'host_utc':utc(),'actual_exit':None if child is None else child.returncode,'guard_error':reason,'phase':seq.phase})
    if reason:raise StopSession(reason+'; disconnect VM/end, no retry')
    print('Enter PASS only for correct Left and Right physical wheel directions/stops, actual COMPLETED twice, no abnormality. Short entry only; long observations AFTER VM disconnect:',flush=True)
    with open('/dev/tty') as tty:answer=tty.readline().strip()
    live(P)
    if answer!='PASS':raise StopSession('Operator did not pass both turns')
    save(out/'result.json',{'host_utc':utc(),'operator_review':'PASS','planned_STARTs':2,'scope':'Preliminary physical review only; offline correlation required'})
    print('TWO TURN SESSION FINISHED. Run C4 DISCONNECT immediately; no long notes.',flush=True)

if __name__=='__main__':
    try:main()
    except BaseException as exc:
        if not (isinstance(exc,SystemExit) and exc.code in (None,0)):latch(P,'C',type(exc).__name__+': '+str(exc))
        raise
