"""Local packaging only. No builds, hardware, commit or tag mutations."""
from pathlib import Path
import datetime
import hashlib
import json
import re
import subprocess
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
rel=lambda p:str(p.relative_to(R))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,v:p.write_text(json.dumps(v,indent=2)+'\n')
parent=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/software_20261214_01/final_manifest.json'
v=json.loads(parent.read_text());baseline=json.loads((O/'baseline.json').read_text())
p=json.loads((O/'powered/verification.json').read_text());h=json.loads((O/'hand/verification.json').read_text())
assert p['status']==h['status']=='PASS'
for record in (p,h):
    assert all(sha(R/n)==s for n,s in record['source_sha256'].items())
assert len([c for c in p['commands'] if c['log'].endswith('_build.txt')])==1
assert len([c for c in h['commands'] if c['log'].endswith('_build.txt')])==1
logs=['focused.log','retained_and_responsive.log','waiting_loss.log','hand_app.log','gesture_retained.log','capture_test.log','evidence_review_second.log']
assert all((O/n).exists() for n in logs)
assert 'PASS responsive classifier/control: 7 cases/2862 checks' in (O/'retained_and_responsive.log').read_text()
assert len(re.findall(r'PASS HAND V2 actual UART/output', (O/'focused.log').read_text()+(O/'waiting_loss.log').read_text()))==76
tests={'status':'PASS software-only focused gates; hardware pending','logs_sha256':{n:sha(O/n) for n in logs},
    'core':{'cases':11,'checks_each':3571,'normal_sanitizer':True},
    'actual_UART_output':{'cases':19,'profiles':[0,1],'normal_sanitizer':True,'executions':76},
    'classifier_coupled':{'cases':7,'checks_each':2862,'normal_sanitizer':True,'modeled_only':True,
        'Neutral_latency_ms':{'30deg_s':{'old':540,'new':400},'90deg_s':{'old':320,'new':200}}},
    'retained_gesture_checks_each':296,'cap_fault':{'cases':6,'checks_each':54166,'normal_sanitizer':True},
    'V1_default_core':'13/5328 normal/sanitizer','backend':'13/2764 normal/sanitizer',
    'actual_Hand_app':'3 cases normal/sanitizer','retained_Voice_native':'8cases x2profiles xnormal/sanitizer=32',
    'capture_decoder_cues':'2 pure Python cases',
    'development_failures_preserved':'Early fixture trajectories crossed genuine Neutral, so resume was correctly permitted; fixed paths avoid Neutral. Initial tests expected old global revoke. No firmware deadline relaxed to satisfy tests.'}
write(O/'tests.json',tests)

# Preserve/prove old candidates rather than copying over any prior artifact.
old_paths=[parent,R/v['rollback']['manifest'],R/'docs/testing/evidence/B_LITE/M9_2_VOICE/startup_assist_20261214_01/final_manifest.json']
artifacts={}
def collect(x):
    if isinstance(x,dict):
        if all(k in x for k in ('path','bytes','sha256')):
            path=R/x['path'];assert path.stat().st_size==x['bytes'] and sha(path)==x['sha256'],path
            artifacts[x['path']]={'bytes':x['bytes'],'sha256':x['sha256']}
        for c in x.values():collect(c)
    elif isinstance(x,list):
        for c in x:collect(c)
for q in old_paths:collect(json.loads(q.read_text()))
assert sha(parent)==baseline['V2_manifest_sha256']
tag_commit=subprocess.check_output(['git','rev-parse','demo-hand-interactive-v1^{commit}'],cwd=R,text=True).strip()
assert tag_commit==v['rollback']['commit']=='31c3c96371dd50e0e099d04f2bbbbb7df6796c57'
archive=R/v['rollback']['archive'];assert archive.stat().st_size==v['rollback']['archive_bytes'] and sha(archive)==v['rollback']['archive_sha256']
changed={name:{'before':before,'after':sha(R/name)} for name,before in baseline['firmware'].items() if sha(R/name)!=before}
assert not any(n.startswith(('firmware/esp32_bridge/','firmware/stm32_controller/MotionControl/','firmware/stm32_controller/MotionMonitor/','firmware/stm32_controller/SpeedControl/','firmware/stm32_controller/EncoderSpeed/')) for n in changed)
assert 'firmware/common/icr/icr.c' not in changed
preservation={'status':'PASS','parent_manifests':{rel(q):sha(q) for q in old_paths},
    'old_artifacts_unchanged':artifacts,'V1_commit':tag_commit,
    'V1_archive':{'path':rel(archive),'bytes':archive.stat().st_size,'sha256':sha(archive)},
    'raw_hardware_files_verified_unchanged':json.loads((O/'hardware_review.json').read_text())['original_hardware_files_unchanged'],
    'firmware_changes_this_task':changed,'Bridge_application_Monitor_PI_encoder_pins_unchanged':True,
    'PC_Voice_changes':False,'hardware_access':False,'commit_push':False}
