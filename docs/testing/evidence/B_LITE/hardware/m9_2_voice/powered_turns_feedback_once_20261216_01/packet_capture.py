"""Operator-only bounded passive recorder. No UDP send, mic or board access here."""
from pathlib import Path
import hashlib,json,os,pwd,re,selectors,signal,subprocess,sys,time
from session_support import StopSession,age,latch,save,utc
from pcap_records import FILTER,MAX_BYTES,header,read_pcap
P=Path(__file__).resolve().parent
INTERFACE='wlo1';SECONDS=600;PACKETS=20000
sha=lambda f:hashlib.sha256(Path(f).read_bytes()).hexdigest()

def require_capture(root):
    root=Path(root);n=root/'network'
    if (n/'end.json').exists():raise StopSession('Passive UDP recorder ended; no movement')
    ready=json.loads((n/'ready.json').read_text());live=json.loads((n/'live.json').read_text())
    if ready['interface']!=INTERFACE or ready['filter']!=FILTER or not live['ready'] or not 0<=age(live['host_utc'])<=1:raise StopSession('Passive UDP recorder absent/stale/wrong interface/filter')
    file=n/'traffic.pcap'
    if file.stat().st_size>MAX_BYTES:raise StopSession('Passive UDP evidence budget exceeded')
    with file.open('rb') as f:data=f.read(24)
    if len(data)>=24:header(data)
    elif (n/'connectivity_verified.json').exists():raise StopSession('Pcap header vanished after connectivity proof')
    return live

