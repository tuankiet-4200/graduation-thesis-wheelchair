"""Offline exact-probe check with real snapshot reader, fake SWD transport only."""
from pathlib import Path
import importlib.util,json,sys,tempfile,contextlib,io,shutil
from unittest.mock import patch
R=Path.cwd();p=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/assembled_hand_boot_20261220_01'
spec=importlib.util.spec_from_file_location('assembled_probe',p/'probe.py');x=importlib.util.module_from_spec(spec);spec.loader.exec_module(x)
import b2_hardware as hw
b=x.o.load(x.ids.MANIFEST)['boards']['stm32'];schema=b['snapshot'];diag=b['hand_diagnostics'];request=schema['addresses']['g_b2_snapshot_request'];snap=schema['addresses']['g_b2_snapshot'];checks=[]
for case in ['healthy','fault','voice','bad_companion_ack']:
 with tempfile.TemporaryDirectory() as td:
  out=Path(td);(out/'capture/boot').mkdir(parents=True);shutil.copyfile(p/'preparation.json',out/'preparation.json');count=[42];calls=[]
  def fake(argv,**_):
   assert 'mode=HOTPLUG' in argv and 'sn=37FF71064E57343643E71443' in argv
   action=next(a for a in argv if a in ['-r32','-w32']);a=argv.index(action);address=int(argv[a+1],16);calls.append((action,address))
   assert address in [request,snap,diag['address']]
   if action=='-w32':assert address==request;count[0]=int(argv[a+2],16);text='Write confirmed'
   else:
    data={'ack':count[0],'version':schema['version'] if address==snap else diag['version'],'profile':2,'tick':1000+count[0]*20,'initialized':1,'output_inhibited':1,'session_lo':1,'packet_session_lo':1,'flags':1,'selected':4 if case=='voice' else 1,'accepted_live':1,'accepted':count[0],'received_at':1000+count[0]*20,'accepted_rx_at':1000+count[0]*20,'accepted_beacon':1000+count[0]*20,'source_age':20,'icr_fault':4 if case=='fault' else 0}
    if address==diag['address'] and case=='bad_companion_ack':data['ack']+=1
    fields=schema['fields'] if address==snap else diag['fields'];values=[count[0]] if address==request else [data.get(name,0) for _,name in fields]
    text='\n'.join('0x%08X : '%(address+i*4)+' '.join('%08X'%v for v in values[i:i+4]) for i in range(0,len(values),4))
   return type('Result',(),dict(returncode=0,stdout=text.encode()))()
  with patch.object(hw,'programmer_cli',return_value=Path('/FAKE/STM32_Programmer_CLI')),patch.object(x.o.subprocess,'run',side_effect=fake),patch.object(x.o.IO,'sleep',return_value=None),contextlib.redirect_stdout(io.StringIO()):
   result=x.main(out,preflight=lambda:{'MOCK_ONLY':True})
   before=len(calls)
   try:x.main(out,preflight=lambda:(_ for _ in ()).throw(AssertionError('No repeat IO')))
   except x.o.CampaignAbort:pass
   else:raise AssertionError('Repeat not blocked')
   assert len(calls)==before
  v=x.o.load(out/'result.json');assert result==(1 if case=='bad_companion_ack' else 0)
  if case=='fault':assert v['first_condition']=='FAULT_LATCHED' and v['current']['icr_fault']==4
  if case=='voice':assert v['first_condition']=='NOT_HAND_SELECTED'
  if case=='healthy':assert v['samples']==8 and v['hand']['accepted_rx_age_ms']==0
  assert v['motion_requested'] is False and v['serial_opened'] is False
  checks.append(dict(case=case,pass_check=True,transport_calls=len(calls),repeat_blocked_before_IO=True))
report=dict(scope='OFFLINE MOCK ONLY; no device access',checks=checks,real_existing_snapshot_reader_exercised=True,only_allowed_memory_write='diagnostic snapshot-request word',firmware_changes=False,build=False)
(R/'docs/testing/evidence/M10_SYSTEM/assembled_hand_triage_20261220_01/mock.json').write_text(json.dumps(report,indent=2)+'\n');print('4 focused mock cases PASS; actual SWD/serial/device access=0')
