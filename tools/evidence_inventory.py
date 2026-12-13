#!/usr/bin/env python3
"""Read-only Git/evidence inventory; creates one NEW summary, never cleans files."""
import argparse,collections,datetime,hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=R).decode()
def category(n):
 p=Path(n)
 if '/evidence/' in n:
  if any(x in p.parts for x in ['work','build','serial_bin','source_snapshot','source_snapshot_v2']) or p.suffix=='.lock':return '8_local_build_cache'
  if p.suffix in ['.bin','.elf','.hex','.map']:return '7_firmware_artifacts'
  if 'manifest' in p.name or any(x in p.name for x in ['hash','inventory','preservation','index']):return '5_manifests_hash_indexes'
  if p.suffix in ['.py','.c','.h','.sh'] and not p.name.startswith('before_'):return '2_reusable_test_tool_source'
  if p.name=='closeout_check.txt' or p.name.startswith('final_check'):return '4_test_summary_verification'
  if p.suffix in ['.json','.md'] and not any(x in p.parts for x in ['before','after','documents_before','documents_after']):return '4_test_summary_verification'
  return '6_raw_checkpoint_payload'
 if n.startswith('firmware/'):return '1_production_source_config'
 if n.startswith(('tools/','tests/')):return '2_reusable_test_tool_source'
 return '3_project_architecture_docs'
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--verify-before',type=Path);ap.add_argument('--tracked-before',type=Path);a=ap.parse_args()
 assert not a.out.exists(),'Use a new output filename; preserve earlier inventory'
 a.out.parent.mkdir(parents=True,exist_ok=True)
 # Reserve the new summary so the Git count includes this report itself.
 with a.out.open('x'):pass
 records=[];groups={};dirs=collections.Counter();types=collections.Counter()
 for line in git('status','--porcelain=v1','-uall').splitlines():
  state,n=line[:2],line[3:];p=R/n;size=p.stat().st_size if p.is_file() else 0;c=category(n)
  g=groups.setdefault(c,dict(files=0,bytes=0,tracked_modified=0,untracked=0));g['files']+=1;g['bytes']+=size;g['untracked' if state=='??' else 'tracked_modified']+=1
  records.append(dict(status=state,path=n,category=c,bytes=size));dirs['/'.join(Path(n).parts[:4])]+=1;types[Path(n).suffix or '<none>']+=1
 tracked=git('ls-files','-z').rstrip('\0').split('\0');staged=git('diff','--cached','--name-only').splitlines()
 v=dict(created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),branch=git('branch','--show-current').strip(),head=git('rev-parse','HEAD').strip(),changed_files=len(records),tracked_total=len(tracked),tracked_modified=sum(x['status']!='??' for x in records),untracked=sum(x['status']=='??' for x in records),staged=staged,categories=groups,directories=dict(dirs.most_common()),types=dict(types.most_common()),changes=records,hardware_access=False)
 if a.tracked_before:
  prior=json.loads(a.tracked_before.read_text());assert set(prior)==set(tracked),'Tracked paths changed';v['tracked_paths_unchanged']=True
 if a.verify_before:
  prior=json.loads(a.verify_before.read_text());missing=[];changed=[];same=0;historical=0
  for n,rec in prior.items():
   p=R/n
   if not p.is_file():missing.append(n);continue
   if p.stat().st_size!=rec['bytes'] or sha(p)!=rec['sha256']:changed.append(n)
   else:
    same+=1
    if n.startswith('docs/testing/evidence/'):historical+=1
  v['preservation']=dict(inventory=str(a.verify_before),inventory_sha256=sha(a.verify_before),total=len(prior),unchanged=same,historical_evidence_unchanged=historical,missing=missing,changed=changed)
  assert not missing,'Missing preserved file'
  assert not any(n.startswith('docs/testing/evidence/') for n in changed),'Historical evidence changed'
 with a.out.open('w') as f:json.dump(v,f,indent=2);f.write('\n')
 print(json.dumps({k:v[k] for k in ['changed_files','tracked_total','tracked_modified','untracked','staged','categories']},indent=2))
if __name__=='__main__':main()
