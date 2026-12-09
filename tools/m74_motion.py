#!/usr/bin/env python3
"""M7.4C/D isolated motion bench. inspect/geometry/decode/decode-trace are OFFLINE.
Future operator actions only: explicit serial+gates, no flash/reset/halt/retry,
no live geometry/gain writes. Each motion action explicitly ARM+STARTs one run.
"""
import argparse
import csv
import io
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import m71_calibration as transport
require=transport.require
VERSION=0x70401
PROFILES={'logic':('M74_Motion_Logic_Bench',1,0),'powered':('M74_Motion_Powered_Bench',2,1)}
MOTIONS={'FORWARD':(10,1,1),'BACKWARD':(11,-1,-1),'TURN_LEFT':(12,1,-1),'TURN_RIGHT':(13,-1,1)}
SIZE,RECORD_SIZE,HEADER_SIZE,CAPACITY,TRACE_SIZE=528,336,208,300,101008
SIZES={'g_m74_input':28,'g_m74_status':SIZE,'g_m74_snapshot':SIZE,'g_m74_snapshot_request':4,'g_m74_trace':TRACE_SIZE,'g_m74_geometry':64}
HEADER=('version profile_id allow_vm publish_seq snapshot_id init_state geometry_valid powered_geometry_allowed acknowledged last_sequence reject_reason trace_generation trace_count trace_complete trace_dropped trace_acknowledged authorization_generation authorization_deadline_ms run_start_ms run_deadline_ms stop_start_ms min_turn_ms trace_ready geometry_revision step_cycles_max motion_cycles_max pi_cycles_max pi_enable_count_a pi_enable_count_b cycle_counter_available last_pi_ms publish_cycles_max').split()
GEOMETRY=('diameter_right_m diameter_left_m track_m turn_reserve_ms cpr_right cpr_left kind confirmed measured_mask revision reserved0 reserved1').split()
RECORD=('tick_ms state reason pending_result faults request_word run_generation control_dt_ms permit_flags stationary_ms trace_generation sample_gap_ms step_gap_ms step_cycles motion_cycles pi_cycles odom_reason turn_crossed center_signed_m heading_rad turn_start_heading_rad relative_heading_rad crossing_heading_rad final_heading_rad overshoot_rad').split()
WHEEL=('raw_position normalized_position target_rpm measured_rpm p_permille integral_permille logical_duty electrical_duty compare sample_count flags age_ms raw_count error contribution_m').split()
TRACE_HEADER=('version profile_id allow_vm publish_seq generation count complete capacity period_ms start_ms termination_ms end_ms run_generation request_word authorization_generation authorization_deadline_ms duration_ms dropped faults reason geometry_valid powered_geometry_allowed min_turn_ms records_offset header_bytes record_bytes stop_state final_state target_rpm control_ms settle_ms tail_ms').split()

def geometry(raw):
    require(len(raw)==64,'Need64-byte geometry')
    g=dict(zip(GEOMETRY,struct.unpack('<4d8I',raw)))
    require(all(math.isfinite(g[k])for k in GEOMETRY[:4]),'Nonfinite geometry metadata')
    require(g['kind']in(0,1,2)and g['confirmed']in(0,1)and g['measured_mask']&~31==0 and g['revision'] and g['reserved0']==g['reserved1']==0,'Invalid provenance metadata')
    numeric=all(g[k]>0 for k in ('track_m','cpr_right','cpr_left')) and all(2.0**-126<=g[k]<=3.4028234663852886e38 for k in ('diameter_right_m','diameter_left_m')) and 0<=g['turn_reserve_ms']<=4000
    if numeric:numeric=math.isfinite(1.0/g['track_m']) and all(math.isfinite(math.pi*g[d]/g[c]) and math.pi*g[d]/g[c]>0 for d,c in (('diameter_right_m','cpr_right'),('diameter_left_m','cpr_left')))
    powered=numeric and g['kind']==2 and g['confirmed']==1 and bool(g['measured_mask']&1)
    minimum=None
    if numeric:
        v=min(g['diameter_right_m'],g['diameter_left_m'])*math.pi*.5
        value=math.pi*g['track_m']/(4*v)*1000+g['turn_reserve_ms']
        require(math.isfinite(value)and value>0,'Turn calculation overflow');minimum=math.ceil(value)
    return {**g,'numeric_valid':bool(numeric),'powered_ready':bool(powered),'minimum_turn_ms':minimum,'calibration_claim':'Provenance flags/operator configuration only,not independent hardware calibration'}

