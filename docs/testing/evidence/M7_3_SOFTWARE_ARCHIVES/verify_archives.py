#!/usr/bin/env python3
"""Verify all original software-evidence bytes inside lossless bundles;no extraction,
build,device access or Git writes. --local also checks the retained expanded copies.
"""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,tarfile
D=Path(__file__).resolve().parent;R=D.parents[3]
def sha(raw):return hashlib.sha256(raw).hexdigest()
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--local',action='store_true');args=p.parse_args()
j=json.loads((D/'manifest.json').read_text());count=0
for archive in j['archives']:
    path=D/archive['archive'];assert sha(path.read_bytes())==archive['sha256']
    expected={r['path']:r for r in archive['files']};assert len(expected)==archive['file_count']
    with tarfile.open(path,'r:gz')as tf:
        assert len(tf.getmembers())==len(expected)and set(tf.getnames())==set(expected)
        for member in tf.getmembers():
            name=PurePosixPath(member.name);assert member.isfile()and not name.is_absolute()and '..'not in name.parts
            raw=tf.extractfile(member).read();r=expected[member.name];assert len(raw)==r['bytes']and sha(raw)==r['sha256']
            if args.local:assert (R/archive['original_directory']/member.name).read_bytes()==raw
    count+=len(expected)
print(f'PASS lossless M73 software evidence:2 bundles,{count} original files,all bytes/hashes preserved. No extraction/hardware/build/Git mutation.')
