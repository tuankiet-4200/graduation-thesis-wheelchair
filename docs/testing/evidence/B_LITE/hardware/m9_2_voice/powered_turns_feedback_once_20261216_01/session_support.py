"""Operator-only continuation interlock; pure checks reused by B/A/C. No device IO."""
from pathlib import Path
import datetime,json,os,re,sys,time
ROOT=Path('/home/kietnt/Projects/graduation-thesis-wheelchair')
sys.path.insert(0,str(ROOT/'tools'))
import b2_hardware as hw
from bridge_first_incident import StartupMonitor

class StopSession(RuntimeError):pass

def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(path,value):
    path=Path(path);tmp=path.with_name(path.name+'.tmp')
    tmp.write_text(json.dumps(value)+'\n');os.replace(tmp,path)
def latch(root,actor,reason):
    try:
        with (Path(root)/'ABORT.json').open('x') as f:json.dump({'host_utc':utc(),'actor':actor,'reason':str(reason)},f);f.write('\n')
    except FileExistsError:pass

def powersave_disabled(value):
    return bool(re.fullmatch(r'(?:2(?:\s*\(\s*disabled?\s*\))?|disabled?)',value.strip().lower()))

def preack_summary(raw):
    text=raw.decode(errors='replace')
    return dict(bytes=len(raw),non_ascii_bytes=sum(b>=128 for b in raw),nul_bytes=raw.count(b'\0'),
        ROM_headers=text.count('ets Jul 29 2019'),truncated_rst_ets=text.count('rst:ets Jul 29 2019'),
        complete_resets=re.findall(r'rst:0x[0-9a-fA-F]+\s+\([^\r\n)]+\)',text),
        ELF_prefixes=re.findall(r'ELF file SHA256:\s*([0-9a-fA-F]+)',text),
        boot_ids=re.findall(r'B_LITE_BRIDGE wire3 boot=([0-9a-fA-F]+)',text),
        scope='Pre-ACK bytes only; fragments are not physical reset counts. Root cause unproven.')

class ConsoleGuard:
    ACK=re.compile(rb'MODE_RESULT request=(\d+) outcome=(\d+) selected=(\d+) state=(\d+) session=([0-9a-fA-F]{16})(?![0-9a-fA-F])(?:\r?\n)')
    def __init__(self):
        self.startup=StartupMonitor();self.tail=b'';self.received=0
        self.sent=False;self.ack=None;self.ack_end=None
    def command_sent(self):self.sent=True;self.tail=b''
    def postcheck(self,data):
        self.tail=(self.tail+data)[-32768:]
        if re.search(rb'ets Jul|rst:|POWERON_RESET|SW_CPU_RESET|B_LITE_BRIDGE wire3 boot=|ELF file SHA256:|Guru Meditation|panic.ed|abort\(\) was called|stack overflow',self.tail,re.I):
            raise StopSession('Unexpected reset/boot/panic evidence AFTER actual VOICE ACK')
        for m in self.ACK.finditer(self.tail):
            if int(m[3])!=4 or int(m[2])!=10:raise StopSession('Mode loss/refusal after ACK')
    def feed(self,data):
        self.received+=len(data)
        if self.ack is not None:self.postcheck(data);return None
        self.startup.feed(data)  # Panic/complete reset-loop still fails before ACK.
        self.tail=(self.tail+data)[-32768:]
        for m in re.finditer(rb'ELF file SHA256:\s*([0-9a-fA-F]+)',self.tail):
            if len(m[1])>=8 and not b'1becc5d0163447f526b5f36bd41b5a0db62ce95861bd9b879d5f3e4cd33ed348'.startswith(m[1]):
                raise StopSession('Wrong captured RF4 ELF identity')
        if not self.sent:return None
        m=self.ACK.search(self.tail)
        if m is None:return None
        request,outcome,selected,state=map(int,m.groups()[:4])
        if (outcome,selected,state)!=(10,4,0):raise StopSession('Actual VOICE mode request refused')
        self.ack={'request':request,'outcome':outcome,'selected':selected,'state':state,'session':m[5].decode(),'host_utc':utc()}
        self.ack_end=self.received-len(self.tail)+m.end()
        remaining=self.tail[m.end():];self.tail=b'';self.postcheck(remaining)
        return self.ack

def complete_rows(path,limit=131072):
    with Path(path).open('rb') as f:
        size=f.seek(0,2);start=max(0,size-limit);f.seek(start);raw=f.read()
    if start:raw=raw.split(b'\n',1)[-1]
    # Concurrent append can leave an unfinished last line; never hide a malformed completed line.
    lines=raw.split(b'\n')[:-1]
    return [json.loads(line) for line in lines if line]

def age(stamp,now=None):
    now=now or datetime.datetime.now(datetime.timezone.utc)
    return (now-datetime.datetime.fromisoformat(stamp)).total_seconds()

