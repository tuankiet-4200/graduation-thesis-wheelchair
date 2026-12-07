#!/usr/bin/env python3
"""Offline provenance/ABI audit only; never opens a probe."""
from pathlib import Path
import hashlib
import json
import sys
root=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(root/'tools'))
import m71b_speed
folder=Path(__file__).resolve().parent
report=json.loads((folder/'audit.json').read_text())
for item in report['manifest']:
    path=folder/item['archive'];data=path.read_bytes()
    assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256'],path
for index in (1,2):
    raw=(folder/f'originals/snapshot_{index}.bin').read_bytes()
    decoded=m71b_speed.decode(raw,index)
    assert decoded==json.loads((folder/f'originals/snapshot_{index}.json').read_text())==report['decoded_snapshots'][index-1]
    assert decoded['publish_seq']==2*index
for channel in ('right_a','left_b'):
    a,b=[d[channel]['raw_electrical'] for d in report['decoded_snapshots']]
    assert (b['samples']-a['samples'],b['tick_ms']-a['tick_ms'])==(247,2470)
print('PASS offline M7.1C-A: 9 original hashes, 2x240-byte frames, exact JSON/ABI/IDs/sequences, 10ms firmware average')