def verify_stop(root,write=False):
    root=Path(root);require_capture(root);n=root/'network'
    report=json.loads(next(l for l in (root/'pc/udp_stop/console.log').read_text().splitlines() if l.startswith('{')))
    reply=report['outputs'][-1];session=reply['session'];request=reply['request']
    try:meta,packets=read_pcap(n/'traffic.pcap',partial=True)
    except ValueError as exc:raise StopSession('Pcap file not yet complete/valid: '+str(exc)) from exc
    out=[x for x in packets if isinstance(x['json'],dict) and x['direction']=='PC_TO_DEVICE' and x['json'].get('session')==session and x['json'].get('request')==request and x['json'].get('type')=='STOP']
    incoming=[x for x in packets if isinstance(x['json'],dict) and x['direction']=='DEVICE_TO_PC' and x['json'].get('session')==session and x['json'].get('request')==request and x['json'].get('authority')=='STOPPED' and x['json'].get('state')=='IDLE' and x['json'].get('mode')=='VOICE' and x['json'].get('active')==0 and x['json'].get('token')=='']
    if not out or not incoming:raise StopSession('Connectivity STOP not yet captured bidirectionally with full payload; VM blocked')
    if out[0]['timestamp_ns']>incoming[0]['timestamp_ns']:raise StopSession('Pcap clock ordering uncertain; VM blocked')
    result={'host_utc':utc(),'interface':INTERFACE,'filter':FILTER,'session':session,'request':request,'outgoing_index':out[0]['index'],'incoming_index':incoming[0]['index'],'host_visible_RTT_ms':(incoming[0]['timestamp_ns']-out[0]['timestamp_ns'])/1000000,'bytes_seen':meta['bytes'],'scope':'Passive host visibility/valid endpoint/full C1 payload proof only; not app recv or radio-delivery timing'}
    if write:
        with (n/'connectivity_verified.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
        print('PASSIVE CAPTURE VERIFIED: permissions/interface/filter/readable full STOP request + STOPPED response. VM gate may proceed.',flush=True)
    return result

def worker():
    n=P/'network';child=None;root_pid=None;ready=False;stop_sent=False;reason=None;started=time.monotonic();actual=None
    user=pwd.getpwuid(os.getuid()).pw_name
    if os.getuid()==0:raise StopSession('Run worker as normal user; privileged capture drops to that user')
    # Root shell prints its PID, then execs bounded timeout. No user text interpolation.
    argv=['/usr/bin/sudo','-n','--','/bin/sh','-c','printf "%s\\n" "$$"; exec "$@"','voice-passive-capture','/usr/bin/timeout','--foreground','--signal=INT','--kill-after=3',str(SECONDS),'/usr/bin/tcpdump','-Z',user,'-p','-n','-i',INTERFACE,'--time-stamp-type=host','--time-stamp-precision=micro','-s','0','-U','-c',str(PACKETS),'-w',str(n/'traffic.pcap'),FILTER]
    save(n/'spec.json',{'host_utc':utc(),'argv':argv,'interface':INTERFACE,'filter':FILTER,'bounded_seconds':SECONDS,'bounded_packets':PACKETS,'bounded_bytes':MAX_BYTES,'user_after_privilege_drop':user,'scope':'Passive only; no UDP injection/interface reconfiguration'})
    def stop_once():
        nonlocal stop_sent,reason
        if stop_sent:return
        stop_sent=True
        if root_pid is None:reason=reason or 'Missing bounded recorder PID;600s root timeout remains mandatory';return
        # Root timeout forwards INT to tcpdump, allowing pcap flush and drop statistics.
        r=subprocess.run(['/usr/bin/sudo','-n','--','/bin/kill','-INT',str(root_pid)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=3)
        if r.returncode!=0:reason=reason or 'Recorder signal failed; preserve error and rely on hard600s bound: '+r.stdout.decode(errors='replace')
    try:
        with (n/'tcpdump.stderr.log').open('xb') as err:
            child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=err,env={**os.environ,'LC_ALL':'C'})
            sel=selectors.DefaultSelector();sel.register(child.stdout,selectors.EVENT_READ)
            os.set_blocking(child.stdout.fileno(),False);data=b'';wait=time.monotonic()
            while b'\n' not in data and time.monotonic()-wait<5:
                if sel.select(timeout=.1):
                    chunk=os.read(child.stdout.fileno(),64)
                    if not chunk:break
                    data+=chunk
            sel.close();line=data.split(b'\n',1)[0].strip()
            if b'\n' not in data or not line.isdigit() or int(line)<=1:raise StopSession('Recorder PID/permission handshake failed within5s')
            root_pid=int(line);save(n/'process.json',{'host_utc':utc(),'sudo_pid':child.pid,'bounded_timeout_pid':root_pid})
            while child.poll() is None:
                now=time.monotonic();file=n/'traffic.pcap'
                if not ready:
                    try:
                        if file.is_file():
                            with file.open('rb') as f:data=f.read(24)
                            meta=header(data) if len(data)>=24 else {'pending_first_packet_flush':True}
                            log=(n/'tcpdump.stderr.log').read_text(errors='replace')
                            if 'listening on '+INTERFACE in log:
                                save(n/'ready.json',{'host_utc':utc(),'interface':INTERFACE,'filter':FILTER,'pcap_header':meta,'scope':'Actual open/filter/output permission proof; C1 full packets still required before VM'})
                                ready=True
                    except ValueError:pass
                    if not ready and now-started>7:raise StopSession('Capture header/listening/output permission not ready within7s')
                if file.exists() and file.stat().st_size>MAX_BYTES:
                    reason='64MiB packet evidence limit exceeded';latch(P,'UDP/capture',reason);stop_once()
                if (n/'stop_request.json').exists():stop_once()
                save(n/'live.json',{'host_utc':utc(),'ready':ready,'session_aborted':(P/'ABORT.json').exists(),'recorder_alive':True})
                time.sleep(.1)
            actual=child.returncode
            if not (n/'stop_request.json').exists():reason=reason or 'Recorder ended before operator cleanup (exit='+str(actual)+'); no retry'
            if actual not in (0,130):reason=reason or 'Recorder non-normal actual exit='+str(actual)
    except BaseException as exc:
        reason=type(exc).__name__+': '+str(exc);latch(P,'UDP/capture',reason)
        if child is not None and child.poll() is None:
            try:stop_once()
            except BaseException as stop_error:reason+='; cleanup signal error='+str(stop_error)
    finally:
        if child is not None and child.poll() is None:
            try:child.wait(timeout=4)
            except subprocess.TimeoutExpired:reason=(reason or '')+'; recorder still bounded by root600s timeout; no forced retry'
        actual=None if child is None else child.poll()
        if reason:latch(P,'UDP/capture',reason)
        log=(n/'tcpdump.stderr.log').read_text(errors='replace') if (n/'tcpdump.stderr.log').exists() else ''
        drops=re.search(r'(\d+) packets dropped by kernel',log)
        if not reason and (not drops or int(drops[1])!=0):reason='Missing/nonzero kernel capture-drop statistics';latch(P,'UDP/capture',reason)
        file=n/'traffic.pcap';closed=actual is not None
        save(n/'end.json',{'host_utc':utc(),'actual_exit':actual,'reason':reason,'closed':closed,'operator_stop_requested':(n/'stop_request.json').exists(),'kernel_drops':None if not drops else int(drops[1]),'bytes':file.stat().st_size if file.exists() else None,'sha256':sha(file) if file.exists() and closed else None,'scope':'Raw recorder exit/drop status retained; does not reclassify prior campaign ABORT'})
    if reason:raise SystemExit(2)

def start():
    n=P/'network';n.mkdir(exist_ok=False)
    interface=json.loads((P/'home_ready.json').read_text())['wifi_device']
    if interface!=INTERFACE:raise StopSession('Interface mismatch; no automatic remap')
    if subprocess.check_output(['nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',INTERFACE],text=True).strip()!='wheelchair-b-lite':raise StopSession('Capture must start on verified device AP before connectivity STOP')
    if subprocess.run(['/usr/bin/sudo','-n','-v'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=3).returncode!=0:raise StopSession('Capture privileges not available; VM remains disconnected')
    with (n/'supervisor.log').open('xb') as log:
        proc=subprocess.Popen([sys.executable,'-B','-u',str(Path(__file__).resolve()),'worker'],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
    save(n/'launch.json',{'host_utc':utc(),'supervisor_pid':proc.pid,'interface':interface,'filter':FILTER})
    began=time.monotonic()
    while time.monotonic()-began<9:
        if (P/'ABORT.json').exists() or proc.poll() is not None:raise StopSession('Capture startup failed; preserve network logs, no retry')
        if (n/'ready.json').exists() and (n/'live.json').exists():require_capture(P);print('PASSIVE UDP CAPTURE READY on wlo1; endpoint192.168.4.1:8765, full payload, fixed600s. Now connectivity STOP.',flush=True);return
        time.sleep(.05)
    raise StopSession('Capture readiness deadline; VM blocked, use cleanup, no retry')

def stop():
    n=P/'network'
    if not n.exists():print('No recorder launched; nothing to stop.');return
    if not (n/'end.json').exists():
        try:
            with (n/'stop_request.json').open('x') as f:json.dump({'host_utc':utc(),'operator':'VM disconnected; PC/A/B ended; stop recorder without retry'},f)
        except FileExistsError:pass
        began=time.monotonic()
        while not (n/'end.json').exists() and time.monotonic()-began<9:time.sleep(.1)
    if not (n/'end.json').exists():raise StopSession('Recorder cleanup not confirmed; hard600s timeout remains. Keep VM OFF; preserve logs.')
    end=json.loads((n/'end.json').read_text());print('PASSIVE CAPTURE CLOSED:',json.dumps(end),flush=True)
    if not end['closed'] or end['reason']:raise StopSession('Recorder ended incompletely; raw status retained, no retry')

if __name__=='__main__':
    try:
        cmd=sys.argv[1] if len(sys.argv)==2 else ''
        if cmd=='start':start()
        elif cmd=='worker':worker()
        elif cmd=='stop':stop()
        elif cmd=='verify-stop':
            began=time.monotonic()
            while True:
                try:verify_stop(P,write=True);break
                except StopSession:
                    if time.monotonic()-began>=1:raise
                    time.sleep(.05) # file-drain wait only, NEVER a UDP retry
        else:raise SystemExit('Use start | worker | verify-stop | stop')
    except BaseException as exc:
        if not (isinstance(exc,SystemExit) and exc.code in (0,None)):latch(P,'UDP/capture',type(exc).__name__+': '+str(exc))
        raise
