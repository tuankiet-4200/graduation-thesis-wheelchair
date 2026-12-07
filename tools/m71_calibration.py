#!/usr/bin/env python3
"""M7.1A local calibration bench. inspect/calculate are offline; NEVER flash/reset.

Movement submission returns without waiting for the run. Firmware owns deadlines.
STOP is a separate serialized action, with a physical power cut always available.
"""
import argparse
from contextlib import contextmanager
from decimal import Decimal, InvalidOperation
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
import m63a_vmoff as transport
import m64_dual as dual

VERSION = 0x70101
PROFILES = {'off': ('M7_Encoder_Calibration_Bench',1,0),
            'powered': ('M7_Encoder_Calibration_Powered_Bench',2,1)}
MOTIONS = {k:v for k,v in dual.MOTIONS.items() if k.startswith(('A_','B_'))}
FORMAT = dual.FORMAT + '2Ii11I'
FIELDS = dual.FIELDS + ('active_motor','requested_motor','requested_direction','requested_duty',
                       'duration_ms','run_start_ms','run_end_ms','run_deadline_ms',
                       'enable_deadline_ms','run_started','run_ended','run_sequence',
                       'termination_reason','command_result')
SIZES = {'g_m71_input':20,'g_m71_status':208,'g_m71_snapshot':208,'g_m71_snapshot_request':4}
require = transport.require


def parameters(duration, duty):
    require(type(duration) is int and 1 <= duration <= 4000, 'duration must be integer1..4000ms')
    require(type(duty) is int and 2 <= duty <= 200, 'duty must be integer2..200permille')


def inspect(profile, elf):
    name, identity, vm = PROFILES[profile]
    require(elf.is_file() and elf.name == f'STM32_GPIO_Register_{name}.elf', 'Select exact calibration ELF')
    configs = ET.parse(transport.PROJECT/'.cproject').findall('./storageModule/cconfiguration')
    found = [c for c in configs if c.find('storageModule').get('name') == name]
    require(len(found) == 1, 'Missing/ambiguous calibration configuration')
    vals = [v.get('value') for v in found[0].findall('.//listOptionValue')]
    require(vals.count(f'M7_BENCH_ALLOW_VM={vm}') == vals.count(f'M7_PROFILE_ID={identity}') == 3,
            'Build identity/permission mismatch')
    output = subprocess.check_output([transport.find_tool('arm-none-eabi-nm'),'-S','--defined-only',str(elf)],text=True)
    symbols = {}
    for line in output.splitlines():
        words = line.split()
        if len(words) == 4 and words[3] in SIZES:
            addr, size = int(words[0],16), int(words[1],16)
            require(size == SIZES[words[3]] and addr % 4 == 0 and 0x20000000 <= addr and addr+size <= 0x20020000,
                    'Symbol ABI/range mismatch')
            symbols[words[3]] = addr
    require(set(symbols) == set(SIZES), 'Missing calibration symbols')
    return {'elf':str(elf),'elf_sha256':hashlib.sha256(elf.read_bytes()).hexdigest(),
            'profile':name,'profile_id':identity,'profile_vm':vm,'symbols':symbols,
            'symbols_hex':{k:hex(v) for k,v in symbols.items()}}


def decode(raw):
    require(len(raw) == 208, 'Require complete208-byte calibration ABI')
    return dict(zip(FIELDS,struct.unpack(FORMAT,raw)))


def validate(data, info):
    require((data['version'],data['profile_id'],data['allow_vm']) ==
            (VERSION,info['profile_id'],info['profile_vm']), 'Wrong firmware ABI/profile/VM; no writes')


def healthy(data, info):
    validate(data,info)
    require(all(data[k] == 0 for k in ('faults','motor_faults','a_error','b_error','a_faults','b_faults'))
            and data['a_valid'] == data['b_valid'] == 1, 'Encoder/global fault')


def idle(data, info):
    healthy(data,info)
    require(all(data[k] == 0 for k in ('state','enabled','running','compare_a','compare_b','active_motor')),
            'Not commanded disabled/zero PWM; do not auto re-arm')


