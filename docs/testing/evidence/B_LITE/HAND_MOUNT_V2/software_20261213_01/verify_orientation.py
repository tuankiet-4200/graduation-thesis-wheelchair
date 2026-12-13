#!/usr/bin/env python3
"""Offline raw evidence verification and a measured host-test fixture. No device I/O."""
from pathlib import Path
import hashlib,itertools,json,math,statistics,sys
R=Path(__file__).resolve().parents[6];sys.path.insert(0,str(R/'tools'))
import capture_b_lite_hand as reader
O=Path(__file__).resolve().parent
P=R/'docs/testing/evidence/B_LITE/hardware/comm_recovery_retest/final_hand_mount_20261213_v2/hand_orientation_20261212_182425_3nw4u0yq'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((P/'manifest.json').read_text())
for name,v in m['files'].items():assert (P/name).stat().st_size==v['bytes'] and sha(P/name)==v['sha256'],name
identity=json.loads((P/'identity.json').read_text());assert sha(R/identity['manifest'])==m['candidate_manifest_sha256']==identity['manifest_sha256']
s=json.loads((P/'summary.json').read_text());assert s['error'] is None and len(s['events'])==9 and not s['button_cue_sent']
assert s['serial_bytes_written']==s['modem_control_writes']==0
chunks=[json.loads(x) for x in (P/'received.jsonl').read_text().splitlines()]
assert b''.join(bytes.fromhex(c['bytes_hex']) for c in chunks)==(P/'raw.bin').read_bytes()
raw=[reader.parse_imu(x) for x in (P/'raw.bin').read_text(errors='replace').splitlines()];raw=[x for x in raw if x]
rows=s['imu_rows'];assert len(raw)==len(rows)==88
for a,b in zip(raw,rows):assert all(a[k]==b[k] for k in a)
gesture=[reader.parse(x) for x in (P/'raw.bin').read_text(errors='replace').splitlines()];gesture=[x for x in gesture if x]
assert len(gesture)==len(s['rows'])==88
for a,b in zip(gesture,s['rows']):assert all(a[k]==b[k] for k in a)
assert all(b['sample_count']-a['sample_count']==25 and b['esp_log_ms']-a['esp_log_ms']==500 for a,b in zip(rows,rows[1:]))
held=json.loads((P/'orientation.json').read_text());assert reader.orientation_summary(rows)==held and held['coverage_complete']
assert all(r.get('raw')==1 and r.get('intent')==0 for r in s['rows'])
def rotate(a):return [-a[1],-a[0],-a[2]]
def angles(a):return [math.degrees(math.atan2(-a[0],math.hypot(a[1],a[2]))),math.degrees(math.atan2(a[1],a[2]))]
ref=angles(rotate(held['phases']['NEUTRAL_INITIAL']['accel_median_g']))
stats={}
for label,record in held['phases'].items():
    rr=[r for r in rows if r['phase']==label and r['stable_window']]
    aa=[angles(rotate(r['accel_g'])) for r in rr]
    median=angles(rotate(record['accel_median_g']))
    stats[label]={'held_samples':len(rr),'native_accel_median_g':record['accel_median_g'],'native_gyro_median_dps':record['gyro_median_dps'],
                  'corrected_relative_pitch_roll_deg':[x-y for x,y in zip(median,ref)],
                  'relative_pitch_roll_range_deg':[[min(a[i]-ref[i] for a in aa),max(a[i]-ref[i] for a in aa)] for i in range(2)]}
def det(a):return sum(a[0][i]*(a[1][(i+1)%3]*a[2][(i+2)%3]-a[1][(i+2)%3]*a[2][(i+1)%3]) for i in range(3))
matches=[]
for perm in itertools.permutations(range(3)):
 for signs in itertools.product([-1,1],repeat=3):
  matrix=[[signs[i] if j==perm[i] else 0 for j in range(3)] for i in range(3)]
  if det(matrix)!=1:continue
  apply=lambda a:[signs[i]*a[perm[i]] for i in range(3)]
  if apply(held['phases']['NEUTRAL_INITIAL']['accel_median_g'])[2]<.8:continue
  zero=angles(apply(held['phases']['NEUTRAL_INITIAL']['accel_median_g']))
  good=True
  for name,index,sign in [('FORWARD',1,-1),('BACKWARD',1,1),('LEFT',0,-1),('RIGHT',0,1)]:
   val=[x-y for x,y in zip(angles(apply(held['phases'][name]['accel_median_g'])),zero)]
   good &= val[index]*sign>=12 and abs(val[1-index])<=10 and all(abs(x)<=60 for x in val)
  if good:matches.append(matrix)
matrix=[[0,-1,0],[-1,0,0],[0,0,-1]];assert matches==[matrix]
transition={}
for name in ['FORWARD','BACKWARD','LEFT','RIGHT']:
 rr=[r for r in rows if r['phase']==name and not r['stable_window']]
 axis=1 if name in ['FORWARD','BACKWARD'] else 0
 extreme=max(rr,key=lambda r:abs(r['gyro_dps'][axis]))
 transition[name]={'native_gyro_extreme_dps':extreme['gyro_dps'],'rotated_gyro_extreme_dps':rotate(extreme['gyro_dps']),'host_elapsed_s':extreme['elapsed_s']}
norms=[math.sqrt(sum(x*x for x in r['accel_g'])) for r in rows if r['stable_window']]
result={'status':'VERIFIED RAW ORIENTATION EVIDENCE','capture':str(P.relative_to(R)),'capture_manifest_sha256':sha(P/'manifest.json'),
        'host_elapsed_s':s['elapsed_s'],'raw_rows':len(rows),'HG_rows':len(s['rows']),'received_chunks_verified':len(chunks),
        'sample_count_range':[rows[0]['sample_count'],rows[-1]['sample_count']],'target_log_ms_range':[rows[0]['esp_log_ms'],rows[-1]['esp_log_ms']],
        'every_raw_gap_ms':500,'every_sample_counter_increment':25,'held_norm_range_g':[min(norms),max(norms)],'phase_statistics':stats,
        'host_raw_span_s':rows[-1]['elapsed_s']-rows[0]['elapsed_s'],
        'max_host_vs_target_progress_difference_ms':max(abs(1000*(r['elapsed_s']-rows[0]['elapsed_s'])-(r['esp_log_ms']-rows[0]['esp_log_ms'])) for r in rows),
        'sensor_to_hand_rotation':matrix,'determinant':det(matrix),'proper_rotation':True,'unique_among24_signed_axis_rotations_with_canonical_Neutral_Z_positive_and_existing_roll_minus_pitch_minus':True,
        'transition_gyro':transition,'limitations':'Rounded2Hz data establishes axis permutation/signs under the declared canonical Hand convention, not precise mechanical angles/high-rate gyro calibration. Operator confirms all physical phases. No UART campaign reopened.'}
(O/'orientation_verification.json').write_text(json.dumps(result,indent=2)+'\n')
lines=['/* Measured held medians only; repeating them at20ms is a HOST fixture, not reconstructed hardware samples. */',
       'static const float measured_accel[6][3] = {']
for key in ['NEUTRAL_INITIAL','FORWARD','BACKWARD','LEFT','RIGHT','NEUTRAL_FINAL']:
 lines.append('    {'+','.join(format(x,'.8f')+'f' for x in held['phases'][key]['accel_median_g'])+'}, /* '+key+' */')
lines.append('};\n')
(O/'measured_poses.h').write_text('\n'.join(lines));print('PASS88 raw rows,9 phases, all hashes/chunks, unique canonical proper axis rotation',matrix)
