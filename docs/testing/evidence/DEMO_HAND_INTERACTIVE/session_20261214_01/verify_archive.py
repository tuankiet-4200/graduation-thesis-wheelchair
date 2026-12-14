#!/usr/bin/env python3
"""Offline SHA256/read/restore check, never builds or accesses devices.

Default: restore and rehash a disposable copy. --restore DIR keeps restored
payload at original relative paths; existing conflicts/symlinks fail, not overwrite.
"""
from pathlib import Path,PurePosixPath
import argparse
import hashlib
import json
import shutil
import tarfile
import tempfile

R=Path(__file__).resolve().parents[5]
O=Path(__file__).resolve().parent
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def verify(destination):
    registry=json.loads((O/'archive_inventory.json').read_text());archive=R/registry['archive']
    assert archive.stat().st_size==registry['archive_bytes'] and sha(archive)==registry['archive_sha256']
    for parent in registry['previous_archives']:
        p=R/parent['path'];assert p.stat().st_size==parent['bytes'] and sha(p)==parent['sha256'],p
    destination=destination.absolute();assert not destination.is_symlink()
    destination.mkdir(parents=True,exist_ok=True);seen=set();restored=0
    with tarfile.open(archive,'r|gz') as t:
        for member in t:
            name=PurePosixPath(member.name)
            assert member.isfile() and not name.is_absolute() and '..' not in name.parts
            assert member.name in registry['files'] and member.name not in seen
            seen.add(member.name);expected=registry['files'][member.name]
            assert member.size==expected['bytes']
            target=destination/str(name)
            assert not any(p.is_symlink() for p in [target,*target.parents]),target
            target.parent.mkdir(parents=True,exist_ok=True)
            existed=target.exists();digest=hashlib.sha256();bytes_read=0
            if existed:assert target.is_file() and target.stat().st_size==expected['bytes'] and sha(target)==expected['sha256'],'Refuse overwrite: '+str(target)
            source=t.extractfile(member);assert source is not None
            if existed:
                with source:
                    for block in iter(lambda:source.read(1024*1024),b''):digest.update(block);bytes_read+=len(block)
            else:
                with source,target.open('xb') as output:
                    for block in iter(lambda:source.read(1024*1024),b''):
                        output.write(block);digest.update(block);bytes_read+=len(block)
                target.chmod(member.mode & 0o777);restored+=1
            assert bytes_read==expected['bytes'] and digest.hexdigest()==expected['sha256']
            assert target.stat().st_size==expected['bytes'] and sha(target)==expected['sha256'],target
    assert seen==set(registry['files'])
    manifest=destination/registry['firmware_manifest']
    assert sha(manifest)==registry['firmware_manifest_sha256']
    for item in registry['selected_artifacts']:
        p=destination/item['path'];assert p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],p
    # Recheck existing original evidence bytes; this verifier must never mutate it.
    for name,expected in registry['files'].items():
        original=(Path(registry['Voice_source_original_root'])/name.removeprefix('voice_repository/')) if name.startswith('voice_repository/') else R/name
        if original.exists():assert original.stat().st_size==expected['bytes'] and sha(original)==expected['sha256'],original
    summary={'archive_sha256':registry['archive_sha256'],'archive_bytes':registry['archive_bytes'],
             'archive_members_fully_read_and_rehashed':len(seen),'restored_or_identical_files_verified':len(seen),
             'new_files_created_in_destination':restored,'selected_artifacts_verified':len(registry['selected_artifacts']),
             'original_files_unchanged':True,'previous_archive_hashes_verified':len(registry['previous_archives']),
             'no_build_or_device_access':True,'fresh_git_clone_requires_local_archive':True}
    print(f"PASS archive/full restore: {len(seen)} members, {len(registry['selected_artifacts'])} selected artifacts; no build/device access.")
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--restore',type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    if a.report:assert not a.report.exists(),'Do not overwrite a verification receipt'
    if a.restore:result=verify(a.restore)
    else:
        with tempfile.TemporaryDirectory(prefix='demo_hand_archive_restore_') as temporary:result=verify(Path(temporary))
    if a.report:a.report.write_text(json.dumps(result,indent=2)+'\n')
