#!/usr/bin/env python3
"""Operator-only Bridge console/first-trace capture, VM physically disconnected.
--decode-log is file-only. No flash/reset/motion commands. Newline prelude is
used only for mode hand and trace arm. No automatic retry or re-arm.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import re
import select
import struct
import sys
import tempfile
import time

ANSI=re.compile(r'\x1b\[[0-9;]*[A-Za-z]')
class StartupMonitor:
    """Bounded raw-stream detector; panic need not end with a newline."""
    def __init__(self):
        self.tail=''
        self.reason=None
    def feed(self,data):
        self.tail=(self.tail+data.decode(errors='replace'))[-32768:]
        text=ANSI.sub('',self.tail)
        m=re.search(r'A stack overflow in task\s+([A-Za-z0-9_]+)(?=\s)',text)
        if m:self.reason='Startup panic: FreeRTOS stack overflow task='+m[1]
        elif 'Guru Meditation Error' in text or "panic'ed" in text or 'abort() was called' in text:
            self.reason='Startup panic/abort detected in raw console'
        elif len(re.findall(r'rst:0x[0-9a-fA-F]+\s+\(SW_CPU_RESET\)',text))>=2:
            self.reason='Startup reset loop: repeated complete SW_CPU_RESET records'
        if self.reason:raise RuntimeError(self.reason+'; keep VM OFF; no retry')

class Collector:
    def __init__(self,schema):
        self.schema=schema
        self.words={}
        self.hash=None
        self.done=False
        self.record=None
    def line(self,line):
        line=ANSI.sub('',line)
        m=re.search(r'BT_BEGIN version=([0-9a-fA-F]+) words=(\d+) hash=([0-9a-fA-F]+)',line)
        if m:
            if self.hash is not None:raise ValueError('Duplicate BEGIN; preserve raw evidence')
            assert int(m[1],16)==self.schema['version'] and int(m[2])==len(self.schema['fields'])
            self.hash=int(m[3],16)
        m=re.search(r'BT_DATA (\d+)((?: [0-9a-fA-F]{8})+)',line)
        if m:
            assert self.hash is not None,'DATA without BEGIN'
            first=int(m[1]);words=[int(x,16) for x in m[2].split()]
            assert first%8==0 and len(words)==min(8,len(self.schema['fields'])-first)
            for offset,word in enumerate(words,first):
                assert offset<len(self.schema['fields']) and offset not in self.words,'Duplicate/out-of-range DATA'
                self.words[offset]=word
        m=re.search(r'BT_END hash=([0-9a-fA-F]+)',line)
        if m:
            assert self.hash is not None and int(m[1],16)==self.hash
            assert set(self.words)==set(range(len(self.schema['fields']))),'Incomplete DATA'
            raw=struct.pack('<'+'I'*len(self.words),*(self.words[i] for i in range(len(self.words))))
            h=2166136261
            for b in raw:h=((h^b)*16777619)&0xffffffff
            assert h==self.hash,'Trace checksum mismatch'
            self.record=dict(zip(self.schema['fields'],(self.words[i] for i in range(len(self.words)))))
            assert self.record['version']==self.schema['version']
            self.done=True
        return self.done

def decode(path,schema):
    c=Collector(schema)
    for line in path.read_text(errors='replace').splitlines():c.line(line)
    assert c.done,'No complete first-event trace; do not infer reason'
    return c.record

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--decode-log',type=Path)
    p.add_argument('--port')
    p.add_argument('--session',type=Path)
    p.add_argument('--vm-off-confirmed',action='store_true')
    a=p.parse_args();m=json.loads(a.manifest.read_text());schema=m['bridge_trace']
    if a.decode_log:
        print(json.dumps(decode(a.decode_log,schema),indent=2));return
    if not a.port or not a.session or not a.vm_off_confirmed:
        p.error('Console requires --port --session --vm-off-confirmed; VM physically disconnected')
    # Import only in operator mode; tests/decoding never open a serial port.
    import serial
    a.session.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='incident_',dir=a.session))
    raw_path=out/'console.log';events=[];status='IN PROGRESS';record=None
    c=Collector(schema);startup=StartupMonitor();s=serial.Serial(port=None,baudrate=115200,timeout=0)
    s.dtr=False;s.rts=False;s.port=a.port
    started=time.monotonic();mode_at=None;mode_ok=False;arm_at=None;armed=False
    carry=b''
    def send(line,raw):
        wire=('\n'+line+'\n').encode();n=s.write(wire);s.flush()
        e={'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_s':time.monotonic()-started,
           'command':line,'bytes':n,'hex':wire.hex()};events.append(e)
        raw.write(('\nLOCAL_TX '+json.dumps(e)+'\n').encode());raw.flush()
        assert n==len(wire),'Partial TX; no retry'
    try:
        s.open();print('VM OFF / Hand released Neutral. Evidence:',out,flush=True)
        with raw_path.open('wb') as raw:
            while True:
                now=time.monotonic();data=s.read(4096)
                if data:
                    raw.write(data);raw.flush();startup.feed(data);carry+=data
                    while b'\n' in carry:
                        line,carry=carry.split(b'\n',1);line=line.decode(errors='replace');print(line,flush=True)
                        clean=ANSI.sub('',line)
                        if c.line(line):record=c.record;status='FIRST INCIDENT TRACE COMPLETE; diagnostic only, powered blocked';break
                        if 'MODE_RESULT' in clean and mode_at is not None and not mode_ok:
                            assert re.search(r'request=\d+ outcome=10 selected=1 state=0\b',clean),'Mode rejected; no retry'
                            mode_ok=True
                            print('HAND ACK received. Start Terminal A capture; when it shows READY, press Enter HERE once. VM stays OFF; no dead-man press.',flush=True)
                        if 'BT_ARM result=' in clean:
                            assert 'BT_ARM result=1 ' in clean,'Arm rejected; preserve evidence, no retry'
                            armed=True;print('Armed. Keep released Neutral. First incident retained automatically; max120s, no quick reaction needed.',flush=True)
                    if record is not None:break
                if mode_at is None and now-started>=5:
                    send('mode hand',raw);mode_at=now
                if mode_at is not None and not mode_ok and now-mode_at>5:
                    raise RuntimeError('No actual HAND ACK within5s; no retry')
                if mode_ok and arm_at is None and select.select([sys.stdin],[],[],0)[0]:
                    line=sys.stdin.readline()
                    if not line:raise RuntimeError('Operator input closed before arm')
                    assert not line.strip(),'Only Enter accepted after Terminal A READY'
                    send('trace arm',raw);arm_at=now
                if arm_at is not None:
                    if not armed and now-arm_at>5:raise RuntimeError('No ARM ACK; no retry')
                    if now-arm_at>=120:
                        status='NO COMPLETE INCIDENT WITHIN120s; preserve evidence, no retry/powered continuation';break
                if now-started>300:raise RuntimeError('Setup deadline300s; stop diagnostic')
                time.sleep(.02)
    except KeyboardInterrupt:
        status='FAIL/INTERRUPTED by operator; VM OFF; preserve original status'
    except Exception as e:
        status='FAIL: '+str(e)
    finally:
        s.close()
        if record is not None:(out/'first_incident.json').write_text(json.dumps(record,indent=2)+'\n')
        files={f.name:{'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in out.iterdir() if f.is_file()}
        (out/'result.json').write_text(json.dumps({'status':status,'manifest_sha256':hashlib.sha256(a.manifest.read_bytes()).hexdigest(),
            'port':a.port,'VM_physically_disconnected_operator_confirmation':True,'elapsed_s':time.monotonic()-started,
            'startup_failure':startup.reason,
            'commands':events,'files':files,'limits':'No physical timing/acceptance; Bridge clocks vs central beacon labeled separately. No flash/reset/motion command.'},indent=2)+'\n')
        print(status,'Evidence:',out,flush=True)
        print('Keep VM OFF. Let Terminal A finish; retain all evidence. No powered operation.',flush=True)

if __name__=='__main__':main()