@contextmanager
def serial_lock(serial):
    require(re.fullmatch(r'[0-9a-fA-F]{8,64}',serial) is not None, 'Select verified hexadecimal ST-LINK serial')
    path = Path(tempfile.gettempdir())/f'm71_swd_{os.getuid()}_{serial.upper()}.lock'
    fd = os.open(path,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        try:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError('ST-LINK busy in another M7 helper; no concurrent access. Use physical power cut if urgent.') from None
        yield
    finally:
        os.close(fd)


class Probe(transport.Probe):
    def call(self, *arguments):
        self.calls += 1
        cmd = [self.cli,'-c','port=SWD','sn='+self.serial,'mode=HOTPLUG',*map(str,arguments)]
        start = time.monotonic()
        try:
            with (self.folder/f'cli_{self.calls:03}.log').open('w') as log:
                log.write(json.dumps(cmd)+'\n'); log.flush()
                result = subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=3)
            require(result.returncode == 0, 'CubeProgrammer failed; no automatic retry')
        finally:
            with (self.folder/'transaction_latency.jsonl').open('a') as log:
                log.write(json.dumps({'call':self.calls,'elapsed_seconds':time.monotonic()-start})+'\n')

    def write(self, address, value):
        base = self.symbols['g_m71_input']
        require(address in (*range(base,base+20,4),self.symbols['g_m71_snapshot_request']) and
                type(value) is int and 0 <= value <= 0xFFFFFFFF, 'Write outside mailbox/capture allowlist')
        self.call('-w32',hex(address),hex(value))

    def guard(self):
        validate(decode(self.read(self.symbols['g_m71_status'],208)),self.info)

    def capture(self, label, stationary=False):
        self.guard()
        cap, snap = self.symbols['g_m71_snapshot_request'],self.symbols['g_m71_snapshot']
        identifier = ((self.word(cap)+1)&0xFFFFFFFF) or 1
        self.write(cap,identifier)
        for _ in range(4):
            raw = self.read(snap,208); data = decode(raw)
            if data['snapshot_id'] != identifier or data['publish_seq']%2:
                continue
            if self.word(snap+148) != data['publish_seq']:
                continue
            validate(data,self.info)
            if stationary:
                idle(data,self.info)
            report = {**self.info,'label':label,'status':data,
                      'human_stationary_confirmed':stationary,
                      'verification':'OBSERVATION ONLY; no automatic hardware PASS'}
            (self.folder/(label+'.bin')).write_bytes(raw)
            (self.folder/(label+'.json')).write_text(json.dumps(report,indent=2)+'\n')
            print(json.dumps(report,indent=2),flush=True)
            return data
        raise RuntimeError('No coherent snapshot; no automatic motion retry')