def identity(d,info=None):
    require(d['version']==VERSION and (d['profile_id'],d['allow_vm'])in((1,0),(2,1)),'Wrong M74 ABI/profile/VM')
    if info:require((d['profile_id'],d['allow_vm'])==(info['profile_id'],info['profile_vm']),'Selected ELF/profile mismatch;no writes')

MONITOR=('state reason status wheel_mask confirmed_mask start_ms trip_ms off_ms cycles cycles_max injection clear_count clear_rejected pi_enabled_mask stationary_ms reserved').split()

def record(raw):
    require(len(raw)==RECORD_SIZE,'Incomplete336-byte record')
    d=dict(zip(RECORD,struct.unpack_from('<18I7d',raw)))
    require(d['state']<=7 and d['reason']<=15 and d['pending_result']<=15 and d['permit_flags']&~127==0,'Invalid motion state/flags')
    require(all(math.isfinite(d[k])for k in RECORD[18:]),'Nonfinite odometry/turn record')
    for i,name in enumerate(('right_a','left_b')):
        w=dict(zip(WHEEL,struct.unpack_from('<2q4f2i6Id',raw,128+i*72)))
        require(all(math.isfinite(w[k])for k in ('target_rpm','p_permille','integral_permille','contribution_m')),'Nonfinite control record')
        if not math.isfinite(w['measured_rpm']):
            require(not w['flags']&4,'Nonfinite valid RPM');w['measured_rpm']=None
        require(-200<=w['logical_duty']<=200 and w['electrical_duty']==(-w['logical_duty']if i==0 else w['logical_duty'])and w['compare']<=160,'Invalid output mapping/range')
        if not d['permit_flags']&1:
            require(w['target_rpm']==w['logical_duty']==w['compare']==0 and not w['flags']&16 and w['integral_permille']==0,'Disabled record retains output')
        d[name]=w
    if not d['permit_flags']&1:require(not d['permit_flags']&12,'No-permit driver/STBY not off')
    d['monitor']=dict(zip(MONITOR,struct.unpack_from('<16I',raw,272)))
    require(d['monitor']['state']<=3 and d['monitor']['reason']<=4,'Invalid monitor identity')
    return d

def decode(raw,info=None):
    require(len(raw)==SIZE,'Need528-byte status')
    d=dict(zip(HEADER,struct.unpack_from('<32I',raw)));identity(d,info)
    require(d['publish_seq'] and not d['publish_seq']&1,'Odd/unpublished status')
    d['geometry']=geometry(raw[128:192]);d['record']=record(raw[192:])
    require(d['geometry_valid']==int(d['geometry']['numeric_valid']) and d['powered_geometry_allowed']==int(d['geometry']['powered_ready']),'Geometry gate metadata mismatch')
    require(d['trace_count']<=CAPACITY and d['trace_complete']in(0,1),'Bad trace status')
    if info:require(raw[128:192].hex()==info['geometry_bytes_hex'],'Running geometry differs from selected ELF')
    if not d['allow_vm']:require(all(d['record'][n]['compare']==0 for n in ('right_a','left_b'))and not d['record']['permit_flags']&8,'VM-OFF output violation')
    return d

def decode_trace(raw,allow_incomplete=False,info=None):
    require(len(raw)>=HEADER_SIZE,'Trace header missing')
    h=dict(zip(TRACE_HEADER,struct.unpack_from('<32I',raw)));identity(h,info)
    require(h['publish_seq']and not h['publish_seq']&1 and h['generation']and 0<h['count']<=CAPACITY and h['capacity']==CAPACITY,'Invalid trace identity/count')
    require(h['complete']in(0,1)and(h['complete']or allow_incomplete),'Trace not complete')
    require((h['records_offset'],h['header_bytes'],h['record_bytes'],h['period_ms'],h['control_ms'],h['settle_ms'],h['tail_ms'])==(208,208,336,20,20,1000,500),'Trace layout/policy mismatch')
    require(len(raw)==208+h['count']*336,'Trace size/count mismatch')
    h['geometry']=geometry(raw[128:192]);gains=struct.unpack_from('<4f',raw,192);require(gains==(4,10,4,10),'PI gains mismatch')
    records=[]
    for i in range(h['count']):
        r=record(raw[208+i*336:208+(i+1)*336])
        require((r['run_generation'],r['request_word'],r['trace_generation'])==(h['run_generation'],h['request_word'],h['generation']),'Mixed trace identity')
        if not h['allow_vm']:require(not r['permit_flags']&8 and r['right_a']['compare']==r['left_b']['compare']==0,'VM-OFF trace output violation')
        if records:require(((r['tick_ms']-records[-1]['tick_ms'])&0xffffffff)<0x80000000,'Trace time order reversed')
        records.append(r)
    return {'header':h,'records':records,'verification':'OBSERVATION ONLY; no automatic hardware PASS','dropped_records':h['dropped']}