write(O/'preservation.json',preservation)

v.update(status='HAND V2 RESPONSIVENESS SOFTWARE/HOST/ONE STM32+ONE HAND BUILD PASS; NOT FLASHED/HARDWARE-VERIFIED',
    classification='Targeted HAND classifier/ordinary transition recovery plus readiness diagnostics; no demonstrated cold-boot root-cause fix',
    created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),hardware_access=False,git_mutations=False)
v['parent_manifest']={'path':rel(parent),'sha256':sha(parent),'scope':'Physically deployed V2 before this software-only task; preserved exact'}
v['profiles']['powered']={'profile':p['profile'],'verification':rel(O/'powered/verification.json'),
    'snapshot':p['snapshot'],'hand_diagnostics':p['hand_diagnostics'],'artifacts':p['artifacts']}
v['esp_builds']['hand']={'verification':rel(O/'hand/verification.json'),'artifacts':h['artifacts']}
v['source_provenance']={'firmware_delta':rel(O/'preservation.json'),
    'STM32_build_source_hashes':rel(O/'powered/verification.json'),'Hand_build_source_hashes':rel(O/'hand/verification.json')}
c=v['Hand_V2_contract'];c['transition']='Ordinary ambiguity/direct change: urgent PRESS-only restriction, consume old intent, retain control; genuine new Neutral/new intent then direction; never old-command auto-resume'
c['deadline_ms'].update(gesture_dwell=120,Neutral_dwell=40)
c['classifier_deployed_old']={'enter_deg':12,'Neutral_deg':10,'dwell_ms':120,'sample_ms':20,'filter_tau_ms':80}
c['classifier_candidate']={'enter_deg':14,'Neutral_deg':12,'Neutral_dwell_ms':40,'direction_dwell_ms':120,'sample_ms':20,'filter_tau_ms':80,'minimum_Neutral_acquisitions_nominal':3}
c['cold_boot_diagnosis']='OPEN unique physical/runtime cause; first observed comm cause companion only; no deadline relaxation'
v['tests']={'path':rel(O/'tests.json'),'sha256':sha(O/'tests.json'),'software_only':True}
v['build']={'STM32_powered':rel(O/'powered/verification.json'),'Hand':rel(O/'hand/verification.json'),
    'target_builds_each':1,'Bridge_builds':0,'STM32_warnings':p['warnings'],'Hand_warnings':h['warnings']}
v['retained_bridge'].update(parent_manifest=rel(parent),parent_manifest_sha256=sha(parent))
v['previous_V2_rollback_candidate']={'manifest':rel(parent),'sha256':sha(parent),'deployment_not_approved':True}
v['preservation']={'path':rel(O/'preservation.json'),'sha256':sha(O/'preservation.json')}
v['runbook']='docs/testing/B_LITE_HAND_V2_RESPONSIVENESS_RUNBOOK.md'
v['closeout']='docs/testing/B_LITE_HAND_V2_RESPONSIVENESS_CLOSEOUT.md'
v['limitations']=['NOT flashed/hardware-verified','Cold-boot/readiness cause unresolved; source/comm diagnostics required',
    'Modeled classifier latency is not measured hardware latency','True invalid/FAST_MOTION/comm loss still requires new press',
    'Ground/standalone/full B2/full safety/controlled loss-reset and Motor A tuning remain OPEN; Voice deferred']
assert v['esp_builds']['bridge']==json.loads(parent.read_text())['esp_builds']['bridge']
collect(v)
write(O/'final_manifest.json',v)
print('PASS manifest and preservation; no hardware access')
for record in [p,h]:
    print(next(a for a in record['artifacts'] if a['path'].endswith('.bin')))
print('Manifest SHA256',sha(O/'final_manifest.json'))