def operate(probe, action, duration=100, duty=200, protection=False, stationary=False, label='capture'):
    require(action in ('boot','capture','enable','stop',*MOTIONS), 'Unknown/BOTH calibration command')
    if action in MOTIONS or action == 'enable':
        parameters(duration,duty)
        require(not probe.info['profile_vm'] or protection, 'Powered source-protection confirmation required BEFORE access')
        require(stationary, 'Confirm wheel physically stationary before ENABLE/movement')
    if action in ('boot','capture'):
        data = probe.capture('boot' if action == 'boot' else label,stationary)
        if action == 'boot':
            idle(data,probe.info)
            require(struct.unpack('<5I',probe.read(probe.symbols['g_m71_input'],20)) == (1,0,100,200,0), 'Not untouched boot mailbox')
        return
    probe.guard()  # Never cleanup-write to an unrecognized profile/ABI.
    base = probe.symbols['g_m71_input']
    if action == 'stop':
        probe.write(base,1)  # First mutation; no ENABLE/authorization or healthy-encoder prerequisite.
        data = probe.capture('stop_after')
        require(data['state'] in (0,3) and all(data[k] == 0 for k in ('enabled','running','compare_a','compare_b','active_motor')),
                'Safe commanded state not observed; physical power cut required')
        return
    try:
        before = probe.capture('before',True); idle(before,probe.info)
        seq = before['last_sequence']+1
        require(seq+1 <= 0xFFFFFF, 'Sequence exhausted; no wrap or retry')
        if action in MOTIONS:
            command,motor_a,motor_b = MOTIONS[action]
            request = ((seq+1)<<8)|command
            probe.write(base+16,0)
            probe.write(base+8,duration); probe.write(base+12,duty)
            probe.write(base+16,request)  # Metadata bound to this exact fresh request.
        probe.write(base,0); probe.write(base+4,(seq<<8)|1)
        armed = probe.capture('armed'); healthy(armed,probe.info)
        require(armed['state'] == 1 and armed['enabled'] == 1 and armed['running'] == 0 and
                armed['compare_a'] == armed['compare_b'] == 0 and armed['acknowledged'] == (seq<<8)|1,
                'ENABLE acknowledgement/window failed; no movement sent')
        if action == 'enable':
            return
        remaining = (armed['enable_deadline_ms']-armed['tick_ms'])&0xFFFFFFFF
        require(duration <= remaining <= 5000, 'Insufficient unchanged ENABLE lease for requested duration')
        probe.write(base+4,request)  # Exactly one request, no host sleep or repeated run.
        after = probe.capture('after_submit'); healthy(after,probe.info)
        require(after['acknowledged'] == request and after['run_sequence'] == seq+1 and
                after['duration_ms'] == duration and after['requested_duty'] == duty and
                after['requested_motor'] == (1 if motor_a else 2) and
                after['requested_direction'] == (motor_a or motor_b), 'Run rejected or acknowledgement mismatch')
        print('Submission observed; firmware owns termination. after_submit is NOT a final stationary calibration capture.',flush=True)
    except BaseException:
        try:
            probe.write(base,1)
        except (RuntimeError,OSError,subprocess.SubprocessError):
            print('STOP cleanup failed: use physical power cut.',flush=True)
        raise


def positive_decimal(value, allow_zero=False):
    require(not isinstance(value,bool), 'Boolean is not a measured revolution value')
    try:
        number = Decimal(value)
    except (InvalidOperation,TypeError,ValueError):
        raise RuntimeError('Invalid measured revolution/uncertainty value') from None
    require(number.is_finite() and (number >= 0 if allow_zero else number > 0), 'Revolutions must be finite and positive; uncertainty nonnegative')
    return number


