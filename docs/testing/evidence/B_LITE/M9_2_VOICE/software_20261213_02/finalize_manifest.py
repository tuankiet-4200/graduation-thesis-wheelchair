#!/usr/bin/env python3
"""Offline M9.2 manifest/provenance; no hardware, firmware writes, Git mutations."""
from pathlib import Path
import ast, datetime, hashlib, json, subprocess
O=Path(__file__).resolve().parent
R=O.parents[5]
V=R.parent/'graduation-thesis-voice'
BASE='2f39dd5b612830e4f30d7abc00a0d7b085a2eedf'
VOICE_BASE='16db48ab75d24496ba17f5bcdaa3c67262192a66'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
relative=lambda p:str(p.relative_to(R))
def git(root,*args):return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()
def record(p):return {'path':relative(p),'bytes':p.stat().st_size,'sha256':sha(p)}
def changed(root):
    paths=set(git(root,'diff','--name-only').splitlines())
    paths.update(git(root,'ls-files','--others','--exclude-standard','--','firmware','tests/icr_lite','tools/voice').splitlines())
    return {p:sha(root/p) for p in sorted(paths) if (root/p).is_file() and
        (Path(p).suffix in ('.c','.h','.py') or Path(p).name in ('CMakeLists.txt','Kconfig.projbuild','Makefile'))}
builds={}
for stage in ('bridge','vmoff','powered'):
    p=O/stage/'verification.json';v=json.loads(p.read_text());assert v['status']=='PASS'
    for a in v['artifacts']:
        f=R/a['path'];assert f.stat().st_size==a['bytes'] and sha(f)==a['sha256']
    for name,h in v['source_sha256'].items():assert sha(R/name)==h, 'Build source changed: '+name
    builds[stage]=v
for before,after in (('bridge','vmoff'),('vmoff','powered')):
    assert builds[before]['commands'][-1]['ended_utc']<=builds[after]['commands'][0]['started_utc']
for line in (O/'job_invocations.jsonl').read_text().splitlines():assert json.loads(line)['argv'][0]=='-j1'
parent=R/'docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json'
assert sha(parent)=='a75df329b11b779aa13ba97387ca3d0dc61365fa33be1297d7d25ddc3e6ec559'
old=json.loads(parent.read_text());hand=old['esp_builds']['hand']
for a in hand['artifacts']:assert sha(R/a['path'])==a['sha256']
unchanged_roots=['firmware/esp32_hand','firmware/stm32_controller/MotionControl',
    'firmware/stm32_controller/MotionMonitor','firmware/stm32_controller/SpeedControl',
    'firmware/stm32_controller/Core','firmware/stm32_controller/M6DualBench']
assert subprocess.run(['git','-C',str(R),'diff','--quiet',BASE,'--',*unchanged_roots]).returncode==0
assert subprocess.run(['git','-C',str(V),'diff','--quiet',VOICE_BASE,'--',
    'tools/voice/voice_control/audio.py','tools/voice/shared']).returncode==0
old_core=git(V,'show',VOICE_BASE+':tools/voice/voice_control/core.py')
new_core=(V/'tools/voice/voice_control/core.py').read_text()
def node(text,name):return next(n for n in ast.parse(text).body if getattr(n,'name','')==name)
for name in ('Command','Intent','Parser'):assert ast.dump(node(old_core,name))==ast.dump(node(new_core,name))
core_pass=sum(l.startswith('PASS') for l in (O/'hand_regression.log').read_text().splitlines());assert core_pass==150
voice_pass=sum(l.startswith('PASS') for l in (O/'voice_final.log').read_text().splitlines());assert voice_pass==6
pc=(O/'pc_final.log').read_text();assert 'Ran 67 tests' in pc and pc.rstrip().endswith('OK')
for name in ('udp_parser.log','udp_parser_sanitize.log'):assert 'PASS protocol: 5575 checks' in (O/name).read_text()
compat=json.loads((O/'hand_wire_compat.json').read_text());assert compat['status']=='PASS'
def stm(stage):
    v=builds[stage]
    return {'verification':relative(O/stage/'verification.json'),'profile':v['profile'],
        'snapshot':v['snapshot'],'artifacts':v['artifacts']}
