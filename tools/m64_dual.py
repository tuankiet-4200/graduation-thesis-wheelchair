#!/usr/bin/env python3
"""User-operated dual bench diagnostics. Only inspect is offline; never flash/reset/halt.
Powered motion requires separate DUAL-source/driver assessment and explicit flag.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import m63a_vmoff as transport

VERSION = 0x60401
PROFILES = {'off': ('M6_Dual_Motor_Encoder_Bench', 1, 0),
            'powered': ('M6_Dual_Motor_Encoder_Powered_Bench', 2, 1)}
MOTIONS = {'A_FORWARD': (4,1,0), 'A_REVERSE': (5,-1,0),
           'B_FORWARD': (6,0,1), 'B_REVERSE': (7,0,-1),
           'BOTH_PP': (8,1,1), 'BOTH_NN': (9,-1,-1),
           'BOTH_PN': (10,1,-1), 'BOTH_NP': (11,-1,1)}
FORMAT = '<9I2i3I' + 'Iiq6I' * 2 + '4I'
FIELDS = ('version','profile_id','allow_vm','state','reason','acknowledged','last_sequence',
          'enabled','running','requested_a','requested_b','compare_a','compare_b','tick_ms')
FIELDS += tuple(f'{ch}_{f}' for ch in ('a','b') for f in ('raw','delta','position','samples','tick_ms','gap_ms','valid','error','faults'))
FIELDS += ('faults','motor_faults','snapshot_id','publish_seq')
SIZES = {'g_m64_input':8,'g_m64_status':152,'g_m64_snapshot':152,'g_m64_snapshot_request':4}
require = transport.require


def inspect(profile, elf):
    name, identity, vm = PROFILES[profile]
    require(elf.name == f'STM32_GPIO_Register_{name}.elf' and elf.is_file(), 'Build/select the exact dual-profile ELF')
    tree = ET.parse(transport.PROJECT / '.cproject')
    found = [c for c in tree.findall('./storageModule/cconfiguration') if c.find('storageModule').get('name') == name]
    require(len(found)==1,'Profile missing/ambiguous')
    vals = [v.get('value','') for v in found[0].findall('.//listOptionValue')]
    require(vals.count(f'M6_DUAL_ALLOW_VM={vm}') == 3 and vals.count(f'M6_DUAL_PROFILE={identity}') == 3,
            'Profile/permission definitions do not match selected mode')
    output = subprocess.check_output([transport.find_tool('arm-none-eabi-nm'),'-S','--defined-only',str(elf)],text=True)
    symbols = {}
    for line in output.splitlines():
        w = line.split()
        if len(w)==4 and w[3] in SIZES:
            address,size = int(w[0],16),int(w[1],16)
            require(size==SIZES[w[3]] and address%4==0 and 0x20000000<=address and address+size<=0x20020000,'Wrong symbol ABI/address')
            symbols[w[3]]=address
    require(set(symbols)==set(SIZES),'Dual symbols missing')
    return {'elf':str(elf),'elf_sha256':hashlib.sha256(elf.read_bytes()).hexdigest(),
            'profile':name,'profile_id':identity,'profile_vm':vm,'symbols':symbols,
            'symbols_hex':{k:hex(v) for k,v in symbols.items()}}


def decode(raw):
    require(len(raw)==152,'Incomplete152-byte ABI')
    return dict(zip(FIELDS,struct.unpack(FORMAT,raw)))


def validate(data, info):
    require((data['version'],data['profile_id'],data['allow_vm']) ==
            (VERSION,info['profile_id'],info['profile_vm']),'Wrong firmware ABI/profile/VM: no writes allowed')


def idle(data, info):
    validate(data, info)
    require(all(data[k]==0 for k in ('state','enabled','running','compare_a','compare_b','faults','motor_faults')),'Not healthy disabled/zero PWM')
    require(all(data[f'{ch}_valid']==1 and data[f'{ch}_error']==0 and data[f'{ch}_faults']==0 for ch in ('a','b')),'Encoder init/continuity fault')


class Probe(transport.Probe):
    # Reuse raw CLI transport/read/word only; old single-motor guards unchanged.
    def write(self, address, value):
        base=self.symbols['g_m64_input']
        require(address in (base,base+4,self.symbols['g_m64_snapshot_request']) and 0<=value<=0xFFFFFFFF,'Write outside mailbox/capture allowlist')
        self.call('-w32',hex(address),hex(value))

    def guard(self):
        validate(decode(self.read(self.symbols['g_m64_status'],152)),self.info)

    def capture(self,label):
        self.guard() # live invariant words only, not an atomic live struct claim.
        cap,snap=self.symbols['g_m64_snapshot_request'],self.symbols['g_m64_snapshot']
        identifier=((self.word(cap)+1)&0xFFFFFFFF) or 1
        self.write(cap,identifier)
        for _ in range(4):
            raw=self.read(snap,152);data=decode(raw)
            if data['snapshot_id']!=identifier or data['publish_seq']%2:continue
            if self.word(snap+148)!=data['publish_seq']:continue
            validate(data,self.info)
            (self.folder/(label+'.bin')).write_bytes(raw)
            report={**self.info,'label':label,'status':data,'verification':'OBSERVATION ONLY, no automatic hardware PASS'}
            (self.folder/(label+'.json')).write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps(report,indent=2),flush=True)
            return data
        raise RuntimeError('No coherent capture; no automatic motion retry')


def operate(probe,action,protection=False):
    if action in MOTIONS and probe.info['profile_vm']:
        require(protection,'DUAL source/driver capacity and protection prerequisite unresolved: no hardware access')
    if action in ('boot','capture'):
        data=probe.capture(action)
        if action=='boot':
            idle(data,probe.info)
            require(struct.unpack('<II',probe.read(probe.symbols['g_m64_input'],8))==(1,0),'Not untouched boot stop1/request0')
        return
    base=probe.symbols['g_m64_input']
    probe.guard() # Never attempt cleanup writes if ABI/profile check failed.
    if action=='stop':
        probe.write(base,1);data=probe.capture('stop_after')
        require(data['state'] in (0,3) and all(data[k]==0 for k in ('enabled','running','compare_a','compare_b')),'Safe commanded state not observed')
        return
    if action=='held_stop':
        before=probe.capture('held_stop_before');idle(before,probe.info)
        require(probe.word(base)==1,'Hold STOP first')
        seq=before['last_sequence']+1;require(seq<=0xFFFFFF,'Sequence exhausted')
        request=(seq<<8)|1
        probe.write(base+4,request)
        after=probe.capture('held_stop_after');idle(after,probe.info)
        require(after['acknowledged']==request and after['reason']==2,'STOP did not dominate ENABLE')
        return
    try:
        before=probe.capture('before');idle(before,probe.info)
        seq=before['last_sequence']+1;require(seq+1<=0xFFFFFF,'Sequence exhausted; no wrap')
        if action=='disable':
            request=(seq<<8)|3
            probe.write(base+4,request);after=probe.capture('after_disable');idle(after,probe.info)
            require(after['acknowledged']==request and after['last_sequence']==seq,'DISABLE acknowledgement mismatch')
            return
        command,a,b=MOTIONS[action]
        probe.write(base,0)
        start=time.monotonic();probe.write(base+4,(seq<<8)|1)
        require(time.monotonic()-start<4,'ENABLE CLI too slow; no direction sent')
        request=((seq+1)<<8)|command
        probe.write(base+4,request) # EXACTLY ONE bounded request, never repeated.
        time.sleep(0.15)
        after=probe.capture('after');idle(after,probe.info)
        require(after['acknowledged']==request and after['last_sequence']==seq+1 and after['reason']==3,'Expected terminal ACK/EXPIRED not observed')
        require((after['requested_a'],after['requested_b'])==(a,b),'Latched request directions do not match')
        print('Position changes (not CPR/distance):',*[after[f'{ch}_position']-before[f'{ch}_position'] for ch in ('a','b')])
    finally:
        probe.write(base,1) # Normal completion and attempted cleanup on failure.


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('inspect','boot','capture','stop','held_stop','disable',*MOTIONS))
    p.add_argument('--profile',choices=PROFILES,required=True)
    p.add_argument('--sn')
    p.add_argument('--elf',type=Path)
    p.add_argument('--source-protection-confirmed',action='store_true',help='DUAL-source/driver assessment established; flag is not protection evidence')
    args=p.parse_args()
    if args.action in MOTIONS and args.profile=='powered':
        require(args.source_protection_confirmed,'Powered motion blocked before hardware access: dual source protection not confirmed')
    name,_,_=PROFILES[args.profile]
    elf=(args.elf or transport.PROJECT/name/f'STM32_GPIO_Register_{name}.elf').resolve()
    info=inspect(args.profile,elf)
    if args.action=='inspect':print(json.dumps(info,indent=2));return
    require(bool(args.sn) and args.sn!='YOUR_STLINK_SERIAL','Select verified serial')
    folder=Path(tempfile.mkdtemp(prefix='m64_'+args.profile+'_'+args.action+'_'))
    (folder/'elf_info.json').write_text(json.dumps(info,indent=2)+'\n')
    print('Evidence:',folder,flush=True)
    try:operate(Probe(args.sn,info,folder),args.action,args.source_protection_confirmed)
    finally:print('Evidence:',folder,flush=True)


if __name__=='__main__':
    try:main()
    except (RuntimeError,OSError,subprocess.SubprocessError) as error:raise SystemExit(str(error))