def elf_bytes_at(raw,address,size):
    require(len(raw)>=52 and raw[:7]==b'\x7fELF\x01\x01\x01','Need little-endian ELF32')
    h=struct.unpack_from('<16sHHIIIIIHHHHHH',raw)
    require(h[2]==40 and h[9]>=32,'Need ARM ELF32 program headers')
    for i in range(h[10]):
        at=h[5]+i*h[9];require(at+32<=len(raw),'ELF header outside file')
        kind,offset,virtual,_,filesz,_,_,_=struct.unpack_from('<8I',raw,at)
        if kind==1 and virtual<=address and address+size<=virtual+filesz:
            p=offset+address-virtual;require(p+size<=len(raw),'ELF segment truncated');return raw[p:p+size]
    raise RuntimeError('Geometry not in a file-backed load segment')

def inspect(profile,elf):
    name,pid,vm=PROFILES[profile];require(elf.is_file()and elf.name==f'STM32_GPIO_Register_{name}.elf','Select exact motion-profile ELF')
    configs=ET.parse(transport.transport.PROJECT/'.cproject').findall('./storageModule/cconfiguration')
    found=[c for c in configs if c.find('storageModule').get('name')==name];require(len(found)==1,'Profile missing/ambiguous')
    values=[v.get('value')for v in found[0].findall('.//listOptionValue')]
    require(values.count(f'M74_ALLOW_VM={vm}')==values.count(f'M74_PROFILE={pid}')==values.count('STM32_M74_MOTION_BENCH=1')==3,'Build profile permission mismatch')
    output=subprocess.check_output([transport.transport.find_tool('arm-none-eabi-nm'),'-S','--defined-only',str(elf)],text=True);symbols={}
    for line in output.splitlines():
        p=line.split()
        if len(p)==4 and p[3]in SIZES:
            address,size=int(p[0],16),int(p[1],16);require(size==SIZES[p[3]]and address%4==0,'ABI symbol size/alignment mismatch')
            lo,hi=(0x08000000,0x08080000)if p[3]=='g_m74_geometry'else(0x20000000,0x20020000)
            require(lo<=address and address+size<=hi,'Symbol outside expected memory');symbols[p[3]]=address
    require(set(symbols)==set(SIZES),'Required M74 symbols missing')
    data=elf.read_bytes();g=elf_bytes_at(data,symbols['g_m74_geometry'],64)
    return {'elf':str(elf),'elf_sha256':hashlib.sha256(data).hexdigest(),'profile':name,'profile_id':pid,'profile_vm':vm,'symbols':symbols,'symbols_hex':{k:hex(v)for k,v in symbols.items()},'geometry':geometry(g),'geometry_bytes_hex':g.hex()}

def parameters(duration):require(type(duration)is int and 1<=duration<=4000,'duration-ms must be1..4000')
def gates(info,action,duration,stationary,source,dual):
    if action not in (*MOTIONS,'arm','start'):return
    parameters(duration);require(stationary,'Confirm physically stationary before access')
    g=info['geometry'];require(g['numeric_valid'],'Geometry not configured/valid')
    if info['profile_vm']:require(source and dual and g['powered_ready'],'Powered source/dual-source/physical geometry gate missing')
    else:require(g['kind']==1 or g['powered_ready'],'Logic geometry provenance missing')
    if action.startswith('TURN_'):require(g['minimum_turn_ms']<=duration,'Turn duration below ideal+provisional reserve;no automatic increase')
