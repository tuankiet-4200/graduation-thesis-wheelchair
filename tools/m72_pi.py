#!/usr/bin/env python3
"""M7.2B PI bench. inspect/decode/decode-trace are offline. No flash/reset/halt.
Hardware-facing commands are prepared for future operator use only. One explicit
bounded run; no retries, gain writes or MCU reset. Close other debugger sessions.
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
import m71_calibration as transport
import m71c_powered_speed as old_codec

require=transport.require
VERSION=0x70202
PROFILES={'logic':('M72_PI_Logic_Bench',1,0),'powered':('M72_PI_Powered_Bench',2,1)}
MOTIONS={'RIGHT_FORWARD':(10,1,0),'RIGHT_BACKWARD':(11,-1,0),'LEFT_FORWARD':(12,0,1),
         'LEFT_BACKWARD':(13,0,-1),'BOTH_FORWARD':(14,1,1),'BOTH_BACKWARD':(15,-1,-1)}
SIZE,RECORD_SIZE,CAPACITY,TRACE_SIZE=536,176,232,40928
SIZES={'g_m72_input':20,'g_m72_status':SIZE,'g_m72_snapshot':SIZE,'g_m72_snapshot_request':4,'g_m72_trace':TRACE_SIZE}
HEADER=('version profile_id allow_vm publish_seq snapshot_id init_state tick_ms state reason faults acknowledged last_sequence '
        'duration_ms target_magnitude command active_mask run_sequence run_start_ms run_end_ms run_deadline_ms lease_deadline_ms '
        'run_started run_ended control_dt_ms stationary stationary_ms trace_generation trace_count trace_complete trace_dropped driver_enabled stby_commanded').split()
PI_FIELDS=('target_rpm measured_rpm error_rpm p_permille integral_permille unsaturated_permille signed_duty_permille permitted_direction '
           'enabled target_valid feedback_usable elapsed_ms integration_blocked integral_limited saturation reason fault').split()
TRACE_HEADER=('version profile_id allow_vm publish_seq generation run_sequence count complete capacity period_ms start_ms end_ms '
              'termination_ms reason dropped duration_ms lease_deadline_ms run_deadline_ms target_right target_left kp_right ki_right kp_left ki_left').split()
RAW_FIELDS='raw delta position samples tick_ms gap_ms valid error faults'.split()
WHEEL_FIELDS=('position target measured error proportional integral unsaturated requested_duty logical_duty electrical_duty applied_permille '
              'compare feedback_flags age_ms sample_count pi_flags pi_reason').split()

def validate(s,info=None):
    require(s['version']==VERSION and (s['profile_id'],s['allow_vm']) in ((1,0),(2,1)),'Wrong PI ABI/profile permission')
    if info:require((s['profile_id'],s['allow_vm'])==(info['profile_id'],info['profile_vm']),'Different selected profile; no writes')

def parameters(duration,target):
    require(type(duration) is int and 1<=duration<=4000,'duration-ms must be1..4000')
    require(type(target) is int and 20<=target<=30,'target-rpm must be integer20..30')

def inspect(profile,elf):
    name,identity,vm=PROFILES[profile]
    require(elf.is_file() and elf.name==f'STM32_GPIO_Register_{name}.elf','Select exact PI profile ELF')
    cs=ET.parse(transport.transport.PROJECT/'.cproject').findall('./storageModule/cconfiguration')
    cs=[c for c in cs if c.find('storageModule').get('name')==name];require(len(cs)==1,'Profile missing/ambiguous')
    vals=[v.get('value') for v in cs[0].findall('.//listOptionValue')]
    require(vals.count(f'M72_ALLOW_VM={vm}')==vals.count(f'M72_PROFILE={identity}')==vals.count('STM32_M72_PI_BENCH=1')==3,'Profile defines disagree')
    output=subprocess.check_output([transport.transport.find_tool('arm-none-eabi-nm'),'-S','--defined-only',str(elf)],text=True)
    syms={}
    for line in output.splitlines():
        words=line.split()
        if len(words)==4 and words[3] in SIZES:
            a,n=int(words[0],16),int(words[1],16)
            require(n==SIZES[words[3]] and a%4==0 and 0x20000000<=a and a+n<=0x20020000,'Symbol range/layout mismatch')
            syms[words[3]]=a
    require(set(syms)==set(SIZES),'PI symbols missing')
    return {'elf':str(elf),'elf_sha256':hashlib.sha256(elf.read_bytes()).hexdigest(),'profile':name,'profile_id':identity,
            'profile_vm':vm,'symbols':syms,'symbols_hex':{k:hex(v) for k,v in syms.items()}}

def decode(raw):
    require(len(raw)==SIZE,'Need complete536-byte frame')
    s=dict(zip(HEADER,struct.unpack_from('<32I',raw)));validate(s)
    for i,name in enumerate(('right_a','left_b')):
        p=dict(zip(PI_FIELDS,struct.unpack_from('<6f2i9I',raw,304+68*i)))
        require(all(math.isfinite(p[k]) for k in PI_FIELDS[:6]),'Nonfinite PI diagnostics')
        require(p['enabled'] in (0,1) and p['fault']<=15 and p['reason']<=15 and p['saturation']<=2 and
                -200<=p['signed_duty_permille']<=200,'Bad PI status/duty')
        if not p['enabled']:require(p['signed_duty_permille']==0 and p['integral_permille']==0,'Disarmed PI retains effort')
        kp,ki,cap,dt=struct.unpack_from('<2f2I',raw,472+16*i)
        require(math.isfinite(kp) and math.isfinite(ki),'Nonfinite config')
        s[name]={'raw':dict(zip(RAW_FIELDS,struct.unpack_from('<Iiq6I',raw,128+40*i))),
          'speed':old_codec.decode_speed(raw,208+48*i),'pi':p,
          'logical_duty':struct.unpack_from('<i',raw,440+4*i)[0],
          'electrical_duty':struct.unpack_from('<i',raw,448+4*i)[0],
          'applied_permille':struct.unpack_from('<f',raw,456+4*i)[0],
          'compare':struct.unpack_from('<I',raw,464+4*i)[0],
          'config':{'kp':kp,'ki':ki,'max_duty_permille':cap,'max_dt_ms':dt},
          'target':struct.unpack_from('<f',raw,504+4*i)[0],
          'control_samples':struct.unpack_from('<I',raw,512+4*i)[0],
          'pi_failure':struct.unpack_from('<I',raw,520+4*i)[0]}
        require(math.isfinite(s[name]['applied_permille']) and math.isfinite(s[name]['target']),'Nonfinite actuator metadata')
    s['run_reason'],s['reserved']=struct.unpack_from('<2I',raw,528)
    return s

def decode_trace(raw,allow_incomplete=False):
    require(len(raw)>=96,'Trace header missing')
    h=dict(zip(TRACE_HEADER,struct.unpack_from('<18I6f',raw)));validate(h)
    require(h['publish_seq'] and not h['publish_seq']&1 and h['generation'] and
            0<h['count']<=CAPACITY and h['capacity']==CAPACITY and h['period_ms']==20 and
            h['complete'] in (0,1) and (allow_incomplete or h['complete']==1),'Incomplete/bad trace header')
    require(len(raw)==96+RECORD_SIZE*h['count'],'Trace length/count mismatch')
    result=[]
    for j in range(h['count']):
        at=96+j*RECORD_SIZE
        r=dict(zip('tick_ms run_sequence generation state reason faults authorization control_dt_ms'.split(),struct.unpack_from('<8I',raw,at)))
        require((r['run_sequence'],r['generation'])==(h['run_sequence'],h['generation']),'Mixed trace identity')
        for i,name in enumerate(('right_a','left_b')):
            w=dict(zip(WHEEL_FIELDS,struct.unpack_from('<q6f3if6I',raw,at+32+72*i)))
            for key in ('target','error','proportional','integral','unsaturated','applied_permille'):require(math.isfinite(w[key]),'Nonfinite PI record')
            if not math.isfinite(w['measured']):
                require(not(w['feedback_flags']&2),'Nonfinite valid feedback');w['measured']=None
            require(-200<=w['requested_duty']<=200 and -200<=w['logical_duty']<=200 and w['compare']<=160,'Trace duty/compare range')
            r[name]=w
        r['phase']='RUNNING' if r['state']==2 else 'FAULT' if r['state']==3 else 'OUTPUTS_DISABLED'
        result.append(r)
    return {'header':h,'records':result,'verification':'SOFTWARE/OBSERVATION DATA; no automatic hardware PASS'}

def idle(s,stationary=False):
    require(s['state']==0 and s['init_state']==1 and s['faults']==0 and s['driver_enabled']==s['stby_commanded']==0,'Not healthy disabled')
    for w in ('right_a','left_b'):
        require(s[w]['compare']==s[w]['logical_duty']==s[w]['pi']['signed_duty_permille']==s[w]['pi']['enabled']==0,'Output not zero')
    if stationary:require(s['stationary']==1,'Need fresh software stationary observation; no automatic rearm')

class Probe(transport.Probe):
    def write(self,address,value):
        base=self.symbols['g_m72_input']
        require(address in (*range(base,base+20,4),self.symbols['g_m72_snapshot_request']) and type(value) is int and 0<=value<=0xffffffff,'Write outside PI mailbox/capture allowlist')
        self.call('-w32',hex(address),hex(value))
    def guard(self):
        a=struct.unpack('<3I',self.read(self.symbols['g_m72_status'],12))
        require(a==(VERSION,self.info['profile_id'],self.info['profile_vm']),'Wrong live PI identity; no writes')
    def capture(self,label,stationary=False):
        self.guard();cap,snap=self.symbols['g_m72_snapshot_request'],self.symbols['g_m72_snapshot']
        ident=((self.word(cap)+1)&0xffffffff) or 1;self.write(cap,ident)
        for _ in range(4):
            before=self.word(snap+12)
            if not before or before&1:continue
            raw=self.read(snap,SIZE);after=self.word(snap+12)
            if before!=after or struct.unpack_from('<I',raw,12)[0]!=before:continue
            s=decode(raw);validate(s,self.info)
            if s['snapshot_id']!=ident:continue
            report={**self.info,'label':label,'status':s,'human_stationary_confirmed':stationary,'verification':'OBSERVATION ONLY; pending review'}
            (self.folder/(label+'.bin')).write_bytes(raw);(self.folder/(label+'.json')).write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
            print(json.dumps({'label':label,'tick_ms':s['tick_ms'],'state':s['state'],'run_sequence':s['run_sequence']}),flush=True);return s
        raise RuntimeError('No coherent snapshot; no automatic motion retry')
    def trace(self,label='trace',allow_incomplete=False):
        self.guard();address=self.symbols['g_m72_trace'];first=self.read(address,96)
        h=dict(zip(TRACE_HEADER,struct.unpack('<18I6f',first)));validate(h,self.info)
        require(h['generation'] and 0<h['count']<=CAPACITY and (h['complete']==1 or allow_incomplete),'Trace not ready; no reset/retry of movement')
        raw=self.read(address,96+h['count']*RECORD_SIZE);last=self.read(address,96)
        require(first==last==raw[:96],'Trace changed during upload')
        d=decode_trace(raw,allow_incomplete)
        (self.folder/(label+'.bin')).write_bytes(raw);(self.folder/(label+'.json')).write_text(json.dumps({**self.info,**d},indent=2,allow_nan=False)+'\n')
        print(json.dumps({'trace_generation':h['generation'],'records':h['count'],'complete':h['complete']}),flush=True);return d

def operate(p,action,duration=100,target=30,protection=False,stationary=False,dual_source=False,
            captures=3,interval_ms=0,stop_after_capture=0,label='capture',allow_incomplete=False):
    require(action in ('boot','capture','stop','trace',*MOTIONS),'Unknown or pivot action')
    require(type(captures) is int and 1<=captures<=8 and type(interval_ms) is int and 0<=interval_ms<=1000 and
            type(stop_after_capture) is int and 0<=stop_after_capture<=captures,'Invalid observation options')
    if action in MOTIONS:
        parameters(duration,target);require(stationary,'Confirm physical stationary condition before access')
        if p.info['profile_vm']:
            require(protection,'Source/protection confirmation required before access')
            require(not action.startswith('BOTH') or dual_source,'Dynamic dual-source review confirmation required')
    if action=='trace':return p.trace(allow_incomplete=allow_incomplete)
    if action in ('boot','capture'):
        s=p.capture('boot' if action=='boot' else label,stationary)
        if action=='boot':
            idle(s);require(struct.unpack('<5I',p.read(p.symbols['g_m72_input'],20))==(1,0,100,30,0),'Not untouched boot mailbox')
        return s
    p.guard();base=p.symbols['g_m72_input']
    if action=='stop':
        p.write(base,1);s=p.capture('stop_after')
        require(s['state'] in (0,3) and s['driver_enabled']==s['stby_commanded']==0 and all(s[w]['compare']==s[w]['pi']['signed_duty_permille']==s[w]['pi']['enabled']==0 for w in ('right_a','left_b')),'Shutdown not observed; use physical cut')
        return s
    try:
        before=p.capture('before',True);idle(before,True)
        if before['trace_generation']:
            require(before['trace_complete']==1,'Previous post-run recording still active')
            prior=p.trace('previous_trace') # Save before ANY new enable/run, never silently overwrite.
            require(prior['header']['generation']==before['trace_generation'],'Previous trace identity changed')
        seq=before['last_sequence']+1;require(seq+1<=0xffffff,'Sequence exhausted; no wrap/retry')
        code,rd,ld=MOTIONS[action];request=((seq+1)<<8)|code
        p.write(base+16,0);p.write(base+8,duration);p.write(base+12,target);p.write(base+16,request)
        p.write(base,0);p.write(base+4,(seq<<8)|1)
        armed=p.capture('armed');require(armed['state']==1 and not armed['faults'] and armed['acknowledged']==((seq<<8)|1),'ENABLE refused; no run sent')
        remain=(armed['lease_deadline_ms']-armed['tick_ms'])&0xffffffff
        require(duration<=remain<=5000,'Insufficient unchanged lease for run')
        p.write(base+4,request)
        for i in range(1,captures+1):
            if i>1 and interval_ms:time.sleep(interval_ms/1000)
            s=p.capture(f'observe_{i:02}')
            require(s['faults']==0 and s['acknowledged']==request and s['run_sequence']==seq+1 and
                    s['duration_ms']==duration and s['target_magnitude']==target and s['command']==code and
                    s['right_a']['target']==rd*target and s['left_b']['target']==ld*target,'Run rejected/identity or fault mismatch')
            if i==stop_after_capture:
                require(s['state']==2,'RUNNING not observed; no active-STOP proof')
                p.write(base,1);stopped=p.capture('active_stop_after')
                require(stopped['state'] in (0,3) and stopped['stby_commanded']==0 and all(stopped[w]['compare']==stopped[w]['pi']['enabled']==stopped[w]['pi']['signed_duty_permille']==0 for w in ('right_a','left_b')),'STOP failed; use physical cut')
        print('One bounded run only. Capture/download completed trace before the next run. No hardware PASS inferred.',flush=True)
    except BaseException:
        try:p.write(base,1)
        except (OSError,RuntimeError,subprocess.SubprocessError):print('STOP cleanup failed; use physical power cut.',flush=True)
        raise

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('inspect','decode','decode-trace','boot','capture','stop','trace',*MOTIONS))
    parser.add_argument('--profile',choices=PROFILES,default='logic');parser.add_argument('--elf',type=Path);parser.add_argument('--sn');parser.add_argument('--binary',type=Path)
    parser.add_argument('--duration-ms',type=int,default=100);parser.add_argument('--target-rpm',type=int,default=30)
    parser.add_argument('--source-protection-confirmed',action='store_true');parser.add_argument('--stationary-confirmed',action='store_true');parser.add_argument('--dual-source-confirmed',action='store_true')
    parser.add_argument('--captures',type=int,default=3);parser.add_argument('--interval-ms',type=int,default=0);parser.add_argument('--stop-after-capture',type=int,default=0);parser.add_argument('--label',default='capture');parser.add_argument('--allow-incomplete',action='store_true')
    a=parser.parse_args()
    if a.action in ('decode','decode-trace'):
        require(a.binary is not None,'Supply --binary');s=decode(a.binary.read_bytes()) if a.action=='decode' else decode_trace(a.binary.read_bytes(),a.allow_incomplete)
        print(json.dumps(s,indent=2,allow_nan=False));return
    if a.action in MOTIONS:
        parameters(a.duration_ms,a.target_rpm);require(a.stationary_confirmed,'Physical stationary confirmation required before access')
        if a.profile=='powered':require(a.source_protection_confirmed and (not a.action.startswith('BOTH') or a.dual_source_confirmed),'Powered source confirmations missing before inspection/access')
    require(1<=a.captures<=8 and 0<=a.interval_ms<=1000 and 0<=a.stop_after_capture<=a.captures,'Invalid observation options')
    require(re.fullmatch(r'[A-Za-z0-9_-]{1,48}',a.label) is not None,'Simple label required')
    name,_,_=PROFILES[a.profile];elf=(a.elf or transport.transport.PROJECT/name/f'STM32_GPIO_Register_{name}.elf').resolve();info=inspect(a.profile,elf)
    if a.action=='inspect':print(json.dumps(info,indent=2));return
    require(bool(a.sn),'Select explicit verified ST-LINK identity')
    with transport.serial_lock(a.sn):
        folder=Path(tempfile.mkdtemp(prefix=f'm72_{a.profile}_{a.action}_'));(folder/'elf_info.json').write_text(json.dumps(info,indent=2)+'\n');print('Evidence:',folder,flush=True)
        try:operate(Probe(a.sn,info,folder),a.action,a.duration_ms,a.target_rpm,a.source_protection_confirmed,a.stationary_confirmed,a.dual_source_confirmed,a.captures,a.interval_ms,a.stop_after_capture,a.label,a.allow_incomplete)
        finally:print('Evidence:',folder,flush=True)
if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,ValueError,subprocess.SubprocessError) as exc:raise SystemExit(str(exc))
