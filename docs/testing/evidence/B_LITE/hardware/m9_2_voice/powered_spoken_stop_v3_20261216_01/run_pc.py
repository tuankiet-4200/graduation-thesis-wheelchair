"""One-session operator launcher. Existing PC CLI unchanged; never imported by firmware."""
from pathlib import Path
import json,os,signal,subprocess,sys,threading,time
from session_support import ROOT,StopSession,admit,latch,live,save,utc
P=Path(__file__).resolve().parent
V=Path('/home/kietnt/Projects/graduation-thesis-voice')

def main():
    kind=sys.argv[1] if len(sys.argv)==2 else ''
    if kind not in ('udp_stop','forward'):raise SystemExit('Use udp_stop | forward')
    for previous in {'udp_stop':(), 'forward':('udp_stop',)}[kind]:
        assert json.loads((P/'pc'/previous/'result.json').read_text())['operator_review']=='PASS',previous+' not reviewed PASS'
    if kind=='forward':assert (P/'powered_idle.json').is_file(),'Powered idle gate required'
    admit(P)
    (P/'pc').mkdir(exist_ok=True)  # evidence parent only; per-kind one-attempt guard remains exclusive
    out=P/'pc'/kind;out.mkdir(exist_ok=False)  # one attempt, no automatic retry
    common=['--udp','192.168.4.1:8765','--device-profile','B_LITE_DEVICE','--udp-timeout','.15']
    audio=['--whisper-cli',os.environ['VOICE_WHISPER_CLI'],'--model',os.environ['VOICE_MODEL'],'--threads','2','--device','default']
    options={'udp_stop':['--text','Stop'],
             'forward':['--interactive-mic','--console','human','--event-log',str(out/'events.jsonl'),*audio,'--asr-timeout','2','--vad-rms','.008','--vad-endpoint','.20','--clip-cap','2']}[kind]
    argv=[sys.executable,'-B','-u','-m','voice_control',*options,*common]
    save(out/'started.json',{'host_utc':utc(),'kind':kind,'argv':argv,'VM':'OFF for connectivity, ON only for approved rehearsal; physical switch operator-controlled'})
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(V/'tools/voice')}
    child=None;reason=None;reader=None;reader_errors=[]
    try:
        with open('/dev/tty') as tty:
            child=subprocess.Popen(argv,cwd=V,env=env,stdin=tty,
                stdout=None if kind=='forward' else subprocess.PIPE,stderr=None if kind=='forward' else subprocess.STDOUT)
            if kind!='forward':
                def copy_output():
                    try:
                        with (out/'console.log').open('xb') as f:
                            while True:
                                chunk=os.read(child.stdout.fileno(),4096)
                                if not chunk:break
                                f.write(chunk);f.flush();sys.stdout.buffer.write(chunk);sys.stdout.buffer.flush()
                    except BaseException as exc:
                        reader_errors.append(str(exc));latch(P,'C/log',str(exc))
                reader=threading.Thread(target=copy_output,daemon=True);reader.start()
            while child.poll() is None:
                live(P,allow_forward=kind=='forward')
                if reader_errors:raise StopSession('PC evidence writer failed')
                time.sleep(.05)
            if reader:reader.join(timeout=1)
            if reader and reader.is_alive():raise StopSession('PC output writer did not finish')
            live(P,allow_forward=kind=='forward')
            if child.returncode!=0:raise StopSession('PC exit='+str(child.returncode)+'; preserve actual exit')
    except BaseException as exc:
        reason=type(exc).__name__+': '+str(exc);latch(P,'C/'+kind,reason)
    finally:
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)  # existing priority STOP/cleanup; no new network implementation
            try:child.wait(timeout=6)
            except subprocess.TimeoutExpired:
                child.kill();child.wait();reason=(reason or '')+'; PC cleanup exceeded6s, killed; central communication guard remains mandatory'
        if reader:reader.join(timeout=1)
        save(out/'exit.json',{'host_utc':utc(),'actual_exit':None if child is None else child.returncode,'guard_error':reason})
    if reason:raise SystemExit('ABORT: '+reason+'; VM remains disconnected. End visit; no retry.')
    print('\nReview actual saved result before the next step. Enter PASS only if all runbook criteria passed; otherwise FAIL:',flush=True)
    with open('/dev/tty') as tty:answer=tty.readline().strip()
    live(P,allow_forward=kind=='forward')
    if answer!='PASS':
        latch(P,'C/'+kind,'Operator result not PASS');raise SystemExit('ABORT; preserve evidence')
    save(out/'result.json',{'host_utc':utc(),'operator_review':'PASS','scope':'Operator preliminary review only; offline raw correlation still required'})
    print(kind+': preliminary review recorded; not hardware acceptance.',flush=True)

if __name__=='__main__':
    try:main()
    except BaseException as exc:
        if not (isinstance(exc,SystemExit) and exc.code in (None,0)):
            latch(P,'C',type(exc).__name__+': '+str(exc))
        raise
