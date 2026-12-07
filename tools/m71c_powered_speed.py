#!/usr/bin/env python3
"""M7.1C-B user-operated powered speed bench. inspect/decode/decode-trace are offline.
No flash/reset/halt. Hardware actions require an explicit serial; movement also
requires source-protection and stationary confirmations. One bounded run only.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import m71_calibration as execution
import m71b_speed as speed

require = execution.require
PROFILE = 'M7_Dual_Wheel_Speed_Powered_Bench'
VERSION = 0x70103
SIZE = 336
TRACE_CAPACITY, RECORD_SIZE, TRACE_SIZE = 232, 144, 33472
SYMBOLS = {'g_m71c_input':20,'g_m71c_status':SIZE,'g_m71c_snapshot':SIZE,
           'g_m71c_snapshot_request':4,'g_m71c_trace':TRACE_SIZE}
SPEED_FIELDS = ('delta_counts','rpm','linear_mps','timestamp_ms','interval_ms','sample_count',
                'valid','fresh','status','age_ms','reserved')
META_FIELDS = ('init_state','trace_generation','trace_count','trace_complete',
               'trace_capacity','trace_period_ms','trace_dropped','reserved')
TRACE_FIELDS = ('version','profile_id','allow_vm','publish_seq','generation','run_sequence','count','complete',
                'capacity','period_ms','start_ms','end_ms','termination_ms','termination_reason','dropped','reserved')

def inspect(elf):
    require(elf.is_file() and elf.name == f'STM32_GPIO_Register_{PROFILE}.elf','Select exact new powered-speed ELF')
    configs = ET.parse(execution.transport.PROJECT/'.cproject').findall('./storageModule/cconfiguration')
    found = [c for c in configs if c.find('storageModule').get('name') == PROFILE]
    require(len(found) == 1,'Missing/ambiguous powered speed profile')
    values = [v.get('value') for v in found[0].findall('.//listOptionValue')]
    require(values.count('M7_BENCH_ALLOW_VM=1') == values.count('M7_PROFILE_ID=2') ==
            values.count('STM32_M7_POWERED_SPEED_BENCH=1') == 3,'Profile/permission mismatch')
    text = subprocess.check_output([execution.transport.find_tool('arm-none-eabi-nm'),'-S','--defined-only',str(elf)],text=True)
    symbols = {}
    for line in text.splitlines():
        words = line.split()
        if len(words) == 4 and words[3] in SYMBOLS:
            address,size = int(words[0],16),int(words[1],16)
            require(size == SYMBOLS[words[3]] and address % 4 == 0 and
                    0x20000000 <= address and address+size <= 0x20020000,'Symbol size/range mismatch')
            symbols[words[3]] = address
    require(set(symbols) == set(SYMBOLS),'Missing powered speed symbols')
    return {'elf':str(elf),'elf_sha256':hashlib.sha256(elf.read_bytes()).hexdigest(),'profile':PROFILE,
            'profile_id':3,'profile_vm':1,'symbols':symbols,'symbols_hex':{k:hex(v) for k,v in symbols.items()}}

def decode_speed(raw, offset):
    s = dict(zip(SPEED_FIELDS,struct.unpack_from('<qff8I',raw,offset)))
    require(s['valid'] in (0,1) and s['fresh'] in (0,1) and s['status'] < len(speed.STATUSES),'Bad speed flags/status')
    if s['valid']:
        require(s['fresh'] == 1 and s['status'] == 2 and s['interval_ms'] > 0 and
                math.isfinite(s['rpm']) and math.isfinite(s['linear_mps']),'Bad valid speed')
    else:
        require(math.isnan(s['rpm']) and math.isnan(s['linear_mps']),'Invalid speed must carry NaN')
        s['rpm'] = s['linear_mps'] = None
    s['status_name'] = speed.STATUSES[s['status']]
    return s

def validate(data, info=None):
    require((data['version'],data['profile_id'],data['allow_vm']) == (VERSION,3,1),
            'Wrong powered-speed ABI/profile/VM; no writes')

def decode(raw):
    require(len(raw) == SIZE,'Require complete336-byte powered speed frame')
    d = execution.decode(raw[:208]);validate(d)
    d.update(right_a=decode_speed(raw,208),left_b=decode_speed(raw,256))
    d.update(zip(META_FIELDS,struct.unpack_from('<8I',raw,304)))
    return d

def phase(d):
    if d['state'] == 3:return 'FAULT'
    if d['state'] == 2 and d['running'] == 1:return 'RUNNING'
    if d['state'] == 1:return 'ARMED'
    if d['run_ended']:
        elapsed = (d['tick_ms']-d['run_end_ms']) & 0xffffffff
        if elapsed < 100:return 'POST_TERMINATION_LT_WINDOW'
        if elapsed < 0x80000000:return 'POST_TERMINATION_WINDOW_ELAPSED'
        return 'AMBIGUOUS_TIME'
    return 'BOOT_OR_IDLE'

def healthy(d):
    validate(d)
    require(d['init_state'] == 1 and all(d[k] == 0 for k in
            ('faults','motor_faults','a_error','b_error','a_faults','b_faults')) and
            d['a_valid'] == d['b_valid'] == 1,'Encoder/motor/platform fault')

def idle(d):
    healthy(d)
    require(all(d[k] == 0 for k in ('state','enabled','running','compare_a','compare_b','active_motor')),
            'Not commanded disabled/zero compares; no automatic re-arm')

def decode_trace(raw, allow_incomplete=False):
    require(len(raw) >= 64,'Missing trace header')
    h = dict(zip(TRACE_FIELDS,struct.unpack_from('<16I',raw)))
    validate(h)
    require(h['publish_seq'] != 0 and not h['publish_seq'] & 1 and h['generation'] != 0 and
            0 < h['count'] <= TRACE_CAPACITY and h['capacity'] == TRACE_CAPACITY and h['period_ms'] == 20 and
            h['complete'] in (0,1) and (allow_incomplete or h['complete'] == 1),'Trace incomplete or bad publication/header')
    require(len(raw) == 64+h['count']*RECORD_SIZE,'Trace length/count mismatch')
    records = []
    for i in range(h['count']):
        offset = 64+i*RECORD_SIZE
        r = dict(zip(('tick_ms','state','active_motor','run_sequence','termination_reason','faults','compare_a','compare_b',
                      'position_a','position_b'),struct.unpack_from('<8I2q',raw,offset)))
        require(r['run_sequence'] == h['run_sequence'],'Mixed run generations')
        r['right_a'] = decode_speed(raw,offset+48);r['left_b'] = decode_speed(raw,offset+96)
        r['phase'] = 'RUNNING' if r['state'] == 2 else 'FAULT' if r['state'] == 3 else 'OUTPUTS_NOT_RUNNING'
        elapsed = (r['tick_ms']-h['termination_ms']) & 0xffffffff
        if r['state'] == 0 and (h['complete'] or h['termination_reason']) and elapsed < 0x80000000:
            r['since_termination_ms'] = elapsed
            r['phase'] = 'POST_TERMINATION_LT_WINDOW' if elapsed < 100 else 'POST_TERMINATION_WINDOW_ELAPSED'
        records.append(r)
    return {'header':h,'records':records,'verification':'OBSERVATION ONLY; no independent RPM or hardware PASS'}

class Probe(execution.Probe):
    # Reuse serialized CLI HOTPLUG calls, bounded timeout, upload and latency logs.
    def write(self, address, value):
        base = self.symbols['g_m71c_input']
        require(address in (*range(base,base+20,4),self.symbols['g_m71c_snapshot_request']) and
                type(value) is int and 0 <= value <= 0xffffffff,'Write outside mailbox/capture allowlist')
        self.call('-w32',hex(address),hex(value))

    def guard(self):
        identity = struct.unpack('<3I',self.read(self.symbols['g_m71c_status'],12))
        require(identity == (VERSION,3,1),'Wrong live firmware identity; no writes')

    def capture(self, label, stationary=False):
        self.guard()
        cap,snap = self.symbols['g_m71c_snapshot_request'],self.symbols['g_m71c_snapshot']
        identifier = ((self.word(cap)+1)&0xffffffff) or 1
        self.write(cap,identifier)
        for _ in range(4):
            before = self.word(snap+148)
            if before == 0 or before & 1:continue
            raw = self.read(snap,SIZE)
            after = self.word(snap+148)
            # Check seq BEFORE AND AFTER the complete multiword read.
            if before != after or struct.unpack_from('<I',raw,148)[0] != before:continue
            d = decode(raw)
            if d['snapshot_id'] != identifier:continue
            report = {**self.info,'label':label,'status':d,'phase':phase(d),
                      'human_stationary_confirmed':stationary,'verification':'OBSERVATION ONLY; pending evidence review'}
            (self.folder/(label+'.bin')).write_bytes(raw)
            (self.folder/(label+'.json')).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
            print(json.dumps({'label':label,'tick_ms':d['tick_ms'],'phase':phase(d),
                              'right_rpm':d['right_a']['rpm'],'left_rpm':d['left_b']['rpm']}),flush=True)
            return d
        raise RuntimeError('No coherent frozen snapshot; no automatic motion retry')

    def trace(self, allow_incomplete=False):
        self.guard()
        address = self.symbols['g_m71c_trace']
        first = self.read(address,64)
        h = dict(zip(TRACE_FIELDS,struct.unpack('<16I',first)));validate(h)
        require(h['publish_seq'] != 0 and not h['publish_seq'] & 1 and h['generation'] != 0 and
                0 < h['count'] <= TRACE_CAPACITY and h['capacity'] == TRACE_CAPACITY and
                (h['complete'] == 1 or allow_incomplete),'Trace is not complete; wait after termination; never reset to hide data')
        raw = self.read(address,64+h['count']*RECORD_SIZE)
        last = self.read(address,64)
        require(first == raw[:64] == last,'Trace changed during upload; no coherent evidence')
        result = decode_trace(raw,allow_incomplete)
        (self.folder/'trace.bin').write_bytes(raw)
        (self.folder/'trace.json').write_text(json.dumps({**self.info,**result},indent=2,allow_nan=False)+'\n')
        print(json.dumps({'trace_generation':h['generation'],'records':h['count'],'complete':h['complete'],'dropped':h['dropped']}),flush=True)
        return result

def operate(p, action, duration=100, duty=200, protection=False, stationary=False,
            captures=3, interval_ms=0, stop_after_capture=0, label='capture', allow_incomplete=False):
    require(action in ('boot','capture','stop','trace',*execution.MOTIONS),'Unknown/BOTH action')
    require(type(captures) is int and 1 <= captures <= 8 and type(interval_ms) is int and 0 <= interval_ms <= 1000,
            'captures1..8, interval-ms0..1000')
    require(type(stop_after_capture) is int and 0 <= stop_after_capture <= captures,'Invalid STOP capture index')
    if action in execution.MOTIONS:
        execution.parameters(duration,duty)
        require(protection and stationary,'Source-protection and physical stationary confirmations required BEFORE access')
    if action == 'trace':return p.trace(allow_incomplete)
    if action in ('boot','capture'):
        d = p.capture('boot' if action == 'boot' else label,stationary)
        if action == 'boot':
            idle(d)
            require(struct.unpack('<5I',p.read(p.symbols['g_m71c_input'],20)) == (1,0,100,200,0),'Not untouched boot mailbox')
        return d
    p.guard()  # Validate firmware before any cleanup-capable operation.
    base = p.symbols['g_m71c_input']
    if action == 'stop':
        p.write(base,1)  # Independent of healthy encoder/speed and source confirmation.
        d = p.capture('stop_after')
        require(d['state'] in (0,3) and all(d[k] == 0 for k in ('enabled','running','compare_a','compare_b','active_motor')),
                'Safe commanded state not observed; use physical power cut')
        return d
    try:
        before = p.capture('before',True);idle(before)
        require(before['trace_generation'] == 0 or before['trace_complete'] == 1,'Prior trace still active; no new run')
        seq = before['last_sequence']+1
        require(seq+1 <= 0xffffff,'Sequence exhausted; no wrap/retry')
        code,a,b = execution.MOTIONS[action];request = ((seq+1)<<8)|code
        p.write(base+16,0);p.write(base+8,duration);p.write(base+12,duty);p.write(base+16,request)
        p.write(base,0);p.write(base+4,(seq<<8)|1)
        armed = p.capture('armed');healthy(armed)
        require(armed['state'] == 1 and armed['enabled'] == 1 and armed['running'] == 0 and
                armed['compare_a'] == armed['compare_b'] == 0 and armed['acknowledged'] == ((seq<<8)|1),
                'ENABLE acknowledgement failed; no motion sent')
        remaining = (armed['enable_deadline_ms']-armed['tick_ms'])&0xffffffff
        require(duration <= remaining <= 5000,'Insufficient unchanged5000ms lease; no run sent')
        p.write(base+4,request)  # Exactly one bounded run, never an automatic repeat.
        for i in range(1,captures+1):
            if i > 1 and interval_ms:time.sleep(interval_ms/1000)
            d = p.capture(f'observe_{i:02}')
            healthy(d)
            require(d['acknowledged'] == request and d['run_sequence'] == seq+1 and d['duration_ms'] == duration and
                    d['requested_duty'] == duty and d['requested_motor'] == (1 if a else 2) and
                    d['requested_direction'] == (a or b),'Run rejected/metadata mismatch')
            if i == stop_after_capture:
                p.write(base,1)
                stopped = p.capture('active_stop_after')
                require(stopped['state'] in (0,3) and all(stopped[k] == 0 for k in
                        ('enabled','running','compare_a','compare_b','active_motor')),
                        'STOP terminal output state not observed; use physical power cut')
        print('One run submitted. Download its completed on-target trace before another run. CLI captures may miss RUNNING.',flush=True)
    except BaseException:
        try:p.write(base,1)
        except (RuntimeError,OSError,subprocess.SubprocessError):print('STOP cleanup failed; use physical power cut.',flush=True)
        raise

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('inspect','decode','decode-trace','boot','capture','stop','trace',*execution.MOTIONS))
    parser.add_argument('--elf',type=Path);parser.add_argument('--sn');parser.add_argument('--binary',type=Path)
    parser.add_argument('--duration-ms',type=int,default=100);parser.add_argument('--duty-permille',type=int,default=200)
    parser.add_argument('--captures',type=int,default=3);parser.add_argument('--interval-ms',type=int,default=0)
    parser.add_argument('--stop-after-capture',type=int,default=0);parser.add_argument('--label',default='capture')
    parser.add_argument('--source-protection-confirmed',action='store_true');parser.add_argument('--stationary-confirmed',action='store_true')
    parser.add_argument('--allow-incomplete',action='store_true')
    args = parser.parse_args()
    if args.action in ('decode','decode-trace'):
        require(args.binary is not None,'Supply --binary')
        data = decode(args.binary.read_bytes()) if args.action == 'decode' else decode_trace(args.binary.read_bytes(),args.allow_incomplete)
        print(json.dumps(data,indent=2,allow_nan=False));return
    if args.action in execution.MOTIONS:
        execution.parameters(args.duration_ms,args.duty_permille)
        require(args.source_protection_confirmed and args.stationary_confirmed,'Powered command blocked before inspection/access: missing confirmations')
    require(1 <= args.captures <= 8 and 0 <= args.interval_ms <= 1000 and 0 <= args.stop_after_capture <= args.captures,'Invalid capture options')
    require(re.fullmatch(r'[A-Za-z0-9_-]{1,48}',args.label) is not None,'Simple capture label required')
    elf = (args.elf or execution.transport.PROJECT/PROFILE/f'STM32_GPIO_Register_{PROFILE}.elf').resolve()
    info = inspect(elf)
    if args.action == 'inspect':print(json.dumps(info,indent=2));return
    require(bool(args.sn),'Select explicitly verified ST-LINK serial')
    with execution.serial_lock(args.sn):
        folder = Path(tempfile.mkdtemp(prefix='m71c_'+args.action+'_'))
        (folder/'elf_info.json').write_text(json.dumps(info,indent=2)+'\n');print('Evidence:',folder,flush=True)
        try:
            operate(Probe(args.sn,info,folder),args.action,args.duration_ms,args.duty_permille,
                    args.source_protection_confirmed,args.stationary_confirmed,args.captures,args.interval_ms,
                    args.stop_after_capture,args.label,args.allow_incomplete)
        finally:print('Evidence:',folder,flush=True)
if __name__ == '__main__':
    try:main()
    except (RuntimeError,OSError,ValueError,subprocess.SubprocessError) as exc:raise SystemExit(str(exc))
