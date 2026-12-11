import datetime,hashlib,json,os,pathlib,subprocess,sys,time
root=pathlib.Path('/home/kietnt/Projects/graduation-thesis-wheelchair')
s=root/'docs/testing/evidence/M9_THREE_BOARD_HARDWARE/session_20261210_01'; label=sys.argv[1]; cmd=sys.argv[2:]
log=s/(label+'.txt'); assert not log.exists(),str(log)
if label.startswith('flash_'):
 manifest=json.loads((s/'preparation.json').read_text())
 for target in manifest['artifacts']:
  for a in target['artifacts']:
   assert hashlib.sha256((root/a['path']).read_bytes()).hexdigest()==a['sha256'],a['path']
  if 'config' in target:
   a=target['config']; assert hashlib.sha256((root/a['path']).read_bytes()).hexdigest()==a['sha256']
start=datetime.datetime.now(datetime.timezone.utc).isoformat(); t=time.monotonic()
p=subprocess.run(cmd,cwd=os.getcwd(),stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
log.write_bytes(p.stdout)
rec={'started_at_utc':start,'command':cmd,'cwd':os.getcwd(),'exit_code':p.returncode,'elapsed_seconds':time.monotonic()-t,'raw_log':str(log.relative_to(root)),'sha256':hashlib.sha256(p.stdout).hexdigest()}
(s/(label+'.command.json')).write_text(json.dumps(rec,indent=2)+'\n')
print(p.stdout.decode(errors='replace'));print('RECORDED',label,'exit',p.returncode)
sys.exit(p.returncode)