def check_console(root):
    root=Path(root)
    if (root/'ABORT.json').exists():raise StopSession('ABORT latched: '+(root/'ABORT.json').read_text())
    if (root/'console_ended.json').exists():raise StopSession('Bridge console ended')
    live=json.loads((root/'console_live.json').read_text())
    if not live.get('ACK') or not 0<=age(live['host_utc'])<=1:raise StopSession('Console ACK/heartbeat stale')
    if (root/'network/ready.json').exists():
        from packet_capture import require_capture
        require_capture(root)
    ack=json.loads((root/'mode_results.jsonl').read_text())
    if (ack['outcome'],ack['selected'],ack['state'])!=(10,4,0):raise StopSession('Fresh actual VOICE ACK missing')

def check_sample(row,allow_command=0):
    s=row['snapshot'];d=row['diagnostics']
    if (s['version'],s['profile'],s['initialized'],d['version'],d['ack'])!=(0xB2000003,2,1,0xB2D20002,s['ack']):raise StopSession('Snapshot/companion schema/profile/ACK mismatch')
    why=hw.safe_snapshot(s,'powered',0xB2000003)
    if why:raise StopSession(why)
    if d['selected']!=4:raise StopSession('Live mode loss')
    if s['faults'] or s['icr_fault'] or s['first_valid']:raise StopSession('Fault/FIRST_FAULT; preserve, no clear/reset')
    if not s['feedback_valid']:raise StopSession('Invalid motor feedback')
    if s['command'] not in (0,allow_command):raise StopSession('Unexpected command')
    if not allow_command and any(s[k] for k in ('authorized','intent','drive_permit','stby','ccr1','ccr2','pi_enabled_mask')):raise StopSession('Authority/output before approved confirmed direction')

def live(root,allow_command=0):
    root=Path(root);check_console(root)
    if (root/'capture/manifest.json').exists():raise StopSession('Capture ended')
    rows=complete_rows(root/'capture/snapshots.jsonl',16384)
    if not rows or not 0<=age(rows[-1]['host_utc'])<=1:raise StopSession('Telemetry stale/absent')
    check_sample(rows[-1],allow_command)
    return rows[-1]

def admit(root):
    root=Path(root);last=live(root);s=last['snapshot'];rows=complete_rows(root/'capture/snapshots.jsonl')
    window=[r for r in rows if ((s['tick']-r['snapshot']['tick'])&0xffffffff)<=6000]
    if len(window)<=2 or ((s['tick']-window[0]['snapshot']['tick'])&0xffffffff)<5000:raise StopSession('Need fresh inhibited/settled5s')
    for r in window:
        check_sample(r)
        x=r['snapshot']
        if x['icr_state'] not in (0,1) or not x['output_inhibited'] or x['stationary_ms']<200:raise StopSession('Not inhibited/settled')
    for k in ('starts','icr_starts','generation','uart_errors','parse_errors','overflows','comm_hard'):
        if len({r['snapshot'][k] for r in window})!=1:raise StopSession('Admission counter changed: '+k)
    if not all(0<((b['snapshot']['tick']-a['snapshot']['tick'])&0xffffffff)<=1000 for a,b in zip(window,window[1:])):raise StopSession('Admission telemetry gap')
    return s['tick']

# Campaign-only host evidence policy; no firmware/Voice runtime changes.
STAGES=('left','right')
COMMANDS={'left':3,'right':4}
TARGETS={'left':(30000,-30000),'right':(-30000,30000)}
def stage_state(root):
    root=Path(root);stage=0;command=0
    for i,k in enumerate(STAGES,1):
        if (root/'pc'/k/'started.json').exists():
            stage=i;command=0 if (root/'pc'/k/'settled.json').exists() else COMMANDS[k]
    return stage,command

def campaign_check(root,row,base):
    stage,command=stage_state(root);check_sample(row,command);s=row['snapshot']
    delta=(s['starts']-base['starts'])&0xffffffff
    if delta>stage or delta<max(0,stage-1):raise StopSession('Unexpected/repeated START for current stage')
    if (s['icr_starts']-base['icr_starts'])&0xffffffff!=delta:raise StopSession('START counters disagree')
    if ((s['generation']-base['generation'])&0xffffffff)!=delta:raise StopSession('Unexpected generation')
    for key in ('uart_errors','parse_errors','overflows','comm_hard'):
        if s[key]!=base[key]:raise StopSession('New '+key)
    if s['command']:
        if not stage or delta!=stage or tuple(s[k] for k in ('target_right_millirpm','target_left_millirpm'))!=TARGETS[STAGES[stage-1]]:
            raise StopSession('Unexpected active stage/count/targets')
    if stage and (Path(root)/'pc'/STAGES[stage-1]/'settled.json').exists() and delta!=stage:
        raise StopSession('Stage settled without exact one START')

def budget_remaining(root):
    b=json.loads((Path(root)/'capture_budget.json').read_text())
    return b['fixed_seconds']-age(b['host_utc'])
