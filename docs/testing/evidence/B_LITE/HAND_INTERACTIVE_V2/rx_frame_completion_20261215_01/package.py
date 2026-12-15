"""Local final packaging only; no build/device/git mutation."""
from pathlib import Path
import datetime
import hashlib
import json
import subprocess
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent;T=O.parent/'runtime_review_20261215_01'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rel=lambda p:str(p.relative_to(R))
write=lambda p,v:p.write_text(json.dumps(v,indent=2)+'\n')
parent=O.parent/'responsiveness_20261214_01/final_manifest.json';v=json.loads(parent.read_text())
assert sha(parent)=='4890dd0e616ba86b4fbd5778102731599590d5d81a81b7d68b315a949e40594c'
p=json.loads((O/'powered/verification.json').read_text());assert p['status']=='PASS' and not p['warnings']
assert sum(c['log'].endswith('_build.txt') for c in p['commands'])==1
assert all(sha(R/n)==h for n,h in p['source_sha256'].items())
assert p['snapshot']['words']==88 and p['hand_diagnostics']['words']==45 and p['hand_diagnostics']['version']==0xB2D20002

protected={}
def collect(x):
    if isinstance(x,dict):
        if all(k in x for k in ('path','bytes','sha256')):
            q=R/x['path'];assert q.stat().st_size==x['bytes'] and sha(q)==x['sha256'],q
            protected[x['path']]={'bytes':x['bytes'],'sha256':x['sha256']}
        for a in x.values():collect(a)
    elif isinstance(x,list):
        for a in x:collect(a)
collect(v)
old_protection=json.loads((parent.parent/'preservation.json').read_text())
for n,a in old_protection['old_artifacts_unchanged'].items():
    q=R/n;assert q.stat().st_size==a['bytes'] and sha(q)==a['sha256'];protected[n]=a
hand=json.loads((parent.parent/'hand/verification.json').read_text())
assert all(sha(R/n)==h for n,h in hand['source_sha256'].items()),'Hand/Bridge/common source changed'
for inv in [T/'input_inventory.json',O.parent/'readiness_review_20261215_01/input_inventory.json']:
    for n,a in json.loads(inv.read_text()).items():
        q=R/n;assert q.stat().st_size==a['bytes'] and sha(q)==a['sha256'],q
tag=subprocess.check_output(['git','rev-parse','demo-hand-interactive-v1^{commit}'],cwd=R,text=True).strip()
assert tag=='31c3c96371dd50e0e099d04f2bbbbb7df6796c57'
archive=R/v['rollback']['archive'];assert sha(archive)==v['rollback']['archive_sha256']
protection={'status':'PASS','parent_manifest_sha256':sha(parent),'protected_old_artifacts':protected,
    'Hand_Bridge_common_sources_unchanged':True,'V1_commit':tag,'V1_archive_sha256':sha(archive),
    'hardware_input_inventories_verified':[rel(T/'input_inventory.json'),rel(O.parent/'readiness_review_20261215_01/input_inventory.json')],
    'hardware_access':False,'commit_push':False}
write(O/'preservation.json',protection)
logs={rel(q):sha(q) for q in [T/'baseline_two_frame.log',T/'characterization_final.log',T/'tail_latest.log',
    O/'old_fails_new_regression.log',O/'hand_regression.log',O/'shared_uart_regression.log',O/'decoder.log']}
assert (T/'tail_latest.log').read_text().count('PASS tail safety')==20
assert (O/'hand_regression.log').read_text().count('PASS HAND V2 actual UART/output')==76
assert (O/'shared_uart_regression.log').read_text().count('PASS Voice session native')==16
assert (O/'shared_uart_regression.log').read_text().count('PASS B-Lite actual B2 gate')==16
tests={'status':'PASS focused host gates; hardware unverified','logs_sha256':logs,
    'before_fails_after_passes':'Same98-byte HELLO+released Hand burst, modeled17ms service schedule; old tail waits>20ms, new completes98 bytes in first service.',
    'model_limit':'Scheduling assumptions explicit; no actual CPU cost/queue waveform measured by host test.',
    'core_queue_wrap_console':'3 core/queue cases +4 actual console cases xnormal/sanitizer=14 executions',
    'tail_safety':'STOP/no next-frame replay, CRC, residence21, time budget20, original proof expiry;5 cases x2profiles xnormal/sanitizer=20',
    'HAND_regression':'19 cases x2profiles xnormal/sanitizer=76',
    'shared_VOICE_UART':'8 cases xnormal/sanitizer powered profile1 with actual V2/Hand30 flags=16',
    'default_UART':'8 cases xnormal/sanitizer profile1, V2 off=16','decoder':'2 Python tests',
    'development_failures':'Initial local fixture Makefile/include naming and20ms equality assumption corrected; logs preserved. Residence guard remains strictly>20.'}
