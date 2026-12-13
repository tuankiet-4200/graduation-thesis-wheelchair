#!/usr/bin/env python3
"""One-time offline archive; no firmware/build/device/Git mutations."""
from pathlib import Path
import collections
import hashlib
import json
import re
import tarfile

R=Path(__file__).resolve().parents[5]
O=Path(__file__).resolve().parent
ROOTS=('docs/testing/evidence/B2_ICR','docs/testing/evidence/B_LITE')
CACHE_DIRS={'work','build','CMakeFiles','__pycache__','managed_components','serial_bin','.git','.cache'}
CACHE_SUFFIXES={'.o','.obj','.a','.d','.su','.cyclo','.pyc','.jar','.ninja','.gcda','.gcno'}
ARCHIVE='archives/m9_1_hand_bench_20261213/m9_1_evidence_firmware.tar.gz'

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def main():
    destination=R/ARCHIVE
    assert not destination.exists() and not (O/'archive_inventory.json').exists(),'Never overwrite an archive/inventory'
    payload={};excluded={};findings=[]
    credential=re.compile(r'''(?im)^\s*(?:#define\s+)?["']?(CONFIG_[A-Z0-9_]*(?:PASSWORD|PASSWD|PSK|SSID|SECRET|API_KEY)|password|passwd|api_key|secret_key)["']?\s*(?:=|:|\s)\s*["']([^"'\n]+)["']''')
    for root in ROOTS:
        for p in sorted((R/root).rglob('*')):
            n=p.relative_to(R).as_posix();parts=p.relative_to(R/root).parts
            if p.is_dir():continue
            if any(part in CACHE_DIRS for part in parts) or p.suffix in CACHE_SUFFIXES or p.name.endswith('.lock') or p.name in ('build.ninja','.ninja_log','.ninja_deps'):
                excluded[n]={'bytes':p.lstat().st_size,'reason':'generated work/cache/intermediate; original retained'};continue
            assert not p.is_symlink(),p
            if not p.is_file():continue
            payload[n]={'bytes':p.stat().st_size,'sha256':sha(p)}
            # Private generated configs are permitted in the ignored local
            # archive, never implicitly promoted into the Git staging list.
            try:text=p.read_text()
            except UnicodeError:continue
            for m in credential.finditer(text):
                value=m[2]
                findings.append({'path':n,'line':text.count('\n',0,m.start())+1,'field':m[1],
                                 'value_length':len(value),'value_sha256':hashlib.sha256(value.encode()).hexdigest(),
                                 'placeholder':value.lower() in {'your_ssid','your_password','change_me','changeme','password','ssid','test','example','mock','12345678'}})
    current='docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json'
    manifest=json.loads((R/current).read_text());required=[]
    for board in [*manifest['profiles'].values(),*manifest['esp_builds'].values()]:
        for item in board['artifacts']:
            assert item['path'] in payload and payload[item['path']]=={'bytes':item['bytes'],'sha256':item['sha256']},item['path']
            required.append(item)
    assert len(required)==22
    (O/'archive_credential_scan.json').write_text(json.dumps({'secret_values_printed':False,'scope':'Ignored local archive payload, not Git staging','findings':findings},indent=2)+'\n')
    (O/'excluded_cache.json').write_text(json.dumps({'originals_unchanged':True,'files':excluded},indent=2)+'\n')
    print(f'Inventory ready: {len(payload)} preserved files/{sum(v["bytes"] for v in payload.values())} bytes; {len(excluded)} cache files retained locally/excluded. Credential candidates: {len(findings)} (values not printed).',flush=True)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tarfile.open(destination,'w:gz',compresslevel=6) as archive:
        for n in payload:archive.add(R/n,arcname=n,recursive=False)
    destination.chmod(0o600)
    old=[('archives/m9_before_icr_20261211/m9_sources_tests_evidence_firmware.tar.gz','e9e00acdcaa6ac7147ccd496c9eec572e232d3e2b7c8c52b0b94c4be689de781'),
         ('archives/b1_icr_checkpoint_20261211/b1_evidence_firmware.tar.gz','e502b6e9b41a742e60e8f0ff8144933f9930340e6cfcc57358a5e4a1766e621c')]
    parents=[]
    for n,digest in old:
        assert sha(R/n)==digest,n
        parents.append({'path':n,'bytes':(R/n).stat().st_size,'sha256':digest,'scope':'Existing historical archive, unchanged; prior B1 verifier handles its restoration'})
    registry={'schema':1,'archive':ARCHIVE,'archive_bytes':destination.stat().st_size,'archive_sha256':sha(destination),
              'path_mapping':'Archive member equals original repository-relative path; originals retained, no deletion/move/untracking',
              'local_only':'Archive excluded from Git; copy it alongside checkout/inventory when transferring. Not an off-machine backup.',
              'firmware_manifest':current,'firmware_manifest_sha256':sha(R/current),'selected_artifacts':required,
              'previous_archives':parents,'excluded_cache_manifest':'excluded_cache.json','files':payload}
    (O/'archive_inventory.json').write_text(json.dumps(registry,indent=2)+'\n')
    print(f'Archive created: {ARCHIVE}, {registry["archive_bytes"]} bytes SHA256={registry["archive_sha256"]}',flush=True)

if __name__=='__main__':main()