def calculate(before_path, after_path, motor, revolutions, same_session, uncertainty=None, observed_direction='', note=''):
    require(same_session, 'Confirm no reset/reflash between captures; software cannot prove session continuity')
    revs = positive_decimal(revolutions)
    error = None if uncertainty is None else str(positive_decimal(uncertainty,True))
    require(motor in ('A','B'), 'Select motor A or B')
    reports = [json.loads(p.read_bytes()) for p in (before_path,after_path)]
    for p,r in zip((before_path,after_path),reports):
        require(r.get('human_stationary_confirmed') is True, 'Both endpoints need human stationary confirmation')
        idle(r['status'],r)
        require(r['status']['snapshot_id'] != 0 and r['status']['publish_seq']%2 == 0, 'Not a frozen snapshot')
        require(decode(p.with_suffix('.bin').read_bytes()) == r['status'], 'Snapshot JSON/binary mismatch')
    before, after = [r['status'] for r in reports]
    require(reports[0]['elf_sha256'] == reports[1]['elf_sha256'] and
            reports[0]['profile_id'] == reports[1]['profile_id'], 'Different firmware/profile')
    require(after['last_sequence'] >= before['last_sequence'], 'Sequence decreased: possible reset')
    for c in ('a','b'):
        dt = (after[f'{c}_tick_ms']-before[f'{c}_tick_ms'])&0xFFFFFFFF
        samples = (after[f'{c}_samples']-before[f'{c}_samples'])&0xFFFFFFFF
        require(0 < dt < 0x80000000 and 0 < samples < 0x80000000, 'No forward sample/time progress or ambiguous interval')
    require(before['snapshot_id'] != after['snapshot_id'], 'Use distinct captures')
    delta = after[motor.lower()+'_position']-before[motor.lower()+'_position']
    return {'firmware_evidence':{'before':str(before_path),'after':str(after_path),
                                'before_sha256':hashlib.sha256(before_path.read_bytes()).hexdigest(),
                                'after_sha256':hashlib.sha256(after_path.read_bytes()).hexdigest(),
                                'elf_sha256':reports[0]['elf_sha256'],
                                'motor':motor,'position_before':before[motor.lower()+'_position'],
                                'position_after':after[motor.lower()+'_position'],
                                'signed_delta_counts':delta},
            'human_observation':{'measured_wheel_revolutions':str(revs),'uncertainty_revolutions':error,
                                 'observed_direction':observed_direction,'note':note,'same_session_confirmed':True},
            'calculated_cpr':str(Decimal(abs(delta))/revs),'zero_net_count':delta == 0,
            'verification':'CALCULATION ONLY; not hardware PASS or a calibrated constant. Zero net counts do not prove no physical motion.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('inspect','boot','capture','enable','stop','calculate',*MOTIONS))
    p.add_argument('--profile',choices=PROFILES,default='off'); p.add_argument('--elf',type=Path); p.add_argument('--sn')
    p.add_argument('--duration-ms',type=int,default=100); p.add_argument('--duty-permille',type=int,default=200)
    p.add_argument('--source-protection-confirmed',action='store_true'); p.add_argument('--stationary-confirmed',action='store_true')
    p.add_argument('--label',default='capture'); p.add_argument('--before',type=Path); p.add_argument('--after',type=Path)
    p.add_argument('--motor',choices=('A','B')); p.add_argument('--revolutions'); p.add_argument('--uncertainty-revolutions')
    p.add_argument('--same-session-confirmed',action='store_true'); p.add_argument('--observed-direction',default=''); p.add_argument('--note',default='')
    args = p.parse_args()
    if args.action == 'calculate':
        require(args.before and args.after and args.motor and args.revolutions, 'Supply before/after/motor/measured revolutions')
        result = calculate(args.before,args.after,args.motor,args.revolutions,args.same_session_confirmed,
                           args.uncertainty_revolutions,args.observed_direction,args.note)
        folder = Path(tempfile.mkdtemp(prefix='m71_cpr_')); (folder/'measurement.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2)); print('Evidence:',folder); return
    if args.action in MOTIONS or args.action == 'enable':
        parameters(args.duration_ms,args.duty_permille)
        require(args.profile != 'powered' or args.source_protection_confirmed, 'Powered action blocked before hardware access: source protection not confirmed')
        require(args.stationary_confirmed, 'Physical stationary confirmation required')
    name,_,_ = PROFILES[args.profile]
    elf = (args.elf or transport.PROJECT/name/f'STM32_GPIO_Register_{name}.elf').resolve()
    info = inspect(args.profile,elf)
    if args.action == 'inspect':
        print(json.dumps(info,indent=2)); return
    require(bool(args.sn), 'Select verified ST-LINK serial')
    require(re.fullmatch(r'[A-Za-z0-9_-]{1,48}',args.label) is not None, 'Use simple capture label')
    with serial_lock(args.sn):
        folder = Path(tempfile.mkdtemp(prefix=f'm71_{args.profile}_{args.action}_'))
        (folder/'elf_info.json').write_text(json.dumps(info,indent=2)+'\n'); print('Evidence:',folder,flush=True)
        try:
            operate(Probe(args.sn,info,folder),args.action,args.duration_ms,args.duty_permille,
                    args.source_protection_confirmed,args.stationary_confirmed,args.label)
        finally:
            print('Evidence:',folder,flush=True)


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError,OSError,ValueError,subprocess.SubprocessError) as error:
        raise SystemExit(str(error))