def idle(s,armed=False):
    r=s['record'];require(s['init_state']==1 and r['state']==(1 if armed else 0)and r['faults']==0 and not r['permit_flags']&13,'Need healthy disabled/armed outputs')
    require(r['stationary_ms']>=200 and all(r[n]['flags']&15==15 and r[n]['age_ms']<=20 and r[n]['measured_rpm']==0 for n in ('right_a','left_b')),'Need fresh stationary software observation')

class Probe(transport.Probe):
    def write(self,address,value):
        base=self.symbols['g_m74_input'];require(address in (*range(base,base+28,4),self.symbols['g_m74_snapshot_request'])and type(value)is int and 0<=value<=0xffffffff,'Write outside M74 mailbox/snapshot allowlist')
        self.call('-w32',hex(address),hex(value))
    def guard(self):
        first=struct.unpack('<3I',self.read(self.symbols['g_m74_status'],12))
        require(first==(VERSION,self.info['profile_id'],self.info['profile_vm']),'Wrong running M74 identity;no writes')
        require(self.read(self.symbols['g_m74_status']+128,64).hex()==self.info['geometry_bytes_hex'],'Running geometry/ELF mismatch;no writes')
    def capture(self,label):
        self.guard();cap=self.symbols['g_m74_snapshot_request'];snap=self.symbols['g_m74_snapshot'];ident=((self.word(cap)+1)&0xffffffff)or 1;self.write(cap,ident)
        for _ in range(4):
            before=self.word(snap+12)
            if not before or before&1:continue
            raw=self.read(snap,SIZE);after=self.word(snap+12)
            if before!=after or struct.unpack_from('<I',raw,12)[0]!=before:continue
            s=decode(raw,self.info)
            if s['snapshot_id']!=ident:continue
            self.save(label,raw,{**self.info,'status':s});return s
        raise RuntimeError('No coherent frozen snapshot;no motion retry')
    def save(self,label,raw,data):
        require(re.fullmatch(r'[A-Za-z0-9_-]{1,48}',label)is not None,'Simple label required')
        for suffix,payload in (('.bin',raw),('.json',(json.dumps(data,indent=2,allow_nan=False)+'\n').encode())):
            path=self.folder/(label+suffix);require(not path.exists(),'Evidence label already exists;no overwrite')
            with path.open('xb')as f:f.write(payload);f.flush();os.fsync(f.fileno())
    def trace(self,label='trace',allow_incomplete=False):
        self.guard();address=self.symbols['g_m74_trace'];first=self.read(address,208)
        h=dict(zip(TRACE_HEADER,struct.unpack_from('<32I',first)))
        require(h['generation']and 0<h['count']<=CAPACITY and (h['complete']==1 or allow_incomplete),'Trace not ready')
        raw=self.read(address,208+h['count']*336);last=self.read(address,208)
        require(first==last==raw[:208],'Trace changed during read')
        d=decode_trace(raw,allow_incomplete,self.info);self.save(label,raw,{**self.info,**d})
        rows=[]
        for r in d['records']:
            rows.append({'elapsed_ms':(r['tick_ms']-d['header']['start_ms'])&0xffffffff,
                'tick_ms':r['tick_ms'],'motion_state':r['state'],'faults':r['faults'],
                'permit_flags':r['permit_flags'],'CCR1':r['right_a']['compare'],'CCR2':r['left_b']['compare'],
                'A_rpm':r['right_a']['measured_rpm'],'B_rpm':r['left_b']['measured_rpm'],
                **{'monitor_'+k:v for k,v in r['monitor'].items()}})
        with (self.folder/(label+'.csv')).open('x',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
        return d

def operate(p,action,duration=3000,stationary=False,source=False,dual=False,captures=1,stop_after_capture=0,intent=None):
    require(action in ('boot','capture','stop','revoke','trace','ack-trace','arm','start','inject','clear','try-clear',*MOTIONS),'Unknown action')
    require(type(captures)is int and 1<=captures<=8 and type(stop_after_capture)is int and 0<=stop_after_capture<=captures,'Invalid capture bounds')
    motion=intent if action=='start'else action
    if action=='start':require(intent in MOTIONS,'Explicit START intent required')
    gates(p.info,motion if action=='start'else action,duration,stationary,source,dual) # BEFORE device access
    if action=='trace':return p.trace()
    if action in ('capture','boot'):
        s=p.capture(action)
        if action=='boot':
            require(s['init_state']==1 and s['record']['state']==0 and not s['record']['permit_flags']&13,'Unsafe boot state')
            require(struct.unpack('<7I',p.read(p.symbols['g_m74_input'],28))==(1,0,3000,0,0,0,0),'Not untouched boot mailbox')
        return s
    p.guard();base=p.symbols['g_m74_input']
    if action in ('stop','revoke'):
        p.write(base if action=='stop'else base+16,1);s=p.capture(action+'_after')
        require(not s['record']['permit_flags']&13 and all(s['record'][n]['compare']==0 for n in ('right_a','left_b')),'Off state not observed;physical cut required');return s
    if action=='ack-trace':
        d=p.trace('acknowledged_trace');require(d['header']['complete']==1 and not d['header']['dropped'],'Cannot acknowledge incomplete/dropped evidence')
        p.write(base+20,d['header']['generation']);return p.capture('trace_ack_after')
    try:
        before=p.capture('before');idle(before,armed=action=='start')
        if action!='start'and before['trace_generation']:
            require(before['trace_complete']==1,'Previous trace still recording')
            prior=p.trace('previous_trace');require(prior['header']['generation']==before['trace_generation']and not prior['header']['dropped'],'Trace identity/drops mismatch')
            p.write(base+20,prior['header']['generation']) # Only after byte-preserving local save.
        sequence=before['last_sequence'];require(sequence+2<=0xffffff,'Sequence exhausted;no wrap/retry')
        if action=='arm':
            p.write(base,0);p.write(base+16,0);p.write(base+4,((sequence+1)<<8)|1)
            s=p.capture('armed');idle(s,True);return s
        code,rd,ld=MOTIONS[motion];request=((sequence+(1 if action=='start'else 2))<<8)|code
        p.write(base+12,0);p.write(base+8,duration);p.write(base+12,request)
        if action!='start':
            p.write(base,0);p.write(base+16,0);p.write(base+4,((sequence+1)<<8)|1)
            armed=p.capture('armed');idle(armed,True)
        else:armed=before
        remain=(armed['authorization_deadline_ms']-armed['record']['tick_ms'])&0xffffffff
        require(duration+1000<=remain<=5000,'Insufficient unchanged lease for run+bounded settling')
        p.write(base+4,request)
        for i in range(1,captures+1):
            s=p.capture(f'observe_{i:02}');r=s['record']
            require(s['acknowledged']==request and r['request_word']==request and r['run_generation']!=0,'START rejected/identity mismatch')
            if r['permit_flags']&1:require(r['right_a']['target_rpm']==rd*30 and r['left_b']['target_rpm']==ld*30,'Target sign mismatch')
            if i==stop_after_capture:
                require(r['permit_flags']&1,'No active motion observed;cannot claim active STOP')
                p.write(base,1);stopped=p.capture('active_stop_after');require(not stopped['record']['permit_flags']&13,'Active STOP off not observed')
        print('One explicit bounded ARM/START workflow;no movement retry or hardware PASS. Retrieve completed trace before next run.')
        return s
    except BaseException:
        try:p.write(base,1)
        except (OSError,RuntimeError,subprocess.SubprocessError):print('STOP cleanup failed;use physical power cut.')
        raise

def special(p,action,scenario):
    before=p.capture('before');r=before['record'];base=p.symbols['g_m74_input']
    require(not r['permit_flags']&13,'Outputs must be inhibited')
    if action=='inject':
        idle(before);require(before['trace_ready']==1,'Save and acknowledge completed prior trace first')
        p.write(base+24,scenario);after=p.capture('injection_after')
        require(after['record']['monitor']['injection']==scenario,'Injection rejected');return after
    require(r['monitor']['state']==3 and r['faults']&1024,'Need latched monitor fault')
    if action=='clear':
        require(r['stationary_ms']>=200,'Fresh stationary dwell missing')
        if before['trace_generation']:
            d=p.trace('before_clear_trace');require(d['header']['complete']==1 and not d['header']['dropped'],'Preserve complete trace before clear')
            p.write(base+20,d['header']['generation'])
        p.write(base,0);p.write(base+16,0)
    else:
        # Explicitly invalid recovery under asserted STOP; no transient rearm.
        p.write(base,1)
    require(before['last_sequence']<0xffffff,'Sequence exhausted')
    word=((before['last_sequence']+1)<<8)|20;p.write(base+4,word)
    after=p.capture('clear_after')
    if action=='try-clear':
        require(after['record']['monitor']['state']==3 and after['record']['monitor']['clear_count']==r['monitor']['clear_count'],
                'Expected STOP-blocked recovery;review evidence')
    else:
        require(after['record']['state']==0 and after['record']['faults']==0 and not after['record']['permit_flags']&15,
                'Clear denied;system remains off;no automatic retry')
        require(after['record']['monitor']['clear_count']==r['monitor']['clear_count']+1,'Clear not confirmed')
    return after

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('inspect','geometry','decode','decode-trace','boot','capture','stop','revoke','trace','ack-trace','arm','start','inject','clear','try-clear',*MOTIONS))
    parser.add_argument('--profile',choices=PROFILES,default='logic');parser.add_argument('--elf',type=Path);parser.add_argument('--sn');parser.add_argument('--binary',type=Path)
    parser.add_argument('--duration-ms',type=int,default=3000);parser.add_argument('--intent',choices=MOTIONS)
    parser.add_argument('--stationary-confirmed',action='store_true');parser.add_argument('--source-protection-confirmed',action='store_true');parser.add_argument('--dual-source-confirmed',action='store_true')
    parser.add_argument('--scenario',type=int,choices=range(6))
    parser.add_argument('--vm-off-confirmed',action='store_true')
    parser.add_argument('--stage-a-verified',action='store_true')
    parser.add_argument('--powered-ready',action='store_true')
    parser.add_argument('--captures',type=int,default=1);parser.add_argument('--stop-after-capture',type=int,default=0)
    a=parser.parse_args()
    if a.action in ('decode','decode-trace'):
        require(a.binary is not None,'Supply --binary');raw=a.binary.read_bytes();data=decode(raw)if a.action=='decode'else decode_trace(raw);print(json.dumps(data,indent=2,allow_nan=False));return
    require(1<=a.captures<=8 and 0<=a.stop_after_capture<=a.captures,'Invalid observation bounds')
    if a.action in (*MOTIONS,'arm','start'):
        parameters(a.duration_ms);require(a.stationary_confirmed,'Stationary confirmation required before ELF inspection/access')
        if a.profile=='powered':require(a.source_protection_confirmed and a.dual_source_confirmed,'Source/dual-source confirmation required before inspection/access')
    name,_,_=PROFILES[a.profile];elf=(a.elf or transport.transport.PROJECT/name/f'STM32_GPIO_Register_{name}.elf').resolve();info=inspect(a.profile,elf)
    if a.action in ('inspect','geometry'):print(json.dumps(info,indent=2));return
    require(bool(a.sn),'Select explicit verified ST-LINK serial')
    if a.profile=='logic':require(a.vm_off_confirmed,'Confirm VM physically disconnected before probe access')
    else:require(a.stage_a_verified and a.powered_ready and a.source_protection_confirmed and a.dual_source_confirmed,
                 'Stage A,reviewed source protection and explicit powered readiness required')
    if a.action=='inject':require(a.profile=='logic' and a.scenario is not None,'Injection is VM-OFF only;select scenario0..5')
    with transport.serial_lock(a.sn):
        archive=transport.transport.PROJECT/'M74_Motion_Logic_Bench'/'hardware_evidence_20261209'
        archive.mkdir(parents=True,exist_ok=True)
        folder=Path(tempfile.mkdtemp(prefix=f'm74_{a.profile}_{a.action}_',dir=archive));(folder/'elf_info.json').write_text(json.dumps(info,indent=2)+'\n');print('Evidence:',folder,flush=True)
        try:
            if a.action in ('inject','clear','try-clear'):result=special(Probe(a.sn,info,folder),a.action,a.scenario)
            else:result=operate(Probe(a.sn,info,folder),a.action,a.duration_ms,a.stationary_confirmed,a.source_protection_confirmed,a.dual_source_confirmed,a.captures,a.stop_after_capture,a.intent)
            if result is not None:print(json.dumps(result,indent=2,allow_nan=False))
        finally:print('Evidence:',folder,flush=True)
if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,ValueError,struct.error,subprocess.SubprocessError)as e:raise SystemExit(str(e))
