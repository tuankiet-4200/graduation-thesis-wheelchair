from pathlib import Path
import json,datetime,hashlib,subprocess,shutil
r=Path.cwd();e=r/'docs/testing/evidence/M9_ACK_D1_HARDWARE/session_20261211_01';e.mkdir(parents=True,exist_ok=False);(e/'serial').mkdir();(e/'reproduction').mkdir()
v=json.loads((r/'docs/testing/evidence/M9_ACK/software_20261211_01/verification.json').read_text());h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,s in v['source_sha256'].items():assert h(r/n)==s,n
for a in v['build']['artifacts']:assert h(r/a['path'])==a['sha256']
b=next(x for x in v['build']['artifacts'] if x['path'].endswith('.bin'));assert b['bytes']==32368 and b['sha256']=='a3b807106ecc80873383c4e9fa405b696b3d287d391dbb4545adcf28a40da161'
(e/'preparation.json').write_text(json.dumps({'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'operator_confirmation':'Đúng tất cả, cho phép flash/test D1 VM-OFF','conditions':['VM disconnected','UART PA2->G16/G17->PA3 common GND','all3logic power connected','Hand/K0 released','Neutral fixed'],'D1':v['build'],'source_sha256':v['source_sha256'],'mode':'Hardware only; one K0 attempt after stable baseline; stop at ARM_GATE or identified reject/cancel; no code/build/new candidate','HEAD':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()},indent=2,ensure_ascii=False)+'\n')
(e/'git_status_before.txt').write_text(subprocess.check_output(['git','status','--short'],text=True));shutil.copy2(r/'docs/testing/evidence/M9_ACK/software_20261211_01/symbols_sized.txt',e/'D1_symbols.txt');shutil.copy2(r/'docs/testing/evidence/M9_ACK/software_20261211_01/logs/layouts.txt',e/'D1_layouts.txt')
for n in ['run','serial','snapshot']:
 s=Path('/tmp/m9v5_'+n+'.py').read_text().replace('M9_V5_HARDWARE/session_20261210_01','M9_ACK_D1_HARDWARE/session_20261211_01')
 if n=='snapshot':
  s=s.replace('M9_TIMEBASE/software_20261210_01','M9_ACK/software_20261211_01').replace("phase='V5'","phase='ACK_D1'").replace('V5_symbols.txt','D1_symbols.txt')
  s=s.replace('(0x40021010,4)]',"(0x40021010,4),(sy['g_sf_ack_diag'],552)]")
  marker="out['command']=cmd;"
  insert="""\n# D1 schema from the accepted ELF,552bytes; first snapshots freeze valid-last.\nd=sy['g_sf_ack_diag'];out['ack_diag']=dict(zip(['version','physical_presses','physical_releases','physical_press_ms','api_rejected','input_levels','rising_edges','eligible_edges','rejected_edges','candidates','prepare_selected','retries','recoveries_committed','cancelled','neutral_staged','neutral_committed','staged_at','staged_issued_at','neutral_commit_ms','neutral_issued_at','neutral_seq'],w(d,21)))\nout['ack_diag']['retry_reason_counts']=list(w(d+84,16))\nfor name,offset in [('edge',152),('prepare',232),('retry',312),('terminal',392),('api_reject',472)]:\n raw=b(d+offset,80);vals=struct.unpack_from('<12I',raw);snap=dict(zip(['valid','at_ms','event','reason','faults','state','phase','flags','neutral_at','basis_at','neutral_age_ms','basis_age_ms'],vals));snap['epoch']=hex(struct.unpack_from('<Q',raw,48)[0]);snap.update(zip(['watermark','committed','rollbacks','detail0','detail1'],struct.unpack_from('<5I',raw,56)));out['ack_diag'][name]=snap\n"""
  assert marker in s;s=s.replace(marker,insert+marker)
 Path('/tmp/m9d1_'+n+'.py').write_text(s)
print('D1 artifact/config/source identities verified; new hardware session ready')
