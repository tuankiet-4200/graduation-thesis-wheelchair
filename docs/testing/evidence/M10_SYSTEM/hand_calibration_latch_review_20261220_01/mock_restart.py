"""Only new operator cue and result classification; no reused RX/SWD campaign rerun."""
from pathlib import Path
import importlib.util,tempfile,json,contextlib,io
from unittest.mock import patch
R=Path.cwd();P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_stationary_restart_20261220_01';sp=importlib.util.spec_from_file_location('restart_observer',P/'observe.py');x=importlib.util.module_from_spec(sp);sp.loader.exec_module(x)
checks=[]
for case in ['recovered','cal_still_failed','proof_missing','restart_not_seen','unexpected_start']:
 with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
  p=Path(td);(p/'capture/boot').mkdir(parents=True);o=x.o;o.save(p/'result.json',dict(actual_exit=0));o.save(p/'hand_observation.json',dict(rows=[dict(cal=0 if case=='cal_still_failed' else 1,state='NEUTRAL',reason='OK',need_neutral=0,esp_log_ms=1399473 if case=='restart_not_seen' else 9000)]))
  s=dict(tick=10000,session_lo=1,session_hi=0,icr_fault=0,faults=0,output_inhibited=1,authorized=0,drive_permit=0,stby=0,ccr1=0,ccr2=0,starts=0,icr_starts=0);d=dict(selected=1,accepted_live=0 if case=='proof_missing' else 1,released=1,flags=1,command=0,packet_session_lo=1,packet_session_hi=0,accepted_rx_at=9990,accepted_beacon=9980)
  o.append(p/'capture/boot/snapshots.jsonl',dict(snapshot=s,diagnostics=d));o.append(p/'capture/boot/snapshots.jsonl',dict(snapshot=dict(s,starts=1 if case=='unexpected_start' else 0),diagnostics=d));v=x.summarize(p);assert (v['functional_observation']=='CALIBRATION_AND_RELEASED_HAND_PROOF_OBSERVED')==(case=='recovered');checks.append(dict(case=case,PASS=True))
# Existing receiver emits its cue only after opening/configuring; replace display only.
buf=io.StringIO()
def receiver(*_):x.debug.print('WAIT 10s — original');return {'MOCK_ONLY':True}
with patch.object(x.debug,'receive',side_effect=receiver),contextlib.redirect_stdout(buf):assert x.receive(Path('/MOCK'),'/FAKE')=={'MOCK_ONLY':True}
assert 'BAM EN/RST CUA HAND DUNG 1 LAN' in buf.getvalue() and 'print' not in x.debug.__dict__;checks.append(dict(case='exact_single_Hand_EN_operator_cue',PASS=True))
(R/'docs/testing/evidence/M10_SYSTEM/hand_calibration_latch_review_20261220_01/mock.json').write_text(json.dumps(dict(scope='OFFLINE new cue/classifier checks only; old RX/SWD mocks reused',checks=checks,actual_device_access=False,reset_commands_sent=0,firmware_build=False),indent=2)+'\n');print('6 small cue/classification checks PASS; no build/reset/device action')
