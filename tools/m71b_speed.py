#!/usr/bin/env python3
"""Offline-only M7.1B ELF inspection and frozen-frame decoding; no probe access."""
import argparse
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess

VERSION = 0x00070102
SIZE = 240
SYMBOLS = {'g_m71b_status': SIZE, 'g_m71b_snapshot': SIZE, 'g_m71b_snapshot_request': 4}
STATUSES = ['UNINITIALIZED','WARMUP','VALID','BAD_CONFIG','BAD_SAMPLE','TIME_ORDER',
            'GAP','STALE','ARITHMETIC','HISTORY_LIMIT']

def inspect(elf, nm=None):
    if nm is None:
        nm = shutil.which('arm-none-eabi-nm')
        if nm is None:
            candidates = sorted(Path('/opt/st').glob('*/plugins/*/tools/bin/arm-none-eabi-nm'))
            if not candidates:
                raise ValueError('Provide --nm /path/to/arm-none-eabi-nm')
            nm = str(candidates[-1])
    output = subprocess.check_output([str(nm),'-S','--defined-only',str(elf)],text=True)
    found = {}
    for line in output.splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[3] in SYMBOLS:
            address, size = int(fields[0],16), int(fields[1],16)
            if size != SYMBOLS[fields[3]] or not 0x20000000 <= address < 0x20020000:
                raise ValueError('Unexpected symbol size/address: ' + line)
            found[fields[3]] = {'address':f'0x{address:08x}','bytes':size}
    if set(found) != set(SYMBOLS):
        raise ValueError('ELF is missing M7.1B symbols')
    return found

def decode(data, snapshot_id):
    if len(data) != SIZE or not 0 < snapshot_id <= 0xffffffff:
        raise ValueError('Expected 240 bytes and a nonzero uint32 snapshot ID')
    header_names = ['version','profile_id','allow_vm','init_state','publish_seq','snapshot_id',
                    'tick_ms','motor_disabled','compare_a','compare_b','faults','poll_ms',
                    'window_ms','cpr_a','cpr_b','reserved']
    frame = dict(zip(header_names,struct.unpack_from('<16I',data)))
    if (frame['version'] != VERSION or frame['profile_id'] != 1 or frame['allow_vm'] != 0 or
        frame['publish_seq'] == 0 or frame['publish_seq'] & 1 or frame['snapshot_id'] != snapshot_id):
        raise ValueError('Wrong ABI, permission, incomplete publication or snapshot ID')
    raw_names = ['raw','delta','position','samples','tick_ms','gap_ms','valid','error','faults']
    speed_names = ['delta_counts','rpm','linear_mps','timestamp_ms','interval_ms','sample_count',
                   'valid','fresh','status','age_ms','reserved']
    for index,name in enumerate(('right_a','left_b')):
        raw = dict(zip(raw_names,struct.unpack_from('<Iiq6I',data,64+40*index)))
        speed = dict(zip(speed_names,struct.unpack_from('<qff8I',data,144+48*index)))
        if speed['valid'] not in (0,1) or speed['fresh'] not in (0,1) or speed['status'] >= len(STATUSES):
            raise ValueError('Invalid speed flags/status')
        if speed['valid']:
            if (speed['status'] != 2 or speed['fresh'] != 1 or speed['interval_ms'] == 0 or
                not math.isfinite(speed['rpm']) or not math.isfinite(speed['linear_mps'])):
                raise ValueError('Invalid valid-speed representation')
        else:
            if not math.isnan(speed['rpm']) or not math.isnan(speed['linear_mps']):
                raise ValueError('Invalid outputs must carry NaN')
            speed['rpm'] = speed['linear_mps'] = None  # Strict JSON, not nonstandard NaN.
        speed['status_name'] = STATUSES[speed['status']]
        frame[name] = {'raw_electrical':raw,'speed_normalized':speed}
    return frame

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='action',required=True)
    a = sub.add_parser('inspect');a.add_argument('elf',type=Path);a.add_argument('--nm')
    a = sub.add_parser('decode');a.add_argument('binary',type=Path);a.add_argument('--snapshot-id',required=True,type=lambda s:int(s,0))
    args = p.parse_args()
    try:
        result = inspect(args.elf,args.nm) if args.action == 'inspect' else decode(args.binary.read_bytes(),args.snapshot_id)
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        p.error(str(exc))
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__ == '__main__':
    main()