v={
    'status':'M9.2 Voice-to-B-Lite software/host/build PASS; NOT FLASHED / hardware pending',
    'classification':{'Implemented':True,'Host-tested':True,'Target-built':True,'Flashed':False,'Hardware-verified':False},
    'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'hardware_access':False,'wire_version':3,'snapshot_schema':'0xB2000003 /88 words /352 bytes',
    'repositories':{'wheelchair':{'path':str(R),'branch':git(R,'branch','--show-current'),'head':git(R,'rev-parse','HEAD')},
        'voice':{'path':str(V),'branch':git(V,'branch','--show-current'),'head':git(V,'rev-parse','HEAD')}},
    'profiles':{s:stm(s) for s in ('vmoff','powered')},
    'esp_builds':{'hand':hand,'bridge':{'verification':relative(O/'bridge/verification.json'),
        'artifacts':builds['bridge']['artifacts'],'board':'bridge'}},
    'retained_hand':{'parent_manifest':relative(parent),'parent_manifest_sha256':sha(parent),
        'wire_compatibility':record(O/'hand_wire_compat.json'),'flashed_or_rebuilt':False},
    'source_provenance':{'wheelchair_changed_sha256':changed(R),'voice_changed_sha256':changed(V),
        'unchanged_main_modules':unchanged_roots,'unchanged_voice':'audio.py/shared grammar + AST Command/Intent/Parser',
        'build_receipts':{s:record(O/s/'verification.json') for s in builds}},
    'contract':{'document':'docs/protocols/B_LITE_VOICE.md','device_keep_ms':50,'mock_keep_ms':100,
        'admission_beacon_ms':120,'source_deadline_ms':160,'receive_ms':200,'sample_ms':40,'queue_ms':20,
        'response_wait_ms':120,'motor_run_limit_ms':4000,'auto_START_replay':False,
        'mode':'USB operator request; STM32 exclusive HAND/OFF/VOICE; HAND boot',
        'network':'single rl_init owner; same-channel6 SoftAP+STA ESP-NOW; isolated open bench AP; no external STA association'},
    'tests':{'PC':'67 methods PASS:10 device +57 affected core/UDP; C production seam over loopback, no ASR rerun',
        'voice_C':'12 cases/4278 checks each normal+sanitizer',
        'voice_UART_gate':'profiles0/1 normal+sanitizer;24838/24730 checks respectively',
        'hand_regression_executions':core_pass,'voice_new_executions':voice_pass,
        'UDP_parser':'5575 checks each normal+sanitizer','Hand_wire_frames':compat['hand_frames'],
        'logs':[record(p) for p in sorted(O.glob('*.log'))]},
    'builds':'Bridge then STM32 VM-OFF then powered; isolated configurations, all nested make/ninja-j1',
    'warnings':{'bridge':builds['bridge']['warnings'],'vmoff':builds['vmoff']['warnings'],'powered':builds['powered']['warnings']},
    'prior_attempts':{'path':relative(O.parent/'software_20261213_01'),
        'retained':'Initial builds/tests, invalid device reason/host fixture failures, then OPEN/STOP and mismatched-result regressions. Superseded candidate; no originals overwritten.'},
    'runbook':'docs/testing/B_LITE_M9_2_VOICE_VM_OFF_RUNBOOK.md',
    'limitations':['No physical Wi-Fi/UART/Voice or new firmware hardware acceptance',
        'M9.1 Hand4/4 and Dead-man STOP evidence retained for original exact deployed candidate',
        'Active communication loss/reconnect remains PENDING/DEFERRED; full B2,ground,standalone,MOTOR-STARTUP-01 OPEN',
        'Forward/backward beyond4s unaccepted; turn90-degree physical accuracy unverified',
        'One-utterance CLI does not listen to microphone during ACTIVE; local /stop remains available',
        'Voice hard-fault recovery workflow not added; keep VM OFF,review/explicit repair/reset,never auto-clear',
        'Documented external whisper CLI/tiny.en paths not present; no download/rebuild performed'],
    'git_mutations':'none: no stage,commit,tag,push,reset,clean',
}
(O/'final_manifest.json').write_text(json.dumps(v,indent=2)+'\n')
print(json.dumps(record(O/'final_manifest.json')))