write(O/'tests.json',tests)

v['status']='STM32 RX FRAME-COMPLETION SOFTWARE/HOST/ONE BUILD PASS; NOT FLASHED/HARDWARE-VERIFIED'
v['classification']='Targeted scheduling correction candidate, not proof that all physical communication incidents are resolved'
v['created_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
v['parent_manifest']={'path':rel(parent),'sha256':sha(parent),'scope':'Exact currently deployed Hand771360/STM3237524/Bridge806384 preserved'}
v['profiles']['powered']={'profile':p['profile'],'verification':rel(O/'powered/verification.json'),
    'snapshot':p['snapshot'],'hand_diagnostics':p['hand_diagnostics'],'artifacts':p['artifacts']}
v['Hand_V2_contract']['STM32_RX_service']={'nominal_bytes':64,'partial_frame_extra_limit':49,'absolute_bytes_max':113,
    'extra_admission':'Only an incomplete frame, while elapsed RX service<20ms; stop at its delimiter. No next-frame extension.',
    'unchanged':'Original per-byte timestamps/residence>20, parserCRC, admission120, expiry160, RX200, service>20, STOP/fault guards.',
    'limits':'No WCET guarantee; per-byte guards reject a deadline crossed during work; no feedback starvation by unbounded draining.'}
v['diagnostic_scope']='Frozen companion version0xB2D20002/45 words; original88-word snapshot/wire3 unchanged. Per-stage maxima/current proof and last RX-residence event; not a full Bridge/Hand trace.'
v['source_provenance']={'STM32':rel(O/'powered/verification.json'),'before':rel(O/'before.json'),
    'retained_Hand_Bridge_common':rel(O/'preservation.json')}
v['tests']={'path':rel(O/'tests.json'),'sha256':sha(O/'tests.json'),'software_only':True}
v['build']={'STM32_powered':rel(O/'powered/verification.json'),'STM32_target_builds':1,'Hand_target_builds':0,'Bridge_target_builds':0,'warnings':p['warnings']}
v['retained_bridge']={'parent_manifest':rel(parent),'parent_manifest_sha256':sha(parent),'exact_candidate':True,'not_rebuilt_or_flashed':True}
v['retained_hand']={'parent_manifest':rel(parent),'parent_manifest_sha256':sha(parent),'exact_candidate':True,'not_rebuilt_or_flashed':True}
v['previous_V2_rollback_candidate']={'manifest':rel(parent),'sha256':sha(parent),'deployment_not_approved':True}
v['preservation']={'path':rel(O/'preservation.json'),'sha256':sha(O/'preservation.json')}
v['runtime_review']={'path':rel(T/'review.json'),'sha256':sha(T/'review.json')}
v['console_finding']='Two logged host inputs/one central MODE_RESULT1 do not identify first input fate. Context rejection/overflow/late-result characterized. Host newline prelude is line-sync workaround only; no Bridge firmware change.'
v['microphone']={'unchanged_in_this_task':True,'hardware':'DEFERRED until HAND sufficiently stable; no microphone/PC implementation or hardware test in this task'}
v['deployment_scope']='Separate approval: STM32-only powered profile with VM physically disconnected, full readback; Hand/Bridge unchanged. One released-Neutral120s gate before any conditional powered rehearsal.'
v['runbook']='docs/testing/B_LITE_HAND_RX_FRAME_RUNBOOK.md';v['closeout']='docs/testing/B_LITE_HAND_RX_FRAME_CLOSEOUT.md'
v['limitations']=['NOT FLASHED/HARDWARE-VERIFIED','Exact physical queue waveform/CPU cost remains unmeasured; candidate addresses a reproduced scheduler failure',
    'Mode first-input fate and previous Bridge STOP trigger remain unlocalized','No new freshness/motion/physical STOP guarantee; no deadline changes',
    'Hand/Bridge/VOICE software unchanged; Voice hardware deferred until stable HAND','Ground/standalone/full B2/full safety remain OPEN']
collect(v);write(O/'final_manifest.json',v)
print('PASS package; protected artifacts',len(protected));print(next(a for a in p['artifacts'] if a['path'].endswith('.bin')))
print('Manifest SHA256',sha(O/'final_manifest.json'))
