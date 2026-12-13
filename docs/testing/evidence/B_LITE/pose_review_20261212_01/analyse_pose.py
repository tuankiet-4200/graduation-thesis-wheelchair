"""Offline geometry on recorded console values only. No synthetic sensor injection."""
from pathlib import Path
import hashlib,itertools,json,math,re,sys,datetime
R=Path(__file__).resolve().parents[5];S=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tools'));from capture_b_lite_hand import parse,ANSI
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
D=R/'docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/hand_console_20261212_123452_osa9tqnh'
manifest=json.loads((D/'manifest.json').read_text());summary=json.loads((D/'summary.json').read_text());identity=json.loads((D/'identity.json').read_text())
for n,x in manifest['files'].items():assert (D/n).stat().st_size==x['bytes'] and sha(D/n)==x['sha256'],n
chunks=b''.join(bytes.fromhex(json.loads(line)['bytes_hex']) for line in (D/'received.jsonl').read_text().splitlines());assert chunks==(D/'raw.bin').read_bytes()
text=ANSI.sub('',chunks.decode(errors='replace'));lines=text.splitlines();poses=[];acc=[]
for line in lines:
 p=parse(line)
 if p:
  ref=re.search(r'refP=([-\d.]+) refR=([-\d.]+)',line);assert ref
  p.update(refP=float(ref[1]),refR=float(ref[2]));poses.append(p)
 a=re.search(r'ax=([-\d.]+)g ay=([-\d.]+)g az=([-\d.]+)g',line)
 if a:acc.append(tuple(map(float,a.groups())))
assert len(poses)==len(summary['rows'])==len(acc)==40
keys=['state','reason','cal','need_neutral','raw','db','why','q','intent','diag_ok','pitch_rel','roll_rel']
for p,row in zip(poses,summary['rows']):assert all(p[k]==row[k] for k in keys)
assert all(p['state']=='INVALID' and p['reason']=='POSE' and p['cal']==1 and p['raw']==1 and p['db']==0 and p['why']==2 and p['q']==p['intent']==0 for p in poses)
assert len({(p['refP'],p['refR']) for p in poses})==1
refP,refR=poses[0]['refP'],poses[0]['refR']
wrap=lambda v:(v+180)%360-180
def geometry(v):
 x,y,z=v;p=math.degrees(math.atan2(-x,math.sqrt(y*y+z*z)));r=math.degrees(math.atan2(y,z))
 return dict(norm_g=math.sqrt(x*x+y*y+z*z),absolute_pitch_deg=p,absolute_roll_deg=r,
             derived_relative_pitch_deg=wrap(p-refP),derived_relative_roll_deg=wrap(r-refR))
g=[geometry(a) for a in acc];ranges={k:[min(p[k] for p in g),max(p[k] for p in g)] for k in g[0]}
bounded=[]
for v in acc:
 for offsets in itertools.product([-.005,.005],repeat=3):
  derived=geometry([a+offset for a,offset in zip(v,offsets)])['derived_relative_roll_deg'];bounded.extend([derived-.05,derived+.05])
assert abs(refP)<60 and all(.8<p['norm_g']<1.2 and abs(p['absolute_pitch_deg'])<60 and abs(p['derived_relative_pitch_deg'])<60 and abs(p['derived_relative_roll_deg'])>60 for p in g)
assert min(bounded)>60
m=R/identity['manifest'];v=json.loads(m.read_text());assert sha(m)==identity['manifest_sha256']
for n,h in v['source_sha256'].items():assert sha(R/n)==h,n
for board in [*v['profiles'].values(),*v['esp_builds'].values()]:
 for a in board['artifacts']:assert sha(R/a['path'])==a['sha256']
result=dict(status='OFFLINE EVIDENCE/GEOMETRY VERIFIED; physical recalibration needed, no firmware defect established',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hardware_access=False,firmware_changed=False,target_build=False,capture=str(D.relative_to(R)),manifest_sha256=sha(D/'manifest.json'),candidate_manifest_sha256=sha(m),diagnostic_rows=40,acceleration_rows=40,reference={'pitch_deg':refP,'roll_deg':refR},derived_ranges=ranges,relative_roll_bound_including_log_rounding_deg=[min(bounded),max(bounded)],conditions={'calibration_POSE':'abs(reference_pitch)>60','runtime_POSE':'abs(absolute_pitch)>60 OR abs(wrap(relative_pitch))>60 OR abs(wrap(relative_roll))>60','supported_trigger':'runtime relative roll outside60deg around retained reference','not_trigger_in_recorded_values':['gravity magnitude','absolute pitch','relative pitch']},zero_angles='Explicit invalidation fallback; not measured Neutral',cause='Recorded current +Z pose differs from retained calibrated reference; why/how pose changed is not recorded',coordinate_system='Same MPU sensor axes/atan2 formulas at calibration and runtime; wrapping retained; normalized vector scale does not change angles',recovery='Return to retained reference + Neutral dwell, or explicitly recalibrate Hand at the intended fixed Neutral. No validity/safety bypass.',limitations=['Accelerometer log values rounded to0.01g and reference to0.1deg; conservative corner bounds still exclude60deg','IMU and classifier logs coalesced at different timestamps, not every rejected20ms acquisition','No new physical READY/motion PASS; no operator blame or sensor-defect attribution'])
p=S/'verification.json';assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'reference':result['reference'],'ranges':ranges,'rounded_roll_bounds':result['relative_roll_bound_including_log_rounding_deg'],'result':result['status']},indent=2))
